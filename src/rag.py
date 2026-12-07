import ollama
from config import LLM_MODEL, TOP_K
from src.store import query

SYSTEM_PROMPT = (
    "You answer questions using ONLY the context provided. "
    "If the answer is not in the context, reply exactly: "
    "'I could not find that in the documents.' "
    "Never use outside knowledge. Be concise and precise."
)


def answer(question: str) -> dict:
    hits = query(question, TOP_K)
    if not hits:
        return {"answer": "No documents have been ingested yet.", "sources": []}

    context = "\n\n".join(
        f"[{h['source']} p.{h['page']}]\n{h['text']}" for h in hits
    )
    user_prompt = f"Context:\n{context}\n\nQuestion: {question}"

    response = ollama.chat(
        model=LLM_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        options={"temperature": 0.1},
    )
    return {"answer": response["message"]["content"], "sources": hits}
