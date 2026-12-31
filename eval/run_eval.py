import re
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.rag import answer

QUESTIONS_FILE = Path(__file__).parent / "questions.json"

REFUSAL_PATTERNS = [
    "could not find", "couldn't find", "cannot find", "can't find",
    "not in the documents", "not in the provided context",
    "no information", "not mentioned", "does not contain",
    "doesn't contain", "not present",
]
 

def is_refusal(text: str) -> bool:
    low = text.lower()
    return any(p in low for p in REFUSAL_PATTERNS)

def keyword_match(answer: str, expected: str) -> tuple[bool, list[str]]:
    if "fill in" in expected.lower():
        return False, ["<expected not filled in>"]
    answer_low = answer.lower()
    expected_low = expected.lower()

    pieces = re.split(r"[,;|]| and | or ", expected_low)
    keywords = []
    for p in pieces:
        p = p.strip(" .,;:()[]'\"")
        if len(p) <= 2:
            continue
        keywords.append(p)

    if not keywords:
        return False, ["<no keywords>"]

    missing = []
    for kw in keywords:
        if kw in answer_low:
            continue
        kw_words = [w for w in kw.split() if len(w) > 3]
        if kw_words and all(w in answer_low for w in kw_words):
            continue
        missing.append(kw)

    passed = len(missing) <= len(keywords) // 2
    return passed, missing
def evaluate_question(q: dict, idx: int, total: int) -> dict:
    t0 = time.perf_counter()
    result = answer(q["question"])
    elapsed = time.perf_counter() - t0

    answer_text = result["answer"]
    refused = is_refusal(answer_text)
    correct_source = any(
        q["source"] and q["source"].lower() in s["source"].lower()
        for s in result["sources"]
    )

    reason = ""
    if q["in_docs"]:
        kw_pass, missing = keyword_match(answer_text, q["expected"])
        passed = (not refused) and correct_source and kw_pass
        if not passed:
            if refused:
                reason = "refused but answer should be in docs"
            elif not correct_source:
                reason = f"wrong source (got {[s['source'] for s in result['sources']]})"
            elif not kw_pass:
                reason = f"missing keywords: {missing}"
    else:
        passed = refused
        if not passed:
            reason = "did not refuse"

    return {
        "id": q["id"],
        "question": q["question"],
        "in_docs": q["in_docs"],
        "passed": passed,
        "refused": refused,
        "correct_source": correct_source,
        "reason": reason,
        "answer": answer_text,
        "sources": [s["source"] for s in result["sources"]],
        "elapsed_s": elapsed,
        "timings": result["timings"],
    }


def main():
    questions = json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))
    results = []
    for i, q in enumerate(questions, start=1):
        print(f"[{i}/{len(questions)}] {q['question'][:60]}...", flush=True)
        results.append(evaluate_question(q, i, len(questions)))

    passed = sum(1 for r in results if r["passed"])
    total = len(results)
    print(f"\n{'=' * 60}")
    print(f"SCORE: {passed}/{total} ({passed / total * 100:.0f}%)")
    print(f"{'=' * 60}\n")

    for r in results:
        status = "✅" if r["passed"] else "❌"
        print(f"{status} [{r['id']}] {r['question'][:60]}")
        print(f"     refused={r['refused']} src_ok={r['correct_source']} time={r['elapsed_s']:.1f}s")
        if not r["passed"]:
            print(f"     reason: {r['reason']}")
            print(f"     → {r['answer'][:200]}")
            print(f"     sources: {r['sources']}")
        print()

    in_doc = [r for r in results if r["in_docs"]]
    out_doc = [r for r in results if not r["in_docs"]]
    print(f"In-doc:     {sum(1 for r in in_doc if r['passed'])}/{len(in_doc)}")
    print(f"Not-in-doc: {sum(1 for r in out_doc if r['passed'])}/{len(out_doc)}")

    times = [r["elapsed_s"] for r in results]
    print(f"Time: avg={sum(times)/len(times):.1f}s, max={max(times):.1f}s, min={min(times):.1f}s")

    first = [r["timings"]["first_token_ms"] / 1000 for r in results]
    print(f"First word: avg={sum(first)/len(first):.1f}s, max={max(first):.1f}s")

    print("Where the time goes (avg per question):")
    for label, key in [("retrieval", "retrieval_ms"), ("model load", "load_ms"),
                       ("reading prompt", "prompt_ms"), ("writing answer", "gen_only_ms")]:
        print(f"  {label:<15} {sum(r['timings'][key] for r in results) / len(results) / 1000:.1f}s")

    out_file = Path(__file__).parent / "results.json"
    out_file.write_text(json.dumps(results, indent=2))
    print(f"\nFull results saved to {out_file}")


if __name__ == "__main__":
    main()