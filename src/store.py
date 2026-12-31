from config import STORAGE_DIR, COLLECTION_NAME, EMBED_MODEL
import chromadb
from chromadb.utils import embedding_functions

from src.embeddings import embed

_client = None
_embed_fn = None


def _get_client():
    global _client
    if _client is None:
        STORAGE_DIR.mkdir(parents=True, exist_ok=True)
        _client = chromadb.PersistentClient(path=str(STORAGE_DIR))
    return _client


def _get_embed_fn():
    # Only identifies the collection (keeps existing indexes readable).
    # Vectors are computed by src.embeddings.embed, which sets keep_alive.
    global _embed_fn
    if _embed_fn is None:
        _embed_fn = embedding_functions.OllamaEmbeddingFunction(
            model_name=EMBED_MODEL,
            url="http://localhost:11434/api/embeddings",
        )
    return _embed_fn


def _collection():
    return _get_client().get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=_get_embed_fn(),
    )


def add_chunks(chunks: list[dict]):
    col = _collection()
    if not chunks:
        return
    col.add(
        ids=[c["id"] for c in chunks],
        documents=[c["text"] for c in chunks],
        embeddings=embed([c["text"] for c in chunks]),
        metadatas=[{"source": c["source"], "page": c["page"]} for c in chunks],
    )


def query(question: str, k: int, source_filter: str | None = None) -> list[dict]:
    col = _collection()
    total = col.count()
    if total == 0:
        return []
    where = {"source": source_filter} if source_filter else None
    res = col.query(
        query_embeddings=embed([question]),
        n_results=min(k, total),
        where=where,
    )
    hits = []
    for i in range(len(res["ids"][0])):
        hits.append({
            "id": res["ids"][0][i],
            "text": res["documents"][0][i],
            "source": res["metadatas"][0][i]["source"],
            "page": res["metadatas"][0][i]["page"],
            "distance": res["distances"][0][i],
        })
    return hits


def count() -> int:
    return _collection().count()


def reset():
    try:
        _get_client().delete_collection(COLLECTION_NAME)
    except Exception:
        pass


def list_sources() -> list[str]:
    """Distinct filenames currently in the store."""
    col = _collection()
    if col.count() == 0:
        return []
    data = col.get(include=["metadatas"])
    return sorted({m["source"] for m in data["metadatas"]})