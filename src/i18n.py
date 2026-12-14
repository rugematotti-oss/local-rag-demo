"""Language registry for the RAG demo.

To add a new language:
1. Copy the "fr" block below.
2. Change the key (e.g. "es"), the name, instruction, refusal, suggest_rephrase, and UI strings.
3. Nothing else needs to change — the rest of the code looks up strings by code.
"""

LANGUAGES = {
    "en": {
        "name": "English",
        "instruction": "Reply in English.",
        "refusal": "I could not find that in the documents.",
        "suggest_rephrase": "Try rephrasing your question or using different keywords.",
        "ui": {
            "greeting": "Local RAG chat. 'exit' quit · 'reset' clear memory · 'sources' toggle citations · 'timing' toggle timing · 'lang' change language",
            "ask_prompt": "You: ",
            "assistant": "Assistant: ",
            "memory_cleared": "(memory cleared)",
            "sources_on": "(sources on)",
            "sources_off": "(sources off)",
            "timing_on": "(timing on)",
            "timing_off": "(timing off)",
            "language_pick": "Choose language code ({codes}): ",
            "language_unknown": "Unknown language: {code}",
            "language_changed": "Language set to {name}.",
            "fake_citation": "⚠️  fake page citations: {pages}",
            "no_answer_tag": "  [no answer in docs]",
        },
    },
    "fr": {
        "name": "Français",
        "instruction": "Réponds en français.",
        "refusal": "Je n'ai pas trouvé cette information dans les documents.",
        "suggest_rephrase": "Essayez de reformuler votre question ou d'utiliser d'autres mots-clés.",
        "ui": {
            "greeting": "Chat RAG local. 'exit' quitter · 'reset' effacer mémoire · 'sources' citations · 'timing' temps · 'lang' langue",
            "ask_prompt": "Vous: ",
            "assistant": "Assistant: ",
            "memory_cleared": "(mémoire effacée)",
            "sources_on": "(sources activées)",
            "sources_off": "(sources désactivées)",
            "timing_on": "(timing activé)",
            "timing_off": "(timing désactivé)",
            "language_pick": "Code langue ({codes}): ",
            "language_unknown": "Langue inconnue : {code}",
            "language_changed": "Langue définie sur {name}.",
            "fake_citation": "⚠️  citations de page fausses : {pages}",
            "no_answer_tag": "  [pas de réponse dans les docs]",
        },
    },
}


def get_language(code: str) -> dict:
    return LANGUAGES.get(code, LANGUAGES["en"])


def list_languages() -> list[tuple[str, str]]:
    return [(code, lang["name"]) for code, lang in LANGUAGES.items()]


def all_refusals() -> list[str]:
    return [lang["refusal"] for lang in LANGUAGES.values()]
