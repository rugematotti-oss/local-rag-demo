import re
import time

import ollama
import config

from src.store import query
from src.embeddings import embed
from src.i18n import get_language, all_refusals

LLM_MODEL = getattr(config, "LLM_MODEL", "llama3.2:3b")
TOP_K = getattr(config, "TOP_K", 2)
MAX_OUTPUT_TOKENS = getattr(config, "MAX_OUTPUT_TOKENS", 80)
MAX_HISTORY_MESSAGES = getattr(config, "MAX_HISTORY_MESSAGES", 2)

FAST_MODEL = getattr(config, "FAST_MODEL", "qwen2.5:0.5b")
FAST_TOP_K = getattr(config, "FAST_TOP_K", 1)
FAST_MAX_OUTPUT_TOKENS = getattr(config, "FAST_MAX_OUTPUT_TOKENS", 64)
FAST_NUM_CTX = getattr(config, "FAST_NUM_CTX", 1024)
FAST_NUM_BATCH = getattr(config, "FAST_NUM_BATCH", 1024)
FAST_CHUNK_CHARS = getattr(config, "FAST_CHUNK_CHARS", 600)
NUM_THREAD = getattr(config, "NUM_THREAD", None)
NUM_CTX = getattr(config, "NUM_CTX", 2048)
KEEP_ALIVE = getattr(config, "KEEP_ALIVE", "30m")

BASE_SYSTEM_PROMPT = (
    "You are a helpful assistant answering questions about the user's documents. "
    "Use the retrieved context blocks below when they are relevant. "
    "Each context block begins with its source in brackets, like '[filename.pdf p.N]'. "
    "When you use information from a block, cite it by copying its bracket verbatim. "
    "If the user asks whether a person, product, or item is mentioned, check the context "
    "carefully — including lists and team/group rosters — and answer directly. "
    "Keep answers short and conversational — this is a chat, not a report. "
    "Start directly with the answer: no opener like 'According to the context', "
    "no closing summary. "
    "Never invent page numbers, filenames, or facts."
)

FAST_SYSTEM_PROMPT = (
    "You answer questions about the user's documents using ONLY the context below. "
    "Each block starts with [filename p.N]. Cite the bracket you used. "
    "If asked whether a person, product or item is mentioned, check lists and rosters carefully. "
    "If the answer is not in the context, reply exactly: '{refusal}' followed by one short "
    "sentence suggesting the user rephrase. "
    "Use 1-2 sentences. Never invent page numbers, filenames or facts. {instruction}"
)


def _build_system_prompt(lang):
    return (
        BASE_SYSTEM_PROMPT
        + " If the answer is genuinely not in the context, reply with exactly: "
        + f"'{lang['refusal']}' followed by one short sentence suggesting the "
        + f"user rephrase — for example: '{lang['suggest_rephrase']}'. "
        + lang["instruction"]
    )


def _build_fast_system_prompt(lang):
    return FAST_SYSTEM_PROMPT.format(
        refusal=lang["refusal"],
        instruction=lang["instruction"],
    )


def _is_refusal(answer_text):
    low = answer_text.lower()
    return any(r.lower() in low for r in all_refusals())


def _context_block(hit):
    """Chunks are stored with their '[file p.N]' header; don't send it twice."""
    header = f"[{hit['source']} p.{hit['page']}]"
    text = hit["text"]
    return text if text.startswith(header) else f"{header}\n{text}"


def _verify_citations(answer_text, hits):
    real_pages = {h["page"] for h in hits}
    cited = {int(n) for n in re.findall(r"p\.(\d+)", answer_text)}
    return answer_text, sorted(cited - real_pages)


def _build_options(fast):
    options = {
        "temperature": 0,
        "num_predict": FAST_MAX_OUTPUT_TOKENS if fast else MAX_OUTPUT_TOKENS,
        "num_ctx": FAST_NUM_CTX if fast else NUM_CTX,
    }
    if fast:
        options["num_batch"] = FAST_NUM_BATCH
    if NUM_THREAD:
        options["num_thread"] = int(NUM_THREAD)
    return options


