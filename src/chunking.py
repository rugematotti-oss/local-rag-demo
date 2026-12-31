import re


def chunk_text_fixed(text: str, size: int, overlap: int) -> list[str]:
    """Original fixed-size chunker. Kept for A/B comparison on Day 3."""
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


def _split_long_paragraph(p: str, size: int) -> list[str]:
    """Split an over-long paragraph on line, then sentence, then word boundaries.

    Tables have no sentence breaks: without the word fallback one table becomes
    a single huge chunk, and the LLM has to read all of it on every question.
    """
    sentences = []
    for s in re.split(r"\n+|(?<=[.!?])\s+", p):
        while len(s) > size:
            cut = s.rfind(" ", 0, size)
            cut = cut if cut > 0 else size
            sentences.append(s[:cut])
            s = s[cut:].strip()
        if s:
            sentences.append(s)
    out, buf = [], ""
    for s in sentences:
        if len(buf) + len(s) + 1 <= size:
            buf = f"{buf} {s}".strip()
        else:
            if buf:
                out.append(buf)
            buf = s
    if buf:
        out.append(buf)
    return out


def chunk_text(text: str, size: int, overlap: int) -> list[str]:
    """Paragraph-aware chunking: keep structure, pack paragraphs, carry overlap."""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    # If extraction gave us no blank lines, fall back to line breaks
    if len(paragraphs) <= 1:
        paragraphs = [p.strip() for p in text.split("\n") if p.strip()]

    # Break over-long paragraphs into sentence-sized pieces
    pieces = []
    for p in paragraphs:
        if len(p) <= size:
            pieces.append(p)
        else:
            pieces.extend(_split_long_paragraph(p, size))

    # Pack pieces into chunks
    chunks, buf = [], ""
    for p in pieces:
        if len(buf) + len(p) + 2 <= size:
            buf = f"{buf}\n\n{p}" if buf else p
        else:
            if buf:
                chunks.append(buf)
            buf = p
    if buf:
        chunks.append(buf)

    # Carry overlap from the tail of the previous chunk
    if overlap > 0 and len(chunks) > 1:
        out = [chunks[0]]
        for i in range(1, len(chunks)):
            tail = chunks[i - 1][-overlap:]
            # start the tail at a word boundary
            sp = tail.find(" ")
            if sp != -1:
                tail = tail[sp + 1:]
            out.append(f"{tail}\n\n{chunks[i]}".strip())
        chunks = out

    return [c for c in chunks if c]


def chunk_documents(docs: list[dict], size: int, overlap: int) -> list[dict]:
    out = []
    for doc in docs:
        for n, piece in enumerate(chunk_text(doc["text"], size, overlap)):
            out.append({
                "text": f"[{doc['source']} p.{doc['page']}]\n{piece}",
                "source": doc["source"],
                "page": doc["page"],
                "id": f"{doc['source']}-p{doc['page']}-c{n}",
            })
    return out