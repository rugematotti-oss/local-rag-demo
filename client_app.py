import time
from pathlib import Path
from string import Template

import streamlit as st

from config import DATA_DIR, CHUNK_SIZE, CHUNK_OVERLAP
from src.ingest import load_documents
from src.chunking import chunk_documents
from src import store
from src.rag import answer
from src.i18n import get_language, list_languages

ROOT = Path(__file__).resolve().parent
LOGO_PATH = ROOT / "assets" / "ubwiru_logo.png"

st.set_page_config(
    page_title="UBWIRU AI — Local Document Assistant",
    page_icon=str(LOGO_PATH) if LOGO_PATH.exists() else "💬",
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


# ---------------- THEME / BRAND COLORS ----------------
PALETTES = {
    "dark": {
        "bg": "radial-gradient(circle at 12% 0%, #0C2A40 0%, #061420 48%, #04101A 100%)",
        "sidebar": "#05121E",
        "surface": "#0B2033",
        "border": "rgba(201, 162, 75, 0.38)",
        "gold": "#D4AF5F",
        "gold_soft": "#E2BE72",
        "cyan": "#38D6F5",
        "text": "#E6EDF3",
        "muted": "#8FB3C9",
        "btn_text": "#061420",
    },
    "light": {
        "bg": "linear-gradient(165deg, #F7F5EF 0%, #EEF4F7 55%, #F6F1E4 100%)",
        "sidebar": "#F1F5F8",
        "surface": "#FFFFFF",
        "border": "rgba(154, 118, 40, 0.35)",
        "gold": "#9A7628",
        "gold_soft": "#7C5E1E",
        "cyan": "#0B7285",
        "text": "#0A1F33",
        "muted": "#52687A",
        "btn_text": "#FFFFFF",
    },
}

CSS_TEMPLATE = Template("""
<style>
/* App background */
.stApp {
    background: $bg !important;
    color: $text !important;
}
[data-testid="stHeader"] {
    background: transparent !important;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: $sidebar !important;
    border-right: 1px solid $border !important;
}
[data-testid="stSidebar"] * {
    color: $text;
}

/* Headings & captions */
h1, h2, h3 {
    color: $gold_soft !important;
    letter-spacing: -0.015em;
}
.stCaption, [data-testid="stCaptionContainer"], small {
    color: $muted !important;
}

/* Labels */
label, .stSelectbox label, .stFileUploader label, .stRadio label {
    color: $text !important;
}

/* Buttons */
div.stButton > button {
    background: $gold !important;
    color: $btn_text !important;
    border: 1px solid $gold !important;
    font-weight: 650 !important;
    border-radius: 8px !important;
    transition: all 0.15s ease;
}
div.stButton > button:hover {
    background: $cyan !important;
    color: #04101A !important;
    border-color: $cyan !important;
}
div.stButton > button:disabled {
    opacity: 0.4 !important;
}

/* Inputs, selects, uploader */
[data-baseweb="select"] > div,
.stTextInput input,
.stFileUploader section {
    background: $surface !important;
    border-color: $border !important;
    color: $text !important;
}
[data-baseweb="popover"], [role="listbox"] {
    background: $surface !important;
    color: $text !important;
}
[role="option"] {
    color: $text !important;
}

/* Chat input bar */
[data-testid="stChatInput"] {
    background: $surface !important;
    border: 1px solid $border !important;
    border-radius: 10px !important;
}
[data-testid="stChatInput"] textarea {
    background: transparent !important;
    color: $text !important;
}

/* Dividers */
hr {
    border-color: $border !important;
}

/* Expandables */
[data-testid="stExpander"] {
    border: 1px solid $border !important;
    background: $surface !important;
}

/* ---- Chat alignment: user right, assistant left (no colored bubble boxes) ---- */
[class*="st-key-msg_user"] {
    display: flex !important;
    flex-direction: column !important;
    align-items: flex-end !important;
}
[class*="st-key-msg_user"] > div {
    width: fit-content !important;
    max-width: 78% !important;
    text-align: right !important;
}
[class*="st-key-msg_user"] .stMarkdown {
    color: $text !important;
}

[class*="st-key-msg_assistant"] {
    display: flex !important;
    flex-direction: column !important;
    align-items: flex-start !important;
}
[class*="st-key-msg_assistant"] > div {
    width: fit-content !important;
    max-width: 78% !important;
}
[class*="st-key-msg_assistant"] .stMarkdown {
    color: $text !important;
}
</style>
""")

palette = PALETTES[st.session_state.theme]
st.markdown(CSS_TEMPLATE.safe_substitute(palette), unsafe_allow_html=True)


# ---------------- OLLAMA HEALTH ----------------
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


# ---------------- MODEL LIST ----------------
def available_models():
    try:
        import ollama
        return [
            m["name"].split(":")[0] + ":" + m["name"].split(":")[1]
            if ":" in m["name"] else m["name"]
            for m in ollama.list().get("models", [])
        ]
    except Exception:
        return []


AVAILABLE = available_models()
MODEL_CHOICES = ["llama3.2:1b", "llama3.2:3b", "qwen2.5:7b"]
INSTALLED_CHOICES = [m for m in MODEL_CHOICES if any(m in a for a in AVAILABLE)]


# ---------------- HEADER ----------------
st.title("UBWIRU AI · Local Document Assistant")
st.caption("Unleashing Global Potential · Fully offline · Your documents never leave this machine.")


# ---------------- SIDEBAR ----------------
with st.sidebar:
    if LOGO_PATH.exists():
        st.image(str(LOGO_PATH), use_container_width=True)
    else:
        st.markdown("### UBWIRU AI")
    st.markdown(
        "<div style='text-align:center; font-size:0.72rem; letter-spacing:0.16em; "
        f"color:{palette['muted']}; margin-top:-4px; margin-bottom:14px;'>"
        "UNLEASHING GLOBAL POTENTIAL</div>",
        unsafe_allow_html=True,
    )

    st.header("⚙️  Settings")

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


# ---------------- MAIN CHAT ----------------
if store.count() == 0:
    st.info("👈 Upload documents and click **Ingest** to start.")
    st.stop()

if st.session_state.source_filter:
    st.markdown(f"🔎 *Searching in: `{st.session_state.source_filter}`*")


def _bubble(role: str, content: str, suffix):
    with st.container(key=f"msg_{role}_{suffix}"):
        st.markdown(content)


for i, msg in enumerate(st.session_state.history):
    _bubble(msg["role"], msg["content"], i)

question = st.chat_input("Ask a question about your documents...")
if question:
    _bubble("user", question, "live")
    with st.spinner("Thinking..."):
        result = answer(
            question,
            st.session_state.history,
            language=st.session_state.lang,
            source_filter=st.session_state.source_filter,
        )
    _bubble("assistant", result["answer"], "live")
    if result.get("refused"):
        st.caption("_The answer wasn't found in your documents. Try rephrasing._")

    st.session_state.history.append({"role": "user", "content": question})
    st.session_state.history.append({"role": "assistant", "content": result["answer"]})