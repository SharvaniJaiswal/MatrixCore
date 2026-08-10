"""Verify Qdrant Cloud connection. Run after setting QDRANT_URL and QDRANT_API_KEY in .env"""
import os
import sys

from dotenv import load_dotenv

load_dotenv()

url = os.getenv("QDRANT_URL", "")
key = os.getenv("QDRANT_API_KEY", "")

if not url or url == ":memory:":
    print("ERROR: Set QDRANT_URL to your Qdrant Cloud cluster URL in .env")
    sys.exit(1)

if not key:
    print("ERROR: Set QDRANT_API_KEY in .env")
    sys.exit(1)

try:
    from qdrant_client import QdrantClient

    client = QdrantClient(url=url, api_key=key)
    collections = client.get_collections()
    names = [c.name for c in collections.collections]
    print(f"OK: Connected to Qdrant at {url}")
    print(f"Collections: {names or '(none yet — will be created on first use)'}")
except Exception as e:
    print(f"FAILED: {e}")
    sys.exit(1)
