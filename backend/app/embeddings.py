from __future__ import annotations

import math
from abc import ABC, abstractmethod

import numpy as np
from PIL import Image, ImageFilter


class EmbeddingProvider(ABC):
    name: str

    @abstractmethod
    def embed_image(self, image: Image.Image) -> np.ndarray:
        """Return an L2-normalized image vector."""


def normalize(vector: np.ndarray) -> np.ndarray:
    vector = vector.astype(np.float32)
    norm = float(np.linalg.norm(vector))
    if norm == 0 or math.isnan(norm):
        return vector
    return vector / norm


class FallbackEmbeddingProvider(EmbeddingProvider):
    """Small deterministic visual descriptor for local demos and tests."""

    name = "fallback-color-texture"

    def embed_image(self, image: Image.Image) -> np.ndarray:
        rgb = image.convert("RGB").resize((64, 64))
        arr = np.asarray(rgb).astype(np.float32) / 255.0

        color_hist = []
        for channel in range(3):
            hist, _ = np.histogram(arr[:, :, channel], bins=16, range=(0.0, 1.0), density=False)
            color_hist.append(hist.astype(np.float32) / arr[:, :, channel].size)

        low_res = np.asarray(rgb.resize((8, 8))).astype(np.float32).reshape(-1) / 255.0

        gray = rgb.convert("L")
        edges = np.asarray(gray.filter(ImageFilter.FIND_EDGES)).astype(np.float32) / 255.0
        edge_hist, _ = np.histogram(edges, bins=16, range=(0.0, 1.0), density=False)
        edge_hist = edge_hist.astype(np.float32) / edges.size

        hash_source = np.asarray(gray.resize((16, 16))).astype(np.float32)
        ahash = (hash_source > hash_source.mean()).astype(np.float32)

        vector = np.concatenate([*color_hist, low_res, edge_hist, ahash.reshape(-1)])
        return normalize(vector)


class OpenClipEmbeddingProvider(EmbeddingProvider):
    name = "openclip"

    def __init__(self) -> None:
        import open_clip  # type: ignore
        import torch  # type: ignore

        self._torch = torch
        self._model, _, self._preprocess = open_clip.create_model_and_transforms(
            "ViT-B-32",
            pretrained="laion2b_s34b_b79k",
        )
        self._model.eval()

    def embed_image(self, image: Image.Image) -> np.ndarray:
        torch = self._torch
        with torch.no_grad():
            tensor = self._preprocess(image.convert("RGB")).unsqueeze(0)
            features = self._model.encode_image(tensor)
            features = features / features.norm(dim=-1, keepdim=True)
        return features.cpu().numpy()[0].astype(np.float32)


def get_embedding_provider(provider_name: str = "fallback") -> EmbeddingProvider:
    if provider_name == "openclip":
        return OpenClipEmbeddingProvider()

    if provider_name == "auto":
        try:
            return OpenClipEmbeddingProvider()
        except Exception:
            return FallbackEmbeddingProvider()

    return FallbackEmbeddingProvider()


def cosine_similarity(left: np.ndarray, right: np.ndarray) -> float:
    if left.size == 0 or right.size == 0 or left.shape != right.shape:
        return 0.0
    denom = float(np.linalg.norm(left) * np.linalg.norm(right))
    if denom == 0:
        return 0.0
    return float(np.dot(left, right) / denom)

