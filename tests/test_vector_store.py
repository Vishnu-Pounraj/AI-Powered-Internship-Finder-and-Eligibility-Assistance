import numpy as np
import pytest

from app.services.vector_store import cosine_similarity_batch, rank_documents


def test_cosine_similarity_basic_and_orthogonal():
    scores = cosine_similarity_batch([1.0, 0.0], [[1.0, 0.0], [0.0, 1.0], [-1.0, 0.0]])
    assert np.allclose(scores, [1.0, 0.0, -1.0], atol=1e-6)


def test_cosine_similarity_zero_vector_safe():
    scores = cosine_similarity_batch([0.0, 0.0], [[1.0, 2.0]])
    assert scores.tolist() == [0.0]

    scores_doc_zero = cosine_similarity_batch([1.0, 2.0], [[0.0, 0.0], [1.0, 2.0]])
    assert np.allclose(scores_doc_zero, [0.0, 1.0], atol=1e-6)


def test_cosine_similarity_empty_and_mismatch():
    assert cosine_similarity_batch([1.0, 0.0], []).size == 0
    with pytest.raises(ValueError, match="dimension mismatch"):
        cosine_similarity_batch([1.0, 0.0], [[1.0, 0.0, 0.0]])


def test_rank_documents_skips_missing_and_sorts_desc():
    docs = [
        {"_id": "low", "embedding": [0.0, 1.0]},
        {"_id": "missing"},
        {"_id": "wrong_dim", "embedding": [1.0, 0.0, 0.0]},
        {"_id": "best", "embedding": [1.0, 0.0]},
        {"_id": "mid", "embedding": [0.7, 0.7]},
    ]
    ranked = rank_documents([1.0, 0.0], docs, top_k=2)
    assert [d["_id"] for d, _ in ranked] == ["best", "mid"]
    assert ranked[0][1] > ranked[1][1]
