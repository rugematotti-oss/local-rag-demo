import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.rag import answer

questions = json.loads((Path(__file__).parent / "questions.json").read_text())
passed = 0
for item in questions:
    reply = answer(item["question"])["answer"].lower()
    ok = all(k.lower() in reply for k in item["must_contain"])
    passed += ok
    print(f"[{'PASS' if ok else 'FAIL'}] {item['question']}")
    if not ok:
        print(f"        got: {reply[:200]}")
print(f"\n{passed}/{len(questions)} passed")
