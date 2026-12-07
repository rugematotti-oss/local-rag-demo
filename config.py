from pathlib import Path

ROOT = Path(__file__).parent
DATA_DIR = ROOT / "data"
STORAGE_DIR = ROOT / "storage"

LLM_MODEL = "llama3.2:3b"
EMBED_MODEL = "nomic-embed-text"

CHUNK_SIZE = 800      # characters per chunk
CHUNK_OVERLAP = 150   # characters shared between neighbouring chunks
TOP_K = 4             # chunks retrieved per question
COLLECTION_NAME = "documents"
