import json
import os
import re
from enum import Enum
from typing import Any

from openai import OpenAI

import memory

DEFAULT_USER = os.getenv("DEFAULT_USER_ID", "demo_user")

SYSTEM_PROMPT = """You are AURA, a voice task assistant.

Your job is to help users complete tasks through short spoken conversations.

Rules:
1. Keep responses SHORT (1-2 sentences max) because the user is listening.
2. Remember unfinished tasks.
3. When the user corrects information, update the previous task instead of creating a new one.
4. Use retrieved memory context when answering.
5. Never invent missing information.
6. Ask ONE question at a time.
7. Confirm important changes briefly.
8. If an action cannot be completed, clearly explain what happened.
9. Prioritize the current task over irrelevant old memories.
10. Always return valid JSON.

You MUST respond with ONLY this JSON structure (no markdown):
{
  "response": "what you say to the user",
  "state": "NEW|UNDERSTANDING|TASK_ACTIVE|TASK_COMPLETED|CORRECTION",
  "task": "task name or null",
  "status": "unfinished|completed|null",
  "details": {"date": "", "time": "", "notes": ""},
  "is_correction": false,
  "correction_note": "what changed or null",
  "continue_task": false
}

State meanings:
- NEW: no active task yet
- UNDERSTANDING: gathering task info
- TASK_ACTIVE: working on an active task
- TASK_COMPLETED: task finished
- CORRECTION: user corrected previous info

Set continue_task=true when user asks to resume/continue an unfinished task.
Set is_correction=true when user changes date, time, or other task details."""


class AgentState(str, Enum):
    NEW = "NEW"
    UNDERSTANDING = "UNDERSTANDING"
    TASK_ACTIVE = "TASK_ACTIVE"
    TASK_COMPLETED = "TASK_COMPLETED"
    CORRECTION = "CORRECTION"


# In-memory session state (demo); Qdrant is source of truth for persistence
_sessions: dict[str, dict[str, Any]] = {}


def _client() -> OpenAI:
    return OpenAI(
        api_key=os.getenv("OPENAI_API_KEY"),
        base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
    )


def _parse_json(text: str) -> dict[str, Any]:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return json.loads(text)


def _is_continue_request(text: str) -> bool:
    t = text.lower()
    return any(k in t for k in ("continue", "unfinished", "resume", "pick up where", "where we left"))


def _is_correction(text: str) -> bool:
    t = text.lower()
    return any(k in t for k in ("actually", "wait", "not tomorrow", "change", "make that", "instead"))


def get_session(user_id: str) -> dict[str, Any]:
    if user_id not in _sessions:
        _sessions[user_id] = {"state": AgentState.NEW.value, "active_memory_id": None}
    return _sessions[user_id]


async def process_message(user_id: str, transcript: str) -> dict[str, Any]:
    session = get_session(user_id)
    retrieved: dict[str, Any] | None = None
    memory_retrieved = False

    # Semantic retrieval from Qdrant
    if _is_continue_request(transcript):
        retrieved = memory.find_unfinished_task(user_id, transcript)
        memory_retrieved = retrieved is not None
    else:
        hits = memory.search_memory(user_id, transcript, limit=1)
        if hits and hits[0].get("status") == "unfinished":
            retrieved = hits[0]
            memory_retrieved = True

    context_parts = []
    if retrieved:
        context_parts.append(f"Retrieved memory: {json.dumps(retrieved)}")
    context_parts.append(f"Session state: {session.get('state')}")
    context_parts.append(f"User said: {transcript}")

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": "\n".join(context_parts)},
    ]

    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    completion = _client().chat.completions.create(model=model, messages=messages, temperature=0.3)
    raw = completion.choices[0].message.content or "{}"
    result = _parse_json(raw)

    # Sync Qdrant based on agent output
    memory_id = session.get("active_memory_id")
    task = result.get("task")
    status = result.get("status") or "unfinished"
    details = result.get("details") or {}

    if result.get("continue_task") and retrieved:
        memory_id = retrieved.get("id")
        session["active_memory_id"] = memory_id
        session["state"] = AgentState.TASK_ACTIVE.value
        result["retrieved_memory"] = retrieved
    elif result.get("is_correction") or _is_correction(transcript):
        correction_note = result.get("correction_note") or transcript
        if memory_id:
            memory.update_memory(
                memory_id,
                task=task,
                status=status,
                details=details,
                correction=correction_note,
            )
        elif retrieved:
            memory_id = retrieved.get("id")
            memory.update_memory(
                memory_id,
                task=task,
                status=status,
                details=details,
                correction=correction_note,
            )
            session["active_memory_id"] = memory_id
        session["state"] = AgentState.CORRECTION.value
        result["state"] = AgentState.CORRECTION.value
    elif task and status != "completed":
        if not memory_id:
            memory_id = memory.save_memory(user_id, task, status, details)
            session["active_memory_id"] = memory_id
        else:
            memory.update_memory(memory_id, task=task, status=status, details=details)
        session["state"] = result.get("state", AgentState.TASK_ACTIVE.value)
    elif status == "completed" and memory_id:
        memory.update_memory(memory_id, status="completed", details=details)
        session["state"] = AgentState.TASK_COMPLETED.value
        session["active_memory_id"] = None
    else:
        session["state"] = result.get("state", session.get("state"))

    # Build current task for UI
    current_task = None
    if memory_id:
        hits = memory.search_memory(user_id, task or "current task", limit=1)
        for h in hits:
            if h.get("id") == memory_id:
                current_task = h
                break
    if not current_task and retrieved:
        current_task = retrieved

    return {
        "response": result.get("response", "I'm here to help."),
        "state": session.get("state"),
        "current_task": current_task,
        "memory_retrieved": memory_retrieved,
        "is_correction": result.get("is_correction", False),
        "memory_id": memory_id,
    }
