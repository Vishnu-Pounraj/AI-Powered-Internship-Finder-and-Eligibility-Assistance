from typing import Sequence

import numpy as np


def cosine_similarity_batch(
    query_vec: Sequence[float],
    doc_vecs: Sequence[Sequence[float]],
) -> np.ndarray:
    """
    Compute exact cosine similarity between a query vector and a matrix of document vectors.

    Safe against empty inputs and zero-norm vectors. Designed as the single module
    you would swap out if migrating later from local NumPy search to Chroma or Atlas.
    """
    if not doc_vecs:
        return np.array([], dtype=np.float32)

    q = np.asarray(query_vec, dtype=np.float32)
    q_norm = float(np.linalg.norm(q))
    if q_norm == 0.0:
        return np.zeros(len(doc_vecs), dtype=np.float32)

    matrix = np.asarray(doc_vecs, dtype=np.float32)
    if matrix.ndim != 2 or matrix.shape[1] != q.shape[0]:
        raise ValueError(
            f"Vector dimension mismatch: query has {q.shape[0]} dims, "
            f"documents have shape {matrix.shape}"
        )

    doc_norms = np.linalg.norm(matrix, axis=1)
    safe_norms = np.where(doc_norms == 0.0, 1.0, doc_norms)
    scores = (matrix @ q) / (safe_norms * q_norm)
    scores = np.where(doc_norms == 0.0, 0.0, scores)
    return np.clip(scores, -1.0, 1.0)


def rank_documents(
    query_vec: Sequence[float],
    documents: list[dict],
    *,
    embedding_key: str = "embedding",
    top_k: int | None = None,
) -> list[tuple[dict, float]]:
    """
    Rank MongoDB documents containing embeddings by cosine similarity descending.

    Returns a list of (document, cosine_similarity) tuples. Documents without a
    matching embedding dimension are skipped cleanly.
    """
    q_len = len(query_vec)
    valid_docs: list[dict] = []
    valid_vecs: list[Sequence[float]] = []

    for doc in documents:
        vec = doc.get(embedding_key)
        if isinstance(vec, list) and len(vec) == q_len:
            valid_docs.append(doc)
            valid_vecs.append(vec)

    if not valid_docs:
        return []

    scores = cosine_similarity_batch(query_vec, valid_vecs)
    order = np.argsort(scores)[::-1]
    if top_k is not None:
        order = order[:top_k]

    return [(valid_docs[int(i)], float(scores[int(i)])) for i in order]
