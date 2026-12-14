"""Project status snapshot. Run: python eval/status.py"""
import json
import subprocess
import sys
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def section(title):
    print(f"\n{'=' * 70}")
    print(f"  {title}")
    print(f"{'=' * 70}")


def run(cmd):
    try:
        return subprocess.check_output(cmd, shell=True, text=True, stderr=subprocess.STDOUT).strip()
    except subprocess.CalledProcessError as e:
        return f"<error: {e.output.strip()[:200]}>"


# ---------- 1. CONFIG ----------
section("1. CONFIG (config.py)")
try:
    from config import (
        LLM_MODEL, EMBED_MODEL, CHUNK_SIZE, CHUNK_OVERLAP, TOP_K,
        COLLECTION_NAME, DATA_DIR, STORAGE_DIR,
    )
    print(f"LLM_MODEL          = {LLM_MODEL}")
    print(f"EMBED_MODEL        = {EMBED_MODEL}")
    print(f"CHUNK_SIZE         = {CHUNK_SIZE}")
    print(f"CHUNK_OVERLAP      = {CHUNK_OVERLAP}")
    print(f"TOP_K              = {TOP_K}")
    print(f"COLLECTION_NAME    = {COLLECTION_NAME}")
    print(f"DATA_DIR           = {DATA_DIR}")
    print(f"STORAGE_DIR        = {STORAGE_DIR}")
except Exception as e:
    print(f"<config import failed: {e}>")

# ---------- 2. DATA FILES ----------
section("2. DATA FILES (data/)")
data_dir = ROOT / "data"
if data_dir.exists():
    for f in sorted(data_dir.iterdir()):
        if f.is_file():
            print(f"  {f.name:<50} {f.stat().st_size:>8} bytes")
else:
    print("  <data/ does not exist>")

# ---------- 3. VECTOR STORE ----------
section("3. VECTOR STORE (chunks per source)")
try:
    from src.store import get_collection  # adjust if your store.py names it differently
    try:
        col = get_collection()
        data = col.get(include=["metadatas"])
    except Exception:
        # fallback: use module-level collection
        from src import store
        col = store.collection if hasattr(store, "collection") else None
        if col is None:
            print("  <cannot find collection object in src.store — paste src/store.py>")
            data = None
        else:
            data = col.get(include=["metadatas"])
    if data:
        sources = [m.get("source", "?") for m in data["metadatas"]]
        counts = Counter(sources)
        total = sum(counts.values())
        print(f"  Total chunks: {total}")
        for src, n in sorted(counts.items()):
            print(f"    {src:<50} {n:>4} chunks")
        if total == 0:
            print("  <WARNING: 0 chunks in store. Run: rm -rf storage/* && python ingest_cli.py>")
except Exception as e:
    print(f"  <store inspection failed: {type(e).__name__}: {e}>")
    print("  → paste src/store.py if this fails")

# ---------- 4. EVAL RESULTS ----------
section("4. LAST EVAL RESULTS (eval/results.json)")
res_path = ROOT / "eval" / "results.json"
if res_path.exists():
    try:
        results = json.loads(res_path.read_text())
        total = len(results)
        passed = sum(1 for r in results if r.get("passed"))
        print(f"  Score: {passed}/{total} ({passed / total * 100:.0f}%)")
        in_doc = [r for r in results if r.get("in_docs")]
        out_doc = [r for r in results if not r.get("in_docs")]
        print(f"  In-doc:     {sum(1 for r in in_doc if r['passed'])}/{len(in_doc)}")
        print(f"  Not-in-doc: {sum(1 for r in out_doc if r['passed'])}/{len(out_doc)}")
        print("\n  Failed questions:")
        for r in results:
            if not r.get("passed"):
                print(f"    ❌ [{r.get('id')}] {r.get('question', '')[:60]}")
                reason = r.get("reason") or r.get("notes") or "<no reason field — old eval script>"
                print(f"       reason: {reason}")
        print("\n  Per-question status:")
        for r in results:
            mark = "✅" if r.get("passed") else "❌"
            t = r.get("elapsed_s", 0)
            print(f"    {mark} [{r.get('id'):>2}] {t:>5.1f}s  {r.get('question', '')[:70]}")
        times = [r.get("elapsed_s", 0) for r in results if r.get("elapsed_s")]
        if times:
            print(f"\n  Time: avg={sum(times)/len(times):.1f}s  min={min(times):.1f}s  max={max(times):.1f}s")
    except Exception as e:
        print(f"  <parse failed: {e}>")
else:
    print("  <no results yet — run: python eval/run_eval.py>")

# ---------- 5. QUESTIONS.JSON ----------
section("5. EVAL QUESTIONS (eval/questions.json)")
q_path = ROOT / "eval" / "questions.json"
if q_path.exists():
    try:
        qs = json.loads(q_path.read_text())
        print(f"  Total: {len(qs)}")
        placeholders = []
        for q in qs:
            exp = str(q.get("expected", ""))
            flag = ""
            if "fill in" in exp.lower() or "described" in exp.lower() or len(exp) < 4:
                flag = "  ⚠️  placeholder/short expected"
                placeholders.append(q.get("id"))
            print(f"  [{q.get('id'):>2}] in_docs={str(q.get('in_docs')):<5} {q.get('question', '')[:55]}{flag}")
        if placeholders:
            print(f"\n  ⚠️  Fill in expected answers for IDs: {placeholders}")
    except Exception as e:
        print(f"  <parse failed: {e}>")
else:
    print("  <eval/questions.json not found>")

# ---------- 6. GIT ----------
section("6. GIT STATUS")
print("  Branch + last 5 commits:")
print(run("git -C " + str(ROOT) + " log --oneline -5") or "  <no commits>")
print("\n  Uncommitted changes:")
out = run("git -C " + str(ROOT) + " status --short")
print("  " + (out.replace("\n", "\n  ") if out else "<clean>"))

# ---------- 7. OLLAMA ----------
section("7. OLLAMA")
print("  Running models:")
print("  " + run("ollama ps").replace("\n", "\n  "))
print("\n  Available models:")
print("  " + run("ollama list").replace("\n", "\n  "))

# ---------- 8. REQUIRED FILES ----------
section("8. PROJECT FILES")
required = [
    "config.py", "ask_cli.py", "ingest_cli.py", "requirements.txt",
    "src/rag.py", "src/ingest.py", "src/chunking.py", "src/store.py",
    "eval/run_eval.py", "eval/questions.json", "README.md", ".gitignore",
]
for rel in required:
    p = ROOT / rel
    status = "✅" if p.exists() else "❌ MISSING"
    size = f"{p.stat().st_size} bytes" if p.exists() else ""
    print(f"  {status:<12} {rel:<30} {size}")

# ---------- 9. STREAMLIT ----------
section("9. STREAMLIT UI (Day 4 — not built yet)")
streamlit_path = ROOT / "app.py"
if streamlit_path.exists():
    print(f"  ✅ app.py exists ({streamlit_path.stat().st_size} bytes)")
else:
    print("  ❌ app.py not built yet (Day 4 task)")

print("\n" + "=" * 70)
print("  END OF STATUS SNAPSHOT")
print("=" * 70 + "\n")