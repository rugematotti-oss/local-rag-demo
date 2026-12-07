import chromadb
from config import STORAGE_DIR, COLLECTION_NAME
from src.embeddings import embed


def _collection():
    client = chromadb.PersistentClient(path=str(STORAGE_DIR))
    return client.get_or_create_collection(
        name=COLLECTION_NAME, metadata={"hnsw:space": "cosine"}
    )


def reset():
    client = chromadb.PersistentClient(path=str(STORAGE_DIR))
    try:
        client.delete_collection(COLLECTION_NAME)
    except Exception:
        pass


def add_chunks(chunks: list[dict], batch_size: int = 32):
    col = _collection()
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i:i + batch_size]
        col.upsert(
            ids=[c["id"] for c in batch],
            documents=[c["text"] for c in batch],
            embeddings=embed([c["text"] for c in batch]),
            metadatas=[{"source": c["source"], "page": c["page"]} for c in batch],
        )


def count() -> int:
    return _collection().count()


def query(question: str, top_k: int) -> list[dict]:
    col = _collection()
    if col.count() == 0:
        return []
    res = col.query(query_embeddings=embed([question]), n_results=top_k)
    hits = []
    for text, meta, dist in zip(
        res["documents"][0], res["metadatas"][0], res["distances"][0]
    ):
        hits.append({
            "text": text,
            "source": meta["source"],
            "page": meta["page"],
            "distance": dist,
        })
    return hits
