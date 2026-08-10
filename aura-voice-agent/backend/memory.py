import os
import uuid
from datetime import datetime, timezone
from typing import Any

from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels

COLLECTION = os.getenv("QDRANT_COLLECTION", "aura_memory")
EMBEDDING_DIM = 384


_client_instance: QdrantClient | None = None


def _client() -> QdrantClient:
    global _client_instance
    if _client_instance is not None:
        return _client_instance

    url = os.getenv("QDRANT_URL", ":memory:")
    api_key = os.getenv("QDRANT_API_KEY") or None

    if url == ":memory:":
        _client_instance = QdrantClient(":memory:")
    else:
        _client_instance = QdrantClient(url=url, api_key=api_key)
    return _client_instance


def _embed(text: str) -> list[float]:
    """Simple deterministic embedding for demo (no external embed API required)."""
    vec = [0.0] * EMBEDDING_DIM
    for i, ch in enumerate(text.lower()):
        vec[i % EMBEDDING_DIM] += (ord(ch) % 97) / 100.0
    norm = sum(v * v for v in vec) ** 0.5 or 1.0
    return [v / norm for v in vec]


def ensure_collection() -> None:
    client = _client()
    if not client.collection_exists(COLLECTION):
        client.create_collection(
            collection_name=COLLECTION,
            vectors_config=qmodels.VectorParams(size=EMBEDDING_DIM, distance=qmodels.Distance.COSINE),
        )
    _ensure_indexes(client)


def _ensure_indexes(client: QdrantClient) -> None:
    """Qdrant Cloud requires payload indexes before filtering on fields."""
    for field in ("user_id", "status"):
        try:
            client.create_payload_index(
                collection_name=COLLECTION,
                field_name=field,
                field_schema=qmodels.PayloadSchemaType.KEYWORD,
            )
        except Exception:
            pass  # index already exists


def _payload(
    user_id: str,
    task: str,
    status: str,
    details: dict[str, Any],
    memory_type: str = "task",
    corrections: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "user_id": user_id,
        "task": task,
        "status": status,
        "details": details,
        "memory_type": memory_type,
        "corrections": corrections or [],
        "last_update": datetime.now(timezone.utc).isoformat(),
    }


def save_memory(
    user_id: str,
    task: str,
    status: str = "unfinished",
    details: dict[str, Any] | None = None,
    memory_type: str = "task",
) -> str:
    ensure_collection()
    client = _client()
    point_id = str(uuid.uuid4())
    text = f"{task} {' '.join(str(v) for v in (details or {}).values())}"
    client.upsert(
        collection_name=COLLECTION,
        points=[
            qmodels.PointStruct(
                id=point_id,
                vector=_embed(text),
                payload=_payload(user_id, task, status, details or {}, memory_type),
            )
        ],
    )
    return point_id


def search_memory(user_id: str, query: str, limit: int = 3) -> list[dict[str, Any]]:
    ensure_collection()
    client = _client()
    hits = client.search(
        collection_name=COLLECTION,
        query_vector=_embed(query),
        query_filter=qmodels.Filter(
            must=[qmodels.FieldCondition(key="user_id", match=qmodels.MatchValue(value=user_id))]
        ),
        limit=limit,
    )
    results = []
    for hit in hits:
        item = dict(hit.payload or {})
        item["score"] = hit.score
        item["id"] = str(hit.id)
        results.append(item)
    return results


def find_unfinished_task(user_id: str, query: str = "unfinished task continue") -> dict[str, Any] | None:
    memories = search_memory(user_id, query, limit=5)
    for mem in memories:
        if mem.get("status") == "unfinished":
            return mem
    return memories[0] if memories else None


def update_memory(
    memory_id: str,
    *,
    task: str | None = None,
    status: str | None = None,
    details: dict[str, Any] | None = None,
    correction: str | None = None,
) -> None:
    ensure_collection()
    client = _client()
    existing = client.retrieve(collection_name=COLLECTION, ids=[memory_id])
    if not existing:
        return
    payload = dict(existing[0].payload or {})
    if task:
        payload["task"] = task
    if status:
        payload["status"] = status
    if details:
        payload["details"] = {**payload.get("details", {}), **details}
    if correction:
        payload.setdefault("corrections", []).append(correction)
    payload["last_update"] = datetime.now(timezone.utc).isoformat()
    text = f"{payload.get('task', '')} {' '.join(str(v) for v in payload.get('details', {}).values())}"
    client.upsert(
        collection_name=COLLECTION,
        points=[qmodels.PointStruct(id=memory_id, vector=_embed(text), payload=payload)],
    )


def delete_memory(memory_id: str) -> None:
    ensure_collection()
    client = _client()
    client.delete(collection_name=COLLECTION, points_selector=qmodels.PointIdsList(points=[memory_id]))
