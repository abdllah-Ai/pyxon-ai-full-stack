from __future__ import annotations

import os
import json
from typing import List, Dict, Any, Optional

import numpy as np

from app.core.config import settings
from app.services.embeddings import get_embedder, BaseEmbedder


class BaseVectorStore:
    def add_chunks(self, doc_id: str, chunk_ids: List[str], texts: List[str], metadatas: List[Dict[str, Any]]) -> None:
        raise NotImplementedError

    def query(self, doc_id: str, query_text: str, top_k: int = 8) -> List[Dict[str, Any]]:
        raise NotImplementedError


class InMemoryVectorStore(BaseVectorStore):
    """A lightweight fallback store (used when Chroma isn't installed).

    This keeps the service importable in minimal environments. The docker setup
    installs Chroma, so production/demo still uses a real vector DB.
    """

    def __init__(self):
        self.embedder: BaseEmbedder = get_embedder()
        self._items: List[Dict[str, Any]] = []

    def add_chunks(self, doc_id: str, chunk_ids: List[str], texts: List[str], metadatas: List[Dict[str, Any]]) -> None:
        embeddings = np.array(self.embedder.embed_texts(texts), dtype=np.float32)
        for cid, text, md, emb in zip(chunk_ids, texts, metadatas, embeddings):
            md = dict(md or {})
            md["doc_id"] = doc_id
            self._items.append(
                {
                    "id": f"{doc_id}:{cid}",
                    "doc_id": doc_id,
                    "text": text,
                    "metadata": md,
                    "embedding": emb,
                }
            )

    def query(self, doc_id: str, query_text: str, top_k: int = 8) -> List[Dict[str, Any]]:
        q = self.embedder.embed_texts([query_text])
        if not q:
            return []
        qv = np.array(q[0], dtype=np.float32)
        # cosine similarity
        qn = np.linalg.norm(qv) + 1e-12
        candidates = [it for it in self._items if it["doc_id"] == doc_id]
        scored = []
        for it in candidates:
            v = it["embedding"]
            vn = np.linalg.norm(v) + 1e-12
            score = float(np.dot(qv, v) / (qn * vn))
            scored.append((score, it))
        scored.sort(key=lambda x: x[0], reverse=True)
        out = []
        for score, it in scored[:top_k]:
            out.append(
                {
                    "id": it["id"],
                    "document": it["text"],
                    "metadata": it["metadata"],
                    "score": score,
                }
            )
        return out


class ChromaVectorStore(BaseVectorStore):
    def __init__(self):
        try:
            import chromadb  # type: ignore
            from chromadb.config import Settings as ChromaSettings  # type: ignore
        except Exception as e:
            raise RuntimeError(f"Chroma not available: {e}")

        os.makedirs(settings.chroma_dir, exist_ok=True)
        self._chromadb = chromadb
        self.client = chromadb.PersistentClient(
            path=settings.chroma_dir,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_or_create_collection(name="chunks")
        self.embedder: BaseEmbedder = get_embedder()

    def add_chunks(self, doc_id: str, chunk_ids: List[str], texts: List[str], metadatas: List[Dict[str, Any]]) -> None:
        embeddings = self.embedder.embed_texts(texts)
        ids = [f"{doc_id}:{cid}" for cid in chunk_ids]
        for md in metadatas:
            md["doc_id"] = doc_id
        self.collection.add(ids=ids, embeddings=embeddings, documents=texts, metadatas=metadatas)

    def query(self, doc_id: str, query_text: str, top_k: int = 8) -> List[Dict[str, Any]]:
        q_emb = self.embedder.embed_texts([query_text])
        if not q_emb:
            return []
        out = self.collection.query(
            query_embeddings=q_emb,
            n_results=top_k,
            where={"doc_id": doc_id},
            # Chroma's query `include` does NOT accept "ids" (ids are returned by default).
            include=["documents", "metadatas", "distances"],
        )
        results: List[Dict[str, Any]] = []
        ids = out.get("ids", [[]])[0]
        docs = out.get("documents", [[]])[0]
        mds = out.get("metadatas", [[]])[0]
        distances = out.get("distances", [[]])[0]
        for i in range(len(ids)):
            dist = float(distances[i]) if distances else 0.0
            score = 1.0 / (1.0 + dist)
            results.append(
                {
                    "id": ids[i],
                    "document": docs[i],
                    "metadata": mds[i] or {},
                    "score": score,
                }
            )
        return results


_vector_store: Optional[BaseVectorStore] = None


def get_vector_store() -> BaseVectorStore:
    global _vector_store
    if _vector_store is None:
        # Prefer Chroma if installed; fallback to in-memory store.
        try:
            _vector_store = ChromaVectorStore()
        except Exception:
            _vector_store = InMemoryVectorStore()
    return _vector_store
