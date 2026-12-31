import streamlit as st
import threading
import time
from config import DATA_DIR, CHUNK_SIZE, CHUNK_OVERLAP
from src.ingest import load_documents
from src.chunking import chunk_documents
from src import store
from src.rag import answer, warmup
from src.i18n import get_language, list_languages

st.set_page_config(page_title="Local RAG Demo", page_icon="📄", layout="wide")

for key, default in [
    ("history", []),
    ("lang", "en"),
    ("ollama_ok", None),
    ("source_filter", None),
]:
    if key not in st.session_state:
        st.session_state[key] = default


def check_ollama():
    try:
        import ollama
        ollama.list()
        return True, ""
    except Exception as e:
        return False, str(e)


if st.session_state.ollama_ok is None:
    ok, err = check_ollama()
    st.session_state.ollama_ok = ok
    st.session_state.ollama_err = err

if not st.session_state.ollama_ok:
    st.error("⚠️  Ollama is not running. Start it with `ollama serve` or the desktop app, then reload.")
    st.code(st.session_state.ollama_err, language="text")
    st.stop()


@st.cache_resource(show_spinner=False)
def start_warmup(language):
    """Once per language: load models in the background while the user types."""
    threading.Thread(target=warmup, args=(None, language), daemon=True).start()
    return True


start_warmup(st.session_state.lang)

st.title("Local RAG Demo")
st.caption("Runs fully offline. Your documents never leave this machine.")


# ---------- SIDEBAR ----------
with st.sidebar:
    st.header("Language")
    codes = [c for c, _ in list_languages()]
    names = dict(list_languages())
    chosen = st.selectbox(
        "Answer language",
        options=codes,
        index=codes.index(st.session_state.lang),
        format_func=lambda c: names[c],
    )
    if chosen != st.session_state.lang:
        st.session_state.lang = chosen
        st.session_state.history = []
        st.rerun()

    st.divider()
    st.header("Documents")
    uploads = st.file_uploader(
        "Upload documents",
        type=["pdf", "txt", "md", "docx", "xlsx", "pptx"],
        accept_multiple_files=True,
    )

    if uploads:
        DATA_DIR.mkdir(exist_ok=True)
        for f in uploads:
            (DATA_DIR / f.name).write_bytes(f.getvalue())
        st.success(f"Saved {len(uploads)} file(s) to disk.")
        uploads = None  # avoid re-saving on every rerun

    disk_files = (
        sorted(p.name for p in DATA_DIR.iterdir() if p.is_file() and p.name != ".gitkeep")
        if DATA_DIR.exists() else []
    )
    if disk_files:
        st.caption(f"**Files on disk** ({len(disk_files)}):")
        for name in disk_files:
            st.write(f"• `{name}`")
    else:
        st.info("No files yet. Upload some above.")

    col1, col2 = st.columns(2)
    with col1:
        ingest_clicked = st.button("Ingest all", disabled=not disk_files, use_container_width=True)
    with col2:
        reset_clicked = st.button("Reset store", use_container_width=True)

    if reset_clicked:
        with st.spinner("Clearing vector store..."):
            store.reset()
        st.session_state.history = []
        st.session_state.source_filter = None
        st.success("Store cleared.")
        st.rerun()

    if ingest_clicked:
        with st.spinner("Reading, chunking, embedding..."):
            store.reset()
            chunks = chunk_documents(load_documents(DATA_DIR), CHUNK_SIZE, CHUNK_OVERLAP)
            store.add_chunks(chunks)
        st.success(f"Stored {store.count()} chunks.")
        st.rerun()

    st.write(f"**Chunks in store:** {store.count()}")

    # ---- file picker for query scope ----
    if store.count() > 0:
        st.divider()
        st.subheader("Query scope")
        sources = store.list_sources()

        if st.session_state.source_filter and st.session_state.source_filter not in sources:
            st.session_state.source_filter = None

        options = ["All documents"] + sources
        current = st.session_state.source_filter
        default_index = 0 if current is None else options.index(current)

        selected = st.selectbox(
            "Search only in:",
            options=options,
            index=default_index,
        )
        new_filter = None if selected == "All documents" else selected
        if new_filter != st.session_state.source_filter:
            st.session_state.source_filter = new_filter
            st.session_state.history = []
            st.rerun()

    st.divider()
    if st.button("Clear conversation", use_container_width=True):
        st.session_state.history = []
        st.rerun()


# ---------- MAIN ----------
if store.count() == 0:
    st.info("📄 Upload documents in the sidebar, click **Ingest all**, then ask a question.")
    st.stop()

if st.session_state.source_filter:
    st.markdown(f"**🔎 Searching only in:** `{st.session_state.source_filter}`")

# render history
for msg in st.session_state.history:
    if msg["role"] == "user":
        st.chat_message("user").write(msg["content"])
    else:
        with st.chat_message("assistant"):
            st.write(msg["content"])
            if msg.get("sources"):
                with st.expander(f"Sources ({len(msg['sources'])})"):
                    for s in msg["sources"]:
                        st.markdown(f"**{s['source']}** · p.{s['page']} · d=`{s['distance']:.3f}`")
                        st.caption(s["text"][:500])

# input
question = st.chat_input("Ask a question about your documents")
if question:
    st.chat_message("user").write(question)
    t0 = time.perf_counter()
    with st.chat_message("assistant"):
        live = st.empty()
        live.markdown("_Thinking..._")
        result = answer(
            question,
            st.session_state.history,
            language=st.session_state.lang,
            source_filter=st.session_state.source_filter,
            on_token=live.markdown,
        )
        elapsed = time.perf_counter() - t0

        live.markdown(result["answer"])

        if result.get("fake_citations"):
            st.warning(f"⚠️  Model cited page(s) {result['fake_citations']} not in retrieved context.")
        if result.get("refused"):
            st.caption("_Model refused — answer not in retrieved context._")

        with st.expander(f"Sources ({len(result['sources'])})"):
            for s in result["sources"]:
                st.markdown(f"**{s['source']}** · p.{s['page']} · d=`{s['distance']:.3f}`")
                st.caption(s["text"][:500])

        t = result["timings"]
        st.caption(
            f"⏱ {elapsed:.1f}s · first word {t['first_token_ms'] / 1000:.1f}s · "
            f"retrieval {t['retrieval_ms'] / 1000:.1f}s · "
            f"load {t['load_ms'] / 1000:.1f}s · "
            f"read {t['prompt_tokens']} tok in {t['prompt_ms'] / 1000:.1f}s · "
            f"write {t['gen_tokens']} tok in {t['gen_only_ms'] / 1000:.1f}s @ {t['tokens_per_sec']:.1f} tok/s"
        )

    st.session_state.history.append({"role": "user", "content": question})
    st.session_state.history.append({
        "role": "assistant",
        "content": result["answer"],
        "sources": result["sources"],
    })