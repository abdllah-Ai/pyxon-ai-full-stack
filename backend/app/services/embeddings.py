from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List
import numpy as np

from sklearn.feature_extraction.text import HashingVectorizer

from app.core.config import settings


class BaseEmbedder(ABC):
    dim: int

    @abstractmethod
    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        raise NotImplementedError


class HashingEmbedder(BaseEmbedder):
    def __init__(self, dim: int = 768):
        self.dim = dim
        self.v = HashingVectorizer(n_features=dim, alternate_sign=False, norm="l2")

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        X = self.v.transform(texts)
        arr = X.toarray().astype("float32")
        return arr.tolist()


class SentenceTransformersEmbedder(BaseEmbedder):
    def __init__(self, model_name: str):
        self.dim = 384
        try:
            from sentence_transformers import SentenceTransformer
        except Exception as e:
            raise RuntimeError(f"sentence-transformers not available: {e}")
        self.model = SentenceTransformer(model_name)
        # set dim
        try:
            self.dim = int(self.model.get_sentence_embedding_dimension())
        except Exception:
            pass

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        emb = self.model.encode(texts, normalize_embeddings=True)
        if isinstance(emb, list):
            return emb
        return emb.astype("float32").tolist()


def get_embedder() -> BaseEmbedder:
    if settings.embedder == "sentence_transformers":
        try:
            return SentenceTransformersEmbedder(settings.st_model_name)
        except Exception:
            # graceful fallback
            return HashingEmbedder()
    return HashingEmbedder()
