import threading
from pathlib import Path
from string import Template

import streamlit as st

from config import DATA_DIR, CHUNK_SIZE, CHUNK_OVERLAP
from src.ingest import load_documents
from src.chunking import chunk_documents
from src import store
from src.rag import answer, warmup
from src.i18n import get_language, list_languages

ROOT = Path(__file__).resolve().parent
LOGO_PATH = ROOT / "assets" / "ubwiru_logo.png"

st.set_page_config(
    page_title="UBWIRU AI · Local Document Assistant",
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

lang = get_language(st.session_state.lang)
ui = lang["ui"]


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
.stApp { background: $bg !important; color: $text !important; }
[data-testid="stHeader"] { background: transparent !important; }
[data-testid="stSidebar"] { background: $sidebar !important; border-right: 1px solid $border !important; }
[data-testid="stSidebar"] * { color: $text; }
h1, h2, h3 { color: $gold_soft !important; letter-spacing: -0.015em; }
.stCaption, [data-testid="stCaptionContainer"], small { color: $muted !important; }
label, .stSelectbox label, .stFileUploader label, .stRadio label { color: $text !important; }
div.stButton > button {
    background: $gold !important; color: $btn_text !important;
    border: 1px solid $gold !important; font-weight: 650 !important;
    border-radius: 8px !important; transition: all 0.15s ease;
}
div.stButton > button:hover {
    background: $cyan !important; color: #04101A !important; border-color: $cyan !important;
}
div.stButton > button:disabled { opacity: 0.4 !important; }
[data-baseweb="select"] > div, .stTextInput input, .stFileUploader section {
    background: $surface !important; border-color: $border !important; color: $text !important;
}
[data-baseweb="popover"], [role="listbox"] { background: $surface !important; color: $text !important; }
[role="option"] { color: $text !important; }
[data-testid="stChatInput"] { background: $surface !important; border: 1px solid $border !important; border-radius: 10px !important; }
[data-testid="stChatInput"] textarea { background: transparent !important; color: $text !important; }
hr { border-color: $border !important; }
[data-testid="stExpander"] { border: 1px solid $border !important; background: $surface !important; }

[class*="st-key-msg_user"] {
    display: flex !important; flex-direction: column !important; align-items: flex-end !important;
}
[class*="st-key-msg_user"] > div { width: fit-content !important; max-width: 78% !important; text-align: right !important; }
[class*="st-key-msg_user"] .stMarkdown { color: $text !important; }

[class*="st-key-msg_assistant"] {
    display: flex !important; flex-direction: column !important; align-items: flex-start !important;
}
[class*="st-key-msg_assistant"] > div { width: fit-content !important; max-width: 78% !important; }
[class*="st-key-msg_assistant"] .stMarkdown { color: $text !important; }
</style>
""")

st.markdown(CSS_TEMPLATE.safe_substitute(PALETTES[st.session_state.theme]), unsafe_allow_html=True)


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
    st.error(ui["ollama_down_error"])
    st.code(st.session_state.ollama_err, language="text")
    st.stop()


def available_models():
    try:
        import ollama
        return [m.model for m in ollama.list().models]
    except Exception:
        return []


AVAILABLE = available_models()
MODEL_CHOICES = ["llama3.2:1b", "llama3.2:3b", "qwen2.5:7b"]
INSTALLED_CHOICES = [m for m in MODEL_CHOICES if any(m in a for a in AVAILABLE)]


@st.cache_resource(show_spinner=False)
def start_warmup(model, language):
    """Once per model/language: load models in the background while the user types."""
    threading.Thread(target=warmup, args=(model, language), daemon=True).start()
    return True


st.title(ui["app_title"])
st.caption(ui["tagline"])


with st.sidebar:
    if LOGO_PATH.exists():
        st.image(str(LOGO_PATH), width="stretch")
    else:
        st.markdown("### UBWIRU AI")
    st.markdown(
        "<div style='text-align:center; font-size:0.72rem; letter-spacing:0.16em; "
        f"color:{PALETTES[st.session_state.theme]['muted']}; margin-top:-4px; margin-bottom:14px;'>"
        "UNLEASHING GLOBAL POTENTIAL</div>",
        unsafe_allow_html=True,
    )

    st.header(ui["settings_header"])

    theme_choice = st.radio(
        ui["theme_label"],
        options=["dark", "light"],
        index=["dark", "light"].index(st.session_state.theme),
        horizontal=True,
        key="theme_radio",
        format_func=lambda x: ui["theme_dark"] if x == "dark" else ui["theme_light"],
    )
    if theme_choice != st.session_state.theme:
        st.session_state.theme = theme_choice
        st.rerun()

    codes = [c for c, _ in list_languages()]
    names = dict(list_languages())
    chosen_lang = st.selectbox(
        ui["language_label"],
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
            ui["model_label"],
            options=INSTALLED_CHOICES,
            index=INSTALLED_CHOICES.index(st.session_state.model)
            if st.session_state.model in INSTALLED_CHOICES else 0,
        )
        if chosen_model != st.session_state.model:
            st.session_state.model = chosen_model
            st.caption(ui["model_hint"])
    else:
        st.warning(ui["no_models_installed"])
        st.code("ollama pull llama3.2:3b", language="bash")

    st.divider()
    st.header(ui["documents_header"])

    uploads = st.file_uploader(
        ui["upload_label"],
        type=["pdf", "txt", "md", "docx", "xlsx", "pptx"],
        accept_multiple_files=True,
    )
    if uploads:
        DATA_DIR.mkdir(exist_ok=True)
        for f in uploads:
            (DATA_DIR / f.name).write_bytes(f.getvalue())
        st.success(ui["saved_files"].format(n=len(uploads)))
        uploads = None

    disk_files = (
        sorted(p.name for p in DATA_DIR.iterdir() if p.is_file() and p.name != ".gitkeep")
        if DATA_DIR.exists() else []
    )
    if disk_files:
        with st.expander(ui["files_on_disk"].format(n=len(disk_files))):
            for name in disk_files:
                st.write(f"• `{name}`")
    else:
        st.info(ui["no_files_yet"])

    col1, col2 = st.columns(2)
    with col1:
        ingest_clicked = st.button(
            ui["ingest_button"], disabled=not disk_files, width="stretch"
        )
    with col2:
        reset_clicked = st.button(ui["clear_button"], width="stretch")

    if reset_clicked:
        with st.spinner(ui["clearing_spinner"]):
            store.reset()
        st.session_state.history = []
        st.session_state.source_filter = None
        st.rerun()

    if ingest_clicked:
        with st.spinner(ui["indexing_spinner"]):
            store.reset()
            chunks = chunk_documents(load_documents(DATA_DIR), CHUNK_SIZE, CHUNK_OVERLAP)
            store.add_chunks(chunks)
        st.session_state.history = []
        st.success(ui["ready_chunks"].format(n=store.count()))
        st.rerun()

    if store.count() > 0:
        st.divider()
        sources = store.list_sources()
        if st.session_state.source_filter and st.session_state.source_filter not in sources:
            st.session_state.source_filter = None
        options = ["All documents"] + sources
        current = st.session_state.source_filter
        selected = st.selectbox(
            ui["search_in_label"],
            options=options,
            index=0 if current is None else options.index(current),
            format_func=lambda x: ui["all_documents"] if x == "All documents" else x,
        )
        new_filter = None if selected == "All documents" else selected
        if new_filter != st.session_state.source_filter:
            st.session_state.source_filter = new_filter
            st.session_state.history = []
            st.rerun()

    if st.button(ui["new_conversation"], width="stretch"):
        st.session_state.history = []
        st.rerun()


start_warmup(st.session_state.model, st.session_state.lang)

if store.count() == 0:
    st.info(ui["upload_to_start"])
    st.stop()

if st.session_state.source_filter:
    st.markdown(ui["searching_in"].format(name=st.session_state.source_filter))


def _bubble(role: str, content: str, suffix):
    with st.container(key=f"msg_{role}_{suffix}"):
        st.markdown(content)


for i, msg in enumerate(st.session_state.history):
    _bubble(msg["role"], msg["content"], i)

question = st.chat_input(ui["chat_placeholder"])
if question:
    _bubble("user", question, "live")
    with st.container(key="msg_assistant_live"):
        live = st.empty()
        live.markdown(f"_{ui['thinking']}_")
        result = answer(
            question,
            st.session_state.history,
            language=st.session_state.lang,
            source_filter=st.session_state.source_filter,
            model=st.session_state.model,
            on_token=live.markdown,
        )
        live.markdown(result["answer"])
    if result.get("refused"):
        st.caption(ui["refusal_caption"])

    st.session_state.history.append({"role": "user", "content": question})
    st.session_state.history.append({"role": "assistant", "content": result["answer"]})