import re
import time
import ollama
from config import LLM_MODEL, TOP_K
from src.store import query

REFUSAL = "I could not find that in the documents."

SYSTEM_PROMPT = (
    "You are a helpful assistant answering questions about the user's documents. "
    "Use the retrieved context blocks below when they are relevant. "
    "Each context block begins with its source in brackets, like '[filename.pdf p.N]'. "
    "When you use information from a block, cite it by copying its bracket verbatim. "
    "If the user asks whether a person, product, or item is mentioned, check the context "
    "carefully — including lists and team/group rosters — and answer directly. "
    f"If the answer is genuinely not in the context, reply with exactly: '{REFUSAL}' "
    "followed by one short sentence suggesting the user rephrase the question or try "
    "different keywords, since the document may cover it under different wording. "
    "Keep answers short and conversational — this is a chat, not a report. "
    "Never invent page numbers, filenames, or facts."
)

MAX_HISTORY_MESSAGES = 6   # was 10 — less context = faster prefill
MAX_OUTPUT_TOKENS = 120    # cap rambling answers


def _verify_citations(answer_text, hits):
    real_pages = {h["page"] for h in hits}
    cited = {int(n) for n in re.findall(r"p\.(\d+)", answer_text)}
    return answer_text, sorted(cited - real_pages)


def _is_refusal(answer_text):
    return answer_text.strip().startswith(REFUSAL)


def answer(question, history=None):
    t0 = time.perf_counter()

    hits = query(question, TOP_K)
    t1 = time.perf_counter()

    if not hits:
        return {
            "answer": f"{REFUSAL} Try rephrasing your question.",
            "sources": [],
            "fake_citations": [],
            "refused": True,
            "timings": {"retrieval_ms": (t1 - t0) * 1000, "generation_ms": 0,
                        "total_ms": (t1 - t0) * 1000, "prompt_tokens": 0,
                        "gen_tokens": 0, "prompt_ms": 0, "gen_only_ms": 0,
                        "tokens_per_sec": 0},
        }

    context = "\n\n".join(f"[{h['source']} p.{h['page']}]\n{h['text']}" for h in hits)
    user_prompt = f"Context:\n{context}\n\nQuestion: {question}"

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    if history:
        messages.extend(history[-MAX_HISTORY_MESSAGES:])
    messages.append({"role": "user", "content": user_prompt})

    response = ollama.chat(
        model=LLM_MODEL,
        messages=messages,
        options={
            "temperature": 0,
            "num_predict": MAX_OUTPUT_TOKENS,
        },
        keep_alive="30m",
    )
    t2 = time.perf_counter()

    answer_text, fake = _verify_citations(response["message"]["content"], hits)
    refused = _is_refusal(answer_text)

    prompt_tokens = response.get("prompt_eval_count", 0)
    gen_tokens = response.get("eval_count", 0)
    prompt_ns = response.get("prompt_eval_duration", 0)
    gen_ns = response.get("eval_duration", 0)

    timings = {
        "retrieval_ms": (t1 - t0) * 1000,
        "generation_ms": (t2 - t1) * 1000,
        "total_ms": (t2 - t0) * 1000,
        "prompt_tokens": prompt_tokens,
        "gen_tokens": gen_tokens,
        "prompt_ms": prompt_ns / 1e6,
        "gen_only_ms": gen_ns / 1e6,
        "tokens_per_sec": (gen_tokens / (gen_ns / 1e9)) if gen_ns else 0,
    }
    return {"answer": answer_text, "sources": hits, "fake_citations": fake,
            "refused": refused, "timings": timings}