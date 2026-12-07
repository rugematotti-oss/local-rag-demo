from src.rag import answer

if __name__ == "__main__":
    print("Local RAG. Type 'exit' to quit.")
    while True:
        q = input("\nQuestion: ").strip()
        if q.lower() in {"exit", "quit"}:
            break
        if not q:
            continue
        result = answer(q)
        print(f"\nAnswer: {result['answer']}\n")
        for s in result["sources"]:
            print(f"  - {s['source']} p.{s['page']} (distance {s['distance']:.3f})")
