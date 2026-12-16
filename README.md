# UBWIRU AI · Local Document Assistant

A fully offline RAG (Retrieval-Augmented Generation) app: drop in business
documents (PDF, Word, Excel, PowerPoint, TXT, MD), ask questions in plain
language, and get answers grounded in those documents — with the source file
and page shown for every answer, and an explicit refusal when the answer is
not in the documents.

Runs entirely on one computer. No cloud, no API keys, no data leaves the
machine after setup.

**Unleashing Global Potential.**

---

## Why local

For a business handling contracts, invoices, or internal documents, sending
files to a cloud LLM is a non-starter. This runs on the user's own hardware —
model inference (Ollama), embeddings (nomic-embed-text), and the vector store
(Chroma) all stay local.

The trade-off is speed: CPU-only inference takes ~20–60 s per answer. On a
machine with a GPU (including Apple Silicon Macs via Ollama's Metal backend),
the same pipeline runs at ~2–5 s.

---

## What it does

- **Formats**: PDF, DOCX, XLSX, PPTX, TXT, MD
- **Cited answers**: every answer shows the source file and page / slide / sheet
- **Refusals**: if the answer isn't in the documents, the model says so and
  suggests rephrasing
- **Conversational**: multi-turn chat with memory
- **Bilingual**: English and French UI + answers, extensible to any language
- **Fully offline**: Ollama + Chroma, no network after setup
- **Two UIs**: clean client app (no sources, theme toggle, model picker) and
  dev app (sources + timings visible)
- **One-click launch**: auto-bootstraps venv, dependencies, Ollama, and models
- **Desktop only** — Windows, macOS, Linux (see "Platform support" below)

---

## Results

Evaluated with a 12-question test set (10 in-document across PDF / XLSX / PPTX,
2 not-in-document):

| Metric | Score |
|--------|-------|
| Overall | **12 / 12** |
| In-document | 10 / 10 |
| Not-in-document (refusals) | 2 / 2 |

Reproduce: `python eval/run_eval.py` (after ingesting your own test files into
`data/`). Full per-question results: `eval/results.json`.

### What the eval caught

- **TOP_K=4 made things worse**: avg time went from 20 s to 54 s and score
  dropped from 10/12 to 7/12. Reverted to TOP_K=2.
- **Cross-lingual retrieval**: English question "which company" didn't match
  French column "Entreprise". Fixed with English header aliases in the XLSX
  loader.
- **Hallucinated citations**: the model invented "According to p.5" on a
  4-page PDF. Fixed with a code-level citation verifier that flags any page
  not in the retrieved context.
- **Chunk dilution**: fixed-size chunking with `" ".join(text.split())`
  destroyed paragraph boundaries; every retrieval distance was 0.55+.
  Replaced with paragraph-aware chunking, distances dropped to 0.24–0.45.

---

## Installation & Run

### Prerequisites (all platforms)

- **Python 3.10+** — [python.org/downloads](https://python.org/downloads) (tested on 3.14)
- **Ollama** — [ollama.com/download](https://ollama.com/download)
  (the launcher starts the server for you if it isn't running)
- **~8 GB RAM free**

---

### Windows

1. On the GitHub page: **Code → Download ZIP** → extract the folder
2. Open the folder in Windows Explorer
3. Double-click **`launch_client.bat`** (client app, port 8501)
   or **`launch_dev.bat`** (dev app with sources + timings, port 8502)
4. First run does setup automatically: creates `.venv`, installs dependencies,
   starts Ollama, pulls `llama3.2:3b` and `nomic-embed-text` if missing
   (takes a few minutes), then opens the app in your browser
5. Subsequent runs: ~3 seconds

> If Windows asks "How do you want to open this file?" → choose
> **Windows Command Processor**.

---

### macOS

1. On the GitHub page: **Code → Download ZIP** → extract the folder
2. The first time, macOS will refuse to run `.command` files downloaded from
   the internet. Open **Terminal**, `cd` into the folder, and run:
   ```bash
   chmod +x launch_client.command launch_dev.command
   ```
3. Double-click **`launch_client.command`** (client app, port 8501)
   or **`launch_dev.command`** (dev app, port 8502)
4. If macOS Gatekeeper says *"cannot be opened because it is from an
   unidentified developer"* → right-click the file → **Open** → **Open** again
5. First run: same automatic setup as Windows (venv, deps, Ollama, models)
6. Subsequent runs: ~3 seconds

> Apple Silicon note: Ollama uses the Metal GPU automatically, so answers
> arrive in ~2–5 s on M-series Macs. This is much faster than CPU-only Windows.

---

### Linux

Manual setup — the launchers are Windows/macOS only:

```bash
git clone https://github.com/rugematotti-oss/local-rag-demo.git
cd local-rag-demo
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Start Ollama in a second terminal if not already running:
ollama serve

# Pull the two models (once):
ollama pull llama3.2:3b
ollama pull nomic-embed-text

# Run the app:
streamlit run client_app.py
```

---

### iOS / iPadOS / Android — Not supported

**Phones and tablets cannot run this app.**

Reasons:
- iOS and Android do not allow running a local Python server + Ollama runtime
  in a normal app sandbox.
- There is no local Ollama build for iOS/Android that would run a 2 GB model.
- Hosting the pipeline on a cloud server would break the core promise of this
  project — *your documents never leave the machine*.

**Desktop only**: Windows, macOS, Linux.

---

### Manual run (any OS, without the launchers)

```bash
python -m venv .venv
source .venv/bin/activate              # macOS / Linux
# or: source .venv/Scripts/activate    # Windows Git Bash

pip install -r requirements.txt
ollama pull llama3.2:3b
ollama pull nomic-embed-text

streamlit run client_app.py            # client app (port 8501)
streamlit run app.py                   # dev app (port 8502)
```

---

### CLI (no browser)

```bash
python ingest_cli.py      # ingest everything currently in data/
python ask_cli.py         # conversational chat in the terminal
```

CLI commands: `sources`, `timing`, `lang`, `reset`, `exit`.

---

## Try it with your own files

The 12/12 eval was run on my sample documents. The pipeline is general, but
retrieval quality depends on document structure. To verify it works on your
files:

1. Upload 1–2 documents you know well
2. Click **Ingest**
3. Ask 3 questions you know the answers to → each answer should cite the
   right file / page
4. Ask 1 question that is **NOT** in the document → it should refuse

**If all 4 behave correctly**, retrieval works for your documents too.

Files that produce 0 chunks (the app will warn you):
- Scanned PDFs (image-only, no text layer) — no OCR in this version
- Empty Excel templates (header row only)
- Files with only images or diagrams

If a file loads but questions about it fail, the most likely cause is wording
— try rephrasing with words that appear in the document.

---

## How it works

```
data/  →  load_documents()  →  chunk_documents()  →  embed (nomic-embed-text)
       →  Chroma vector store  →  query(question, TOP_K)
       →  prompt + context  →  llama3.2:3b  →  answer + sources
```

| File | Role |
|------|------|
| `src/ingest.py` | Loaders for PDF, DOCX, XLSX, PPTX, TXT, MD. DOCX splits at headings; XLSX serializes each row with column headers; PPTX splits per slide. |
| `src/chunking.py` | Paragraph-aware chunking with overlap. Prepends `[filename p.N]` to every chunk. |
| `src/store.py` | Chroma vector store. `query(question, k, source_filter)`, `list_sources()`, `count()`, `reset()`. |
| `src/rag.py` | Retrieval + prompt + generation + citation verification + timing. |
| `src/i18n.py` | Language registry. Add a language by copying the `fr` block. |
| `app.py` | Dev UI — sources, timings, fake-citation warnings visible. |
| `client_app.py` | Client UI — clean, no sources, theme toggle, model picker, file scope filter. |
| `ask_cli.py` | Terminal chat. |
| `launch_client.bat` / `launch_dev.bat` | Windows double-click launchers. |
| `launch_client.command` / `launch_dev.command` | macOS double-click launchers. |
| `eval/run_eval.py` | Automated eval over `eval/questions.json`. |
| `eval/status.py` | Project state snapshot — config, files, store, eval, git. |

---

## Adding a language

Copy the `"fr"` block in `src/i18n.py`, change the key and the strings:

```python
"es": {
    "name": "Español",
    "instruction": "Responde en español.",
    "refusal": "No he encontrado esa información en los documentos.",
    ...
}
```

Nothing else needs to change — the CLI, Streamlit apps, and `answer()` all
read from this registry. The model responds in the chosen language even when
the documents are in another language.

---

## Known limits

- **Scanned PDFs / images**: no OCR. Textless PDFs produce no chunks.
- **Empty Excel templates**: header-only files produce no chunks.
- **PDF tables**: extraction is unreliable — tables in PDFs come out as flat text.
- **Speed**: CPU-only inference is ~20–60 s per answer. GPU drops it to ~2–5 s.
- **Packaging**: no `.exe` or `.msi` installer. Requires Python + Ollama.
- **Mobile (iOS / Android)**: not supported — needs a local Python + Ollama
  runtime; cloud hosting would break the offline guarantee. Desktop only.
- **macOS launcher**: added, not tested on a Mac in development — if something
  fails it is likely a one-command fix.
- **Single user**: no login, no multi-user, no permissions.
- **Eval**: keyword-based automated scoring; manual review of failures included.
- **Sample docs not in repo**: the eval was run on personal documents — not
  included in this repository. Use the "Try it with your own files"
  procedure above to verify on yours.

---

## What I'd build next (with two more weeks)

- OCR for scanned PDFs (Tesseract or a cloud-free alternative)
- PyInstaller packaging into a single `.exe` (and `.app` / `.dmg` on macOS)
- GPU detection with model size auto-selection (1b on CPU, 7b on GPU)
- More languages (Spanish, German, Kinyarwanda)
- Better eval: semantic similarity scoring instead of keyword matching
- Tests for the loaders (characterization tests)

---

## Model choices

- **llama3.2:3b** (default): best quality-speed balance on CPU
- **llama3.2:1b**: ~2× faster, slightly weaker answers — pickable in the client app
- **qwen2.5:7b**: stronger reasoning, ~3× slower on CPU — use if you have a GPU
- **nomic-embed-text**: fast, local, good English/French embeddings

---

## License

Not for redistribution. Demo project.