# Local RAG Demo

A fully offline retrieval-augmented generation demo. Documents, embeddings, and the language model all stay on the user's machine.

## Stack
Ollama (llama3.2:3b + nomic-embed-text), ChromaDB, pypdf, Streamlit.

## Setup
1. Install Ollama and run: `ollama pull llama3.2:3b` and `ollama pull nomic-embed-text`
2. `python -m venv .venv && source .venv/Scripts/activate`
3. `pip install -r requirements.txt`

## Usage
- Put PDFs in `data/`, then run `python ingest_cli.py`
- Ask via terminal: `python ask_cli.py`
- Or use the web UI: `streamlit run app.py`
- Run the evaluation: `python eval/run_eval.py`

## Layout
- `src/ingest.py` loads PDFs and text files
- `src/chunking.py` splits text into overlapping chunks
- `src/embeddings.py` embeds text with a local model
- `src/store.py` persists and queries the vector store
- `src/rag.py` retrieves context and generates a grounded answer
- `eval/` holds test questions with known answers
