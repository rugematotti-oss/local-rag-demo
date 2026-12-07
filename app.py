import streamlit as st
from config import DATA_DIR, CHUNK_SIZE, CHUNK_OVERLAP
from src.ingest import load_documents
from src.chunking import chunk_documents
from src import store
from src.rag import answer

st.set_page_config(page_title="Local RAG Demo", page_icon="📄")
st.title("Local RAG Demo")
st.caption("Runs fully offline. Your documents never leave this machine.")

with st.sidebar:
    st.header("Documents")
    uploads = st.file_uploader(
        "Add PDF, TXT or MD files", type=["pdf", "txt", "md"], accept_multiple_files=True
    )
    if st.button("Ingest documents") and uploads:
        DATA_DIR.mkdir(exist_ok=True)
        for f in uploads:
            (DATA_DIR / f.name).write_bytes(f.getbuffer())
        with st.spinner("Reading, chunking and embedding..."):
            store.reset()
            chunks = chunk_documents(load_documents(DATA_DIR), CHUNK_SIZE, CHUNK_OVERLAP)
            store.add_chunks(chunks)
        st.success(f"Stored {store.count()} chunks.")
    st.write(f"Chunks in store: {store.count()}")

question = st.text_input("Ask a question about your documents")
if question:
    with st.spinner("Thinking..."):
        result = answer(question)
    st.subheader("Answer")
    st.write(result["answer"])
    with st.expander("Sources used"):
        for s in result["sources"]:
            st.markdown(f"**{s['source']}**, page {s['page']} (distance {s['distance']:.3f})")
            st.caption(s["text"])
