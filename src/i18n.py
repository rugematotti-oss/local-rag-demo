"""Language registry for the RAG demo.

To add a new language:
1. Copy the "fr" block below.
2. Change the key (e.g. "es"), the name, instruction, refusal, suggest_rephrase,
   and all ui strings.
3. Nothing else needs to change — the CLI, Streamlit apps, and answer() all
   look up strings by code.
"""

LANGUAGES = {
    "en": {
        "name": "English",
        "instruction": "Reply in English.",
        "refusal": "I could not find that in the documents.",
        "suggest_rephrase": "Try rephrasing your question or using different keywords.",
        "ui": {
            # header
            "app_title": "UBWIRU AI · Local Document Assistant",
            "tagline": "Unleashing Global Potential · Fully offline · Your documents never leave this machine.",
            # sidebar
            "settings_header": "⚙️  Settings",
            "theme_label": "Theme",
            "theme_dark": "dark",
            "theme_light": "light",
            "language_label": "Answer language",
            "model_label": "Model",
            "model_hint": "1b = faster, 3b = better answers",
            "no_models_installed": "No models installed.",
            "documents_header": "📄 Documents",
            "upload_label": "Upload documents",
            "saved_files": "Saved {n} file(s).",
            "files_on_disk": "Files on disk ({n})",
            "no_files_yet": "No files yet.",
            "ingest_button": "Ingest",
            "clear_button": "Clear",
            "clearing_spinner": "Clearing...",
            "indexing_spinner": "Reading and indexing...",
            "ready_chunks": "Ready — {n} chunks indexed.",
            "search_in_label": "Search in:",
            "all_documents": "All documents",
            "new_conversation": "New conversation",
            # main
            "upload_to_start": "👈 Upload documents and click **Ingest** to start.",
            "searching_in": "🔎 *Searching in: `{name}`*",
            "chat_placeholder": "Ask a question about your documents...",
            "thinking": "Thinking...",
            "refusal_caption": "_The answer wasn't found in your documents. Try rephrasing._",
            "ollama_down_error": "⚠️  Ollama is not running. Start it with `ollama serve` or the desktop app, then reload.",
            # CLI (kept for ask_cli.py)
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
            "fast_mode_label": "Fast mode (0.5B, ~5s)",
            "fast_mode_help": "Uses qwen2.5:0.5b, one chunk, no history — much faster, lower accuracy.",
            "fast_mode_note": "Fast mode: lower accuracy, no chat history.",
        
        },
    },
    "fr": {
        "name": "Français",
        "instruction": "Réponds en français.",
        "refusal": "Je n'ai pas trouvé cette information dans les documents.",
        "suggest_rephrase": "Essayez de reformuler votre question ou d'utiliser d'autres mots-clés.",
        "ui": {
            "app_title": "UBWIRU AI · Assistant documentaire local",
            "tagline": "Unleashing Global Potential · Entièrement hors ligne · Vos documents ne quittent jamais cette machine.",
            "settings_header": "⚙️  Paramètres",
            "theme_label": "Thème",
            "theme_dark": "sombre",
            "theme_light": "clair",
            "language_label": "Langue des réponses",
            "model_label": "Modèle",
            "model_hint": "1b = plus rapide, 3b = meilleures réponses",
            "no_models_installed": "Aucun modèle installé.",
            "documents_header": "📄 Documents",
            "upload_label": "Téléverser des documents",
            "saved_files": "{n} fichier(s) enregistré(s).",
            "files_on_disk": "Fichiers sur le disque ({n})",
            "no_files_yet": "Aucun fichier pour le moment.",
            "ingest_button": "Indexer",
            "clear_button": "Effacer",
            "clearing_spinner": "Effacement...",
            "indexing_spinner": "Lecture et indexation...",
            "ready_chunks": "Prêt — {n} segments indexés.",
            "search_in_label": "Rechercher dans :",
            "all_documents": "Tous les documents",
            "new_conversation": "Nouvelle conversation",
            "upload_to_start": "👈 Téléversez des documents et cliquez sur **Indexer** pour commencer.",
            "searching_in": "🔎 *Recherche dans : `{name}`*",
            "chat_placeholder": "Posez une question sur vos documents...",
            "thinking": "Réflexion...",
            "refusal_caption": "_La réponse n'a pas été trouvée dans vos documents. Essayez de reformuler._",
            "ollama_down_error": "⚠️  Ollama n'est pas en cours d'exécution. Lancez-le avec `ollama serve` ou l'application de bureau, puis rechargez.",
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
            "fast_mode_label": "Fast mode (0.5B, ~5s)",
            "fast_mode_help": "Uses qwen2.5:0.5b, one chunk, no history — much faster, lower accuracy.",
            "fast_mode_note": "Fast mode: lower accuracy, no chat history.",
        
        },
    },
}


def get_language(code: str) -> dict:
    return LANGUAGES.get(code, LANGUAGES["en"])


def list_languages() -> list[tuple[str, str]]:
    return [(code, lang["name"]) for code, lang in LANGUAGES.items()]


def all_refusals() -> list[str]:
    return [lang["refusal"] for lang in LANGUAGES.values()]
