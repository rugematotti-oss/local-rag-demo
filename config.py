from pathlib import Path

ROOT = Path(__file__).parent
DATA_DIR = ROOT / "data"
STORAGE_DIR = ROOT / "storage"

LLM_MODEL = "llama3.2:3b"
EMBED_MODEL = "nomic-embed-text"

CHUNK_SIZE = 800     
CHUNK_OVERLAP = 150  
TOP_K = 2 
COLLECTION_NAME = "documents"
MAX_OUTPUT_TOKENS = 80
MAX_HISTORY_MESSAGES = 2
NUM_CTX = 2048              # enough for 2 chunks + history; smaller = less RAM, faster load
KEEP_ALIVE = "30m"          # keep BOTH models in RAM between questions
EMBED_BATCH = 32            # chunks per embedding call during ingest
# --- Fast mode: 0.5B model, small prompt, no history ---
FAST_MODEL = "qwen2.5:0.5b"
FAST_TOP_K = 1
FAST_MAX_OUTPUT_TOKENS = 64
FAST_NUM_CTX = 1024
FAST_NUM_BATCH = 1024
FAST_CHUNK_CHARS = 600      # trim each retrieved chunk in fast mode
NUM_THREAD = None           # optional: set to physical cores, e.g. 4