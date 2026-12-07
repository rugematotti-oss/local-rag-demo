from config import DATA_DIR, CHUNK_SIZE, CHUNK_OVERLAP
from src.ingest import load_documents
from src.chunking import chunk_documents
from src import store

if __name__ == "__main__":
    store.reset()
    docs = load_documents(DATA_DIR)
    if not docs:
        raise SystemExit("No documents found in data/. Add PDFs, .txt or .md files.")
    chunks = chunk_documents(docs, CHUNK_SIZE, CHUNK_OVERLAP)
    print(f"Loaded {len(docs)} pages -> {len(chunks)} chunks. Embedding...")
    store.add_chunks(chunks)
    print(f"Done. {store.count()} chunks stored locally.")
