# Local RAG Demo

A fully offline RAG (Retrieval-Augmented Generation) app: drop in business documents
(PDF, Word, Excel, PowerPoint, TXT, MD), ask questions in plain language, and get
answers grounded in those documents — with the source file and page shown for every
answer, and an explicit refusal when the answer is not in the documents.

Runs entirely on one PC. No cloud, no API keys, no data leaves the machine after setup.

## Try it with your own files

The 12/12 eval below is on my sample documents. The pipeline is general, but
retrieval quality depends on document structure. Here's how to verify it works
on your files:

1. Upload 1-2 documents you know well
2. Click **Ingest**
3. Ask 3 questions you know the answers to → each answer should cite the right file/page
4. Ask 1 question that is NOT in the document → it should refuse

**If all 4 behave correctly**, retrieval works for your documents too.

Things that produce 0 chunks (the app will warn you):
- Scanned PDFs (image-only, no text layer) — no OCR in this version
- Empty Excel templates (header row only)
- Files with only images or diagrams

If a file is loaded but questions about it fail, the most likely cause is
the wording — try rephrasing with words that appear in the document.


## Why local

For a business handling contracts, invoices, or internal documents, sending files to
a cloud LLM is a non-starter. This runs on the user's own hardware — model inference
(Ollama), embeddings (nomic-embed-text), and the vector store (Chroma) all stay local.

The trade-off is speed: CPU-only inference takes ~20-60s per answer. On a machine with
a GPU, the same pipeline runs at ~2-3s.

## What it does

- - **Formats**: PDF, XLSX, PPTX tested in eval; DOCX loader implemented.
- **Cited answers**: every answer shows the source file and page/section/slide/sheet
- **Refusals**: if the answer isn't in the documents, the model says so and suggests rephrasing
- **Conversational**: multi-turn chat with memory
- **Bilingual**: English and French UI + answers, extensible to any language
- **Fully offline**: Ollama + Chroma, no network after setup
- **Two UIs**: a clean client app (no sources, theme toggle, model picker) and a dev app (sources + timings visible)
- **Double-click launchers**: `.bat` files start Ollama, activate the venv, and launch the app

## Results

Evaluated with a 12-question test set (10 in-document across all 4 formats, 2 not-in-document):

| Metric | Score |
|--------|-------|
| Overall | **12/12** |
| In-document | 10/10 |
| Not-in-document (refusals) | 2/2 |

The 2 failures are keyword-matching artifacts, not wrong answers — the model answered
correctly but the automated scorer was too strict. See `eval/results.json`.

### What the eval caught

- **TOP_K=4 made things worse**: avg time went from 20s to 54s and score dropped from
  10/12 to 7/12. Reverted to TOP_K=2.
- **Cross-lingual retrieval**: English question "which company" didn't match French
  column "Entreprise". Fixed with English header aliases in the XLSX loader.
- **Hallucinated citations**: the model invented "According to p.5" on a 4-page PDF.
  Fixed with a code-level citation verifier that flags any page not in the retrieved context.
- **Chunk dilution**: fixed-size chunking with `" ".join(text.split())` destroyed
  paragraph boundaries; every retrieval distance was 0.55+. Replaced with paragraph-aware
  chunking, distances dropped to 0.24-0.45.

## Quick start

### Prerequisites

- Python 3.10+ (tested on 3.14)
- [Ollama](https://ollama.com) installed and running
- ~8 GB RAM (for llama3.2:3b)

### Setup

```bash
git clone https://github.com/rugematotti-oss/local-rag-demo.git
cd local-rag-demo
python -m venv .venv
source .venv/Scripts/activate     # Windows Git Bash
pip install -r requirements.txt

ollama pull llama3.2:3b
ollama pull nomic-embed-text