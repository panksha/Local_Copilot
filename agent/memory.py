"""
Persistent memory using ChromaDB on disk.
Stores past interactions and retrieves relevant context using vector similarity.
Includes timestamps and session metadata.
"""

import datetime
import hashlib
import chromadb
from config import CHROMA_PATH

# PersistentClient saves to disk — survives server restarts
client = chromadb.PersistentClient(path=CHROMA_PATH)
collection = client.get_or_create_collection(
    name="agent_memory",
    metadata={"hnsw:space": "cosine"}
)


def _make_id(text: str) -> str:
    """Make a stable unique ID from content (SHA256 truncated)."""
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def save_memory(text: str, session_id: str = ""):
    """Save a text snippet to long-term memory with timestamp metadata."""
    if not text or len(text.strip()) < 20:
        return  # Skip trivial / empty entries
    doc_id = _make_id(text)
    metadata = {
        "timestamp": datetime.datetime.utcnow().isoformat(),
        "session_id": session_id or "unknown",
        "length": len(text),
    }
    try:
        existing = collection.get(ids=[doc_id])
        if existing["ids"]:
            return  # Already stored — skip duplicate
        collection.add(documents=[text], ids=[doc_id], metadatas=[metadata])
    except Exception:
        pass


def get_memory(query: str, n: int = 5) -> str:
    """Retrieve top-n most relevant memories for a query."""
    try:
        count = collection.count()
        if count == 0:
            return ""
        results = collection.query(
            query_texts=[query],
            n_results=min(n, count),
            include=["documents", "metadatas"]
        )
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        if not docs:
            return ""
        parts = []
        for doc, meta in zip(docs, metas):
            ts = meta.get("timestamp", "")[:10] if meta else ""
            prefix = f"[{ts}] " if ts else ""
            parts.append(f"{prefix}{doc}")
        return "\n---\n".join(parts)
    except Exception:
        return ""


def search_memory(query: str) -> str:
    """Explicitly search memory — exposed as an agent tool."""
    result = get_memory(query, n=5)
    if not result:
        return "No relevant memories found."
    return f"Memory results for '{query}':\n{result}"


def get_memory_count() -> int:
    """Return total number of stored memories."""
    try:
        return collection.count()
    except Exception:
        return 0


def clear_memory():
    """Wipe all stored memories."""
    global collection
    client.delete_collection("agent_memory")
    collection = client.get_or_create_collection(
        name="agent_memory",
        metadata={"hnsw:space": "cosine"}
    )