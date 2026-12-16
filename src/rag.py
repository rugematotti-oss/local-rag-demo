import re
import time
import ollama
from config import LLM_MODEL, TOP_K, MAX_OUTPUT_TOKENS, MAX_HISTORY_MESSAGES
from src.store import query
from src.i18n import get_language, all_refusals

REFUSAL = "I could not find that in the documents."

BASE_SYSTEM_PROMPT = (
    "You are a helpful assistant answering questions about the user's documents. "
    "Use the retrieved context blocks below when they are relevant. "
    "Each context block begins with its source in brackets, like '[filename.pdf p.N]'. "
    "When you use information from a block, cite it by copying its bracket verbatim. "
    "If the user asks whether a person, product, or item is mentioned, check the context "
    "carefully — including lists and team/group rosters — and answer directly. "
    "Keep answers short and conversational — this is a chat, not a report. "
    "Never invent page numbers, filenames, or facts."
)


def _build_system_prompt(lang: dict) -> str:
    return (
        BASE_SYSTEM_PROMPT
        + " If the answer is genuinely not in the context, reply with exactly: "
        + f"'{lang['refusal']}' followed by one short sentence suggesting the "
        + f"user rephrase — for example: '{lang['suggest_rephrase']}'. "
        + lang["instruction"]
    )


def _verify_citations(answer_text, hits):
    real_pages = {h["page"] for h in hits}
    cited = {int(n) for n in re.findall(r"p\.(\d+)", answer_text)}
    return answer_text, sorted(cited - real_pages)


def _is_refusal(answer_text: str) -> bool:
    low = answer_text.lower()
    return any(r.lower() in low for r in all_refusals())

def answer(question: str, history=None, language: str = "en", source_filter: str | None = None, model: str | None = None):
    lang = get_language(language)
    t0 = time.perf_counter()

    hits = query(question, TOP_K, source_filter=source_filter)
    t1 = time.perf_counter()

    if not hits:
        if source_filter:
            return {
                "answer": lang["refusal"],
                "sources": [],
                "fake_citations": [],
                "refused": True,
                "language": language,
                "timings": {"retrieval_ms": (t1 - t0) * 1000, "generation_ms": 0,
                            "total_ms": (t1 - t0) * 1000, "prompt_tokens": 0,
                            "gen_tokens": 0, "prompt_ms": 0, "gen_only_ms": 0,
                            "tokens_per_sec": 0},
            }
        return {
            "answer": "No documents ingested yet.",
            "sources": [],
            "fake_citations": [],
            "refused": False,
            "language": language,
            "timings": {"retrieval_ms": (t1 - t0) * 1000, "generation_ms": 0,
                        "total_ms": (t1 - t0) * 1000, "prompt_tokens": 0,
                        "gen_tokens": 0, "prompt_ms": 0, "gen_only_ms": 0,
                        "tokens_per_sec": 0},
        }

    context = "\n\n".join(f"[{h['source']} p.{h['page']}]\n{h['text']}" for h in hits)
    user_prompt = f"Context:\n{context}\n\nQuestion: {question}"

    messages = [{"role": "system", "content": _build_system_prompt(lang)}]
    if history:
        messages.extend(history[-MAX_HISTORY_MESSAGES:])
    messages.append({"role": "user", "content": user_prompt})

    response = ollama.chat(
        model=model or LLM_MODEL,
        messages=messages,
        options={"temperature": 0, "num_predict": MAX_OUTPUT_TOKENS, "num_ctx": 2048},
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
            "refused": refused, "language": language, "timings": timings}