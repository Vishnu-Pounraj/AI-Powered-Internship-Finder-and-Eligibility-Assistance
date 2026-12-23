import logging
from threading import Lock
from typing import Sequence

from fastapi.concurrency import run_in_threadpool

from app.core.config import settings

logger = logging.getLogger(__name__)

_model = None
_model_lock = Lock()


def get_embedding_model_name() -> str:
    return settings.EMBEDDING_MODEL


def _load_model():
    global _model
    if _model is None:
        with _model_lock:
            if _model is None:
                from sentence_transformers import SentenceTransformer

                logger.info("Loading embedding model: %s", settings.EMBEDDING_MODEL)
                _model = SentenceTransformer(settings.EMBEDDING_MODEL)
    return _model


def embed_texts(texts: Sequence[str]) -> list[list[float]]:
    """Synchronously encode a batch of texts into L2-normalized float vectors."""
    if not texts:
        return []
    model = _load_model()
    vectors = model.encode(
        list(texts),
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    return [[float(x) for x in vec] for vec in vectors]


def embed_text(text: str) -> list[float]:
    """Synchronously encode a single text into an L2-normalized float vector."""
    return embed_texts([text])[0]


async def aembed_texts(texts: Sequence[str]) -> list[list[float]]:
    """Run batch embedding in a worker thread so FastAPI's event loop stays responsive."""
    if not texts:
        return []
    return await run_in_threadpool(embed_texts, list(texts))


async def aembed_text(text: str) -> list[float]:
    """Run single-text embedding in a worker thread."""
    return await run_in_threadpool(embed_text, text)
