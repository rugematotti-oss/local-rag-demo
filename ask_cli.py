from src.i18 import get_language, list_languages
from src.rag import answer

if __name__ == "__main__":
    current_lang = "en"
    lang = get_language(current_lang)
    print(lang["ui"]["greeting"])
    history = []
    show_sources = True
    show_timing = True

    while True:
        try:
            q = input("\n" + lang["ui"]["ask_prompt"]).strip()
        except (EOFError, KeyboardInterrupt):
            break

        if q.lower() in {"exit", "quit"}:
            break

        if q.lower() == "reset":
            history = []
            print(lang["ui"]["memory_cleared"])
            continue

        if q.lower() == "sources":
            show_sources = not show_sources
            print(lang["ui"]["sources_on" if show_sources else "sources_off"])
            continue

        if q.lower() == "timing":
            show_timing = not show_timing
            print(lang["ui"]["timing_on" if show_timing else "timing_off"])
            continue

        if q.lower() == "lang":
            codes = ", ".join(code for code, _ in list_languages())
            pick = input(lang["ui"]["language_pick"].format(codes=codes)).strip().lower()
            available = dict(list_languages())
            if pick in available:
                if pick != current_lang:
                    history = []
                    print("(history cleared — language changed)")
                current_lang = pick
                lang = get_language(current_lang)
                print(lang["ui"]["language_changed"].format(name=lang["name"]))
            else:
                print(lang["ui"]["language_unknown"].format(code=pick))
            continue

        result = answer(q, history, language=current_lang)
        tag = lang["ui"]["no_answer_tag"] if result.get("refused") else ""
        print(f"\n{lang['ui']['assistant']}{result['answer']}{tag}")
        if result["fake_citations"]:
            pages = ", ".join(str(p) for p in result["fake_citations"])
            print("  " + lang["ui"]["fake_citation"].format(pages=pages))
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