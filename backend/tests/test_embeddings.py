from __future__ import annotations

import numpy as np
from PIL import Image

from app.embeddings import FallbackEmbeddingProvider, cosine_similarity


def test_fallback_embedding_is_deterministic() -> None:
    provider = FallbackEmbeddingProvider()
    image = Image.new("RGB", (24, 24), (210, 30, 60))

    first = provider.embed_image(image)
    second = provider.embed_image(image)

    assert first.shape == second.shape
    assert np.allclose(first, second)
    assert np.isclose(np.linalg.norm(first), 1.0)


def test_cosine_similarity_prefers_same_vector() -> None:
    provider = FallbackEmbeddingProvider()
    red = provider.embed_image(Image.new("RGB", (32, 32), (220, 20, 20)))
    blue = provider.embed_image(Image.new("RGB", (32, 32), (20, 20, 220)))

    assert cosine_similarity(red, red) > cosine_similarity(red, blue)

