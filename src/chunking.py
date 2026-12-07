def chunk_text(text: str, size: int, overlap: int) -> list[str]:
    """Split text into overlapping chunks, preferring to cut at whitespace."""
    text = " ".join(text.split())
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            cut = text.rfind(" ", start, end)
            if cut > start + size // 2:
                end = cut
        chunks.append(text[start:end].strip())
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return [c for c in chunks if c]


def chunk_documents(docs: list[dict], size: int, overlap: int) -> list[dict]:
    out = []
    for doc in docs:
        for n, piece in enumerate(chunk_text(doc["text"], size, overlap)):
            out.append({
                "text": piece,
                "source": doc["source"],
                "page": doc["page"],
                "id": f"{doc['source']}-p{doc['page']}-c{n}",
            })
    return out
