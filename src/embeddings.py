import ollama
import config

EMBED_MODEL = config.EMBED_MODEL
KEEP_ALIVE = getattr(config, "KEEP_ALIVE", "30m")
EMBED_BATCH = getattr(config, "EMBED_BATCH", 32)


def embed(texts: list[str]) -> list[list[float]]:
    """Embed in batches, keeping the model loaded between calls."""
    out = []
    for i in range(0, len(texts), EMBED_BATCH):
        response = ollama.embed(
            model=EMBED_MODEL,
            input=texts[i:i + EMBED_BATCH],
            keep_alive=KEEP_ALIVE,
        )
        out.extend(response["embeddings"])
    return out
