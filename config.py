from pathlib import Path

ROOT = Path(__file__).parent
DATA_DIR = ROOT / "data"
STORAGE_DIR = ROOT / "storage"

LLM_MODEL = "llama3.2:3b"
EMBED_MODEL = "nomic-embed-text"

CHUNK_SIZE = 800     
CHUNK_OVERLAP = 150  
TOP_K = 3 
COLLECTION_NAME = "documents"
MAX_OUTPUT_TOKENS = 80
MAX_HISTORY_MESSAGES = 4