def warmup(model=None, language="en"):
    """Load both models and pre-read the system prompt before the first question.

    Uses the same num_ctx as answer(): a different value makes Ollama reload.
    """
    try:
        embed(["warmup"])
        ollama.chat(
            model=model or LLM_MODEL,
            messages=[
                {"role": "system", "content": _build_system_prompt(get_language(language))},
                {"role": "user", "content": "Hi"},
            ],
            options={**_build_options(False), "num_predict": 1},
            keep_alive=KEEP_ALIVE,
        )
    except Exception as e:
        print(f"warmup skipped: {e}")


def answer(
    question,
    history=None,
    language="en",
    source_filter=None,
    model=None,
    fast=False,
    on_token=None,
):
    """on_token(text_so_far) is called as the answer is generated, if given."""
    lang = get_language(language)
    use_model = FAST_MODEL if fast else (model or LLM_MODEL)
    k = FAST_TOP_K if fast else TOP_K

    t0 = time.perf_counter()
    hits = query(question, k, source_filter=source_filter)
    t1 = time.perf_counter()

    if not hits:
        return {
            "answer": lang["refusal"],
            "sources": [],
            "fake_citations": [],
            "refused": True,
            "language": language,
            "timings": {
                "retrieval_ms": (t1 - t0) * 1000,
                "generation_ms": 0,
                "first_token_ms": (t1 - t0) * 1000,
                "total_ms": (t1 - t0) * 1000,
                "prompt_tokens": 0,
                "gen_tokens": 0,
                "load_ms": 0,
                "prompt_ms": 0,
                "gen_only_ms": 0,
                "tokens_per_sec": 0,
            },
        }

    if fast:
        context = "\n\n".join(_context_block(h)[:FAST_CHUNK_CHARS] for h in hits)
    else:
        context = "\n\n".join(_context_block(h) for h in hits)

    user_prompt = f"Context:\n{context}\n\nQuestion: {question}"

    if fast:
        messages = [
            {"role": "system", "content": _build_fast_system_prompt(lang)},
            {"role": "user", "content": user_prompt},
        ]
    else:
        messages = [{"role": "system", "content": _build_system_prompt(lang)}]
        if history:
            messages.extend(history[-MAX_HISTORY_MESSAGES:])
        messages.append({"role": "user", "content": user_prompt})

    text = ""
    t_first = None
    response = {}
    for response in ollama.chat(
        model=use_model,
        messages=messages,
        options=_build_options(fast),
        keep_alive=KEEP_ALIVE,
        stream=True,
    ):
        piece = response["message"]["content"] or ""
        if not piece:
            continue
        if t_first is None:
            t_first = time.perf_counter()
        text += piece
        if on_token:
            on_token(text)
    t2 = time.perf_counter()

    answer_text, fake = _verify_citations(text, hits)
    refused = _is_refusal(answer_text)

    prompt_tokens = response.get("prompt_eval_count") or 0
    gen_tokens = response.get("eval_count") or 0
    prompt_ns = response.get("prompt_eval_duration") or 0
    gen_ns = response.get("eval_duration") or 0

    timings = {
        "retrieval_ms": (t1 - t0) * 1000,
        "generation_ms": (t2 - t1) * 1000,
        "first_token_ms": ((t_first or t2) - t0) * 1000,
        "total_ms": (t2 - t0) * 1000,
        "prompt_tokens": prompt_tokens,
        "gen_tokens": gen_tokens,
        "load_ms": (response.get("load_duration") or 0) / 1e6,
        "prompt_ms": prompt_ns / 1e6,
        "gen_only_ms": gen_ns / 1e6,
        "tokens_per_sec": (gen_tokens / (gen_ns / 1e9)) if gen_ns else 0,
    }
    return {
        "answer": answer_text,
        "sources": hits,
        "fake_citations": fake,
        "refused": refused,
        "language": language,
        "timings": timings,
    }