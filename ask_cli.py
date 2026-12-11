from src.rag import answer

if __name__ == "__main__":
    print("Local RAG chat. 'exit' quit · 'reset' clear memory · 'sources' toggle citations · 'timing' toggle timing")
    history = []
    show_sources = True
    show_timing = True

    while True:
        try:
            q = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if q.lower() in {"exit", "quit"}:
            break
        if q.lower() == "reset":
            history = []
            print("(memory cleared)")
            continue
        if q.lower() == "sources":
            show_sources = not show_sources
            print(f"(sources {'on' if show_sources else 'off'})")
            continue
        if q.lower() == "timing":
            show_timing = not show_timing
            print(f"(timing {'on' if show_timing else 'off'})")
            continue
        if not q:
            continue

        result = answer(q, history)
        tag = "  [no answer in docs]" if result.get("refused") else ""
        print(f"\nAssistant: {result['answer']}{tag}")
        if result["fake_citations"]:
            print(f"fake page citations: {result['fake_citations']}")
        if show_sources:
            for s in result["sources"]:
                print(f"    · {s['source']} p.{s['page']} (d={s['distance']:.3f})")
        if show_timing:
            t = result["timings"]
            print(
                f"  ⏱  total {t['total_ms']:.0f}ms "
                f"(retrieval {t['retrieval_ms']:.0f} · gen {t['generation_ms']:.0f}) "
                f"| in {t['prompt_tokens']} tok, out {t['gen_tokens']} tok @ {t['tokens_per_sec']:.1f} tok/s"
            )

        history.append({"role": "user", "content": q})
        history.append({"role": "assistant", "content": result["answer"]})