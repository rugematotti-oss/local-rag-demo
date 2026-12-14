import time
import streamlit as st
from config import DATA_DIR, CHUNK_SIZE, CHUNK_OVERLAP
from src.ingest import load_documents
from src.chunking import chunk_documents
from src import store
from src.rag import answer
from src.i18n import get_language, list_languages

st.set_page_config(
    page_title="Ask your documents",
    page_icon="💬",
    layout="wide",
    initial_sidebar_state="expanded",
)

for key, default in [
    ("history", []),
    ("lang", "en"),
    ("theme", "dark"),
    ("ollama_ok", None),
    ("source_filter", None),
    ("model", "llama3.2:3b"),
]:
    if key not in st.session_state:
        st.session_state[key] = default


# ---------- THEME CSS ----------
THEMES = {
    "dark": """
        .stApp { background-color: #0e1117; color: #fafafa; }
        [data-testid="stSidebar"] { background-color: #161b22; }
        [data-testid="stChatMessage"] { background-color: #1e232b; border-radius: 12px; padding: 12px; }
        .stChatInput textarea { background-color: #161b22 !important; color: #fafafa !important; }
        h1, h2, h3 { color: #fafafa !important; }
        .stCaption { color: #8b949e !important; }
    """,
    "light": """
        .stApp { background-color: #ffffff; color: #1a1a1a; }
        [data-testid="stSidebar"] { background-color: #f6f8fa; }
        [data-testid="stChatMessage"] { background-color: #f0f2f6; border-radius: 12px; padding: 12px; }
        .stChatInput textarea { background-color: #ffffff !important; color: #1a1a1a !important; }
        h1, h2, h3 { color: #1a1a1a !important; }
        .stCaption { color: #57606a !important; }
    """,
}
st.markdown(f"<style>{THEMES[st.session_state.theme]}</style>", unsafe_allow_html=True)


# ---------- OLLAMA HEALTH ----------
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
    st.error("⚠️  Ollama is not running. Start it, then reload.")
    st.code(st.session_state.ollama_err, language="text")
    st.stop()


# ---------- MODEL AVAILABILITY ----------
def available_models():
    try:
        import ollama
        return [m["name"].split(":")[0] + ":" + m["name"].split(":")[1] if ":" in m["name"] else m["name"]
                for m in ollama.list().get("models", [])]
    except Exception:
        return []


AVAILABLE = available_models()
MODEL_CHOICES = ["llama3.2:1b", "llama3.2:3b", "qwen2.5:7b"]
INSTALLED_CHOICES = [m for m in MODEL_CHOICES if any(m in a for a in AVAILABLE)]


# ---------- HEADER ----------
st.title("💬 Ask your documents")
st.caption("Fully offline. Your documents never leave your machine.")


# ---------- SIDEBAR ----------
with st.sidebar:
    st.header("⚙️  Settings")

    # Theme toggle
    theme_choice = st.radio(
        "Theme",
        options=["dark", "light"],
        index=["dark", "light"].index(st.session_state.theme),
        horizontal=True,
        key="theme_radio",
    )
    if theme_choice != st.session_state.theme:
        st.session_state.theme = theme_choice
        st.rerun()

    # Language
    codes = [c for c, _ in list_languages()]
    names = dict(list_languages())
    chosen_lang = st.selectbox(
        "Answer language",
        options=codes,
        index=codes.index(st.session_state.lang),
        format_func=lambda c: names[c],
    )
    if chosen_lang != st.session_state.lang:
        st.session_state.lang = chosen_lang
        st.session_state.history = []
        st.rerun()

    # Model
    if INSTALLED_CHOICES:
        chosen_model = st.selectbox(
            "Model",
            options=INSTALLED_CHOICES,
            index=INSTALLED_CHOICES.index(st.session_state.model)
                  if st.session_state.model in INSTALLED_CHOICES else 0,
        )
        if chosen_model != st.session_state.model:
            st.session_state.model = chosen_model
            st.caption("1b = faster, 3b = better answers")
    else:
        st.warning("No models installed.")
        st.code("ollama pull llama3.2:3b", language="bash")

    st.divider()
    st.header("📄 Documents")

    uploads = st.file_uploader(
        "Upload documents",
        type=["pdf", "txt", "md", "docx", "xlsx", "pptx"],
        accept_multiple_files=True,
    )
    if uploads:
        DATA_DIR.mkdir(exist_ok=True)
        for f in uploads:
            (DATA_DIR / f.name).write_bytes(f.getvalue())
        st.success(f"Saved {len(uploads)} file(s).")
        uploads = None

    disk_files = (
        sorted(p.name for p in DATA_DIR.iterdir() if p.is_file() and p.name != ".gitkeep")
        if DATA_DIR.exists() else []
    )
    if disk_files:
        with st.expander(f"Files on disk ({len(disk_files)})"):
            for name in disk_files:
                st.write(f"• `{name}`")
    else:
        st.info("No files yet.")

    col1, col2 = st.columns(2)
    with col1:
        ingest_clicked = st.button("Ingest", disabled=not disk_files, use_container_width=True)
    with col2:
        reset_clicked = st.button("Clear", use_container_width=True)

    if reset_clicked:
        with st.spinner("Clearing..."):
            store.reset()
        st.session_state.history = []
        st.session_state.source_filter = None
        st.rerun()

    if ingest_clicked:
        with st.spinner("Reading and indexing..."):
            store.reset()
            chunks = chunk_documents(load_documents(DATA_DIR), CHUNK_SIZE, CHUNK_OVERLAP)
            store.add_chunks(chunks)
        st.session_state.history = []
        st.success(f"Ready — {store.count()} chunks indexed.")
        st.rerun()

    # Query scope picker
    if store.count() > 0:
        st.divider()
        sources = store.list_sources()
        if st.session_state.source_filter and st.session_state.source_filter not in sources:
            st.session_state.source_filter = None
        options = ["All documents"] + sources
        current = st.session_state.source_filter
        selected = st.selectbox(
            "Search in:",
            options=options,
            index=0 if current is None else options.index(current),
        )
        new_filter = None if selected == "All documents" else selected
        if new_filter != st.session_state.source_filter:
            st.session_state.source_filter = new_filter
            st.session_state.history = []
            st.rerun()

    if st.button("New conversation", use_container_width=True):
        st.session_state.history = []
        st.rerun()


# ---------- MAIN CHAT ----------
if store.count() == 0:
    st.info("👈 Upload documents and click **Ingest** to start.")
    st.stop()

if st.session_state.source_filter:
    st.markdown(f"🔎 *Searching in: `{st.session_state.source_filter}`*")

# render history
for msg in st.session_state.history:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

# input
question = st.chat_input("Ask a question about your documents...")
if question:
    with st.chat_message("user"):
        st.write(question)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            result = answer(
                question,
                st.session_state.history,
                language=st.session_state.lang,
                source_filter=st.session_state.source_filter,
            )
        st.write(result["answer"])

        if result.get("refused"):
            st.caption("_The answer wasn't found in your documents. Try rephrasing._")

    st.session_state.history.append({"role": "user", "content": question})
    st.session_state.history.append({"role": "assistant", "content": result["answer"]})