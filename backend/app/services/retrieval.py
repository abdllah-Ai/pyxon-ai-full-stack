from __future__ import annotations

from typing import List, Dict, Any

from sqlalchemy.orm import Session

from app.db import models
from app.services.vector_store import get_vector_store
from app.utils.text import remove_diacritics, normalize_text
from app.core.config import settings


def _tokenize(text: str) -> List[str]:
    return [t for t in normalize_text(text).lower().split() if t]


def keyword_search(db: Session, doc_id: str, query: str, top_k: int) -> List[Dict[str, Any]]:
    """Keyword retrieval using BM25 when available; otherwise a simple overlap scorer."""
    q = remove_diacritics(query)
    chunks = (
        db.query(models.Chunk)
        .filter(models.Chunk.document_id == doc_id)
        .order_by(models.Chunk.chunk_index.asc())
        .all()
    )

    q_tokens = _tokenize(remove_diacritics(q))
    if not chunks or not q_tokens:
        return []

    corpus_tokens = [_tokenize(c.text_normalized) for c in chunks]

    # Try BM25
    scores = None
    try:
        from rank_bm25 import BM25Okapi  # type: ignore

        bm25 = BM25Okapi(corpus_tokens) if corpus_tokens else None
        if bm25:
            scores = bm25.get_scores(q_tokens)
    except Exception:
        scores = None

    # Fallback: token overlap ratio
    if scores is None:
        qset = set(q_tokens)
        scores = []
        for toks in corpus_tokens:
            tset = set(toks)
            inter = len(qset & tset)
            denom = (len(qset) + 1e-9)
            scores.append(inter / denom)

    # normalize to [0,1]
    max_s = float(max(scores)) if len(scores) else 1.0
    min_s = float(min(scores)) if len(scores) else 0.0
    denom = (max_s - min_s) or 1.0

    pairs = []
    for ch, s in zip(chunks, scores):
        s_norm = (float(s) - min_s) / denom
        pairs.append({"chunk": ch, "score": s_norm})

    pairs.sort(key=lambda x: x["score"], reverse=True)
    return pairs[:top_k]


def vector_search(doc_id: str, query: str, top_k: int) -> List[Dict[str, Any]]:
    vs = get_vector_store()
    return vs.query(doc_id=doc_id, query_text=query, top_k=top_k)


def hybrid_search(db: Session, doc_id: str, query: str, top_k: int) -> List[Dict[str, Any]]:
    vec = vector_search(doc_id, query, top_k=top_k * 2)
    kw = keyword_search(db, doc_id, query, top_k=top_k * 2)

    # Map keyword scores by chunk_id
    kw_scores: Dict[str, float] = {p["chunk"].id: float(p["score"]) for p in kw}

    # Map vector scores by chunk_id (metadata contains chunk_id)
    vec_scores: Dict[str, float] = {}
    for r in vec:
        md = r.get("metadata", {})
        cid = md.get("chunk_id")
        if cid:
            vec_scores[str(cid)] = float(r.get("score", 0.0))

    # union of candidates
    cand_ids = set(kw_scores.keys()) | set(vec_scores.keys())
    if not cand_ids:
        return []

    alpha = settings.hybrid_alpha
    scored = []
    for cid in cand_ids:
        s_vec = vec_scores.get(cid, 0.0)
        s_kw = kw_scores.get(cid, 0.0)
        score = alpha * s_vec + (1 - alpha) * s_kw
        scored.append((cid, score, s_vec, s_kw))

    scored.sort(key=lambda x: x[1], reverse=True)

    # Fetch chunks for top candidates preserving order
    top = scored[:top_k]
    id_order = [t[0] for t in top]
    chunks = db.query(models.Chunk).filter(models.Chunk.document_id == doc_id, models.Chunk.id.in_(id_order)).all()
    by_id = {c.id: c for c in chunks}

    out = []
    for cid, score, s_vec, s_kw in top:
        ch = by_id.get(cid)
        if not ch:
            continue
        out.append({"chunk": ch, "score": float(score), "score_vector": float(s_vec), "score_keyword": float(s_kw)})
    return out


def search(db: Session, doc_id: str, query: str, top_k: int, mode: str) -> List[Dict[str, Any]]:
    mode = mode.lower()
    if mode == "keyword":
        pairs = keyword_search(db, doc_id, query, top_k)
        return [{"chunk": p["chunk"], "score": float(p["score"])} for p in pairs]
    if mode == "vector":
        vec = vector_search(doc_id, query, top_k)
        # Need to pull chunk text from SQL (vector store contains documents but we want original)
        ids = []
        scores = {}
        for r in vec:
            md = r.get("metadata", {})
            cid = md.get("chunk_id")
            if cid:
                ids.append(str(cid))
                scores[str(cid)] = float(r.get("score", 0.0))
        if not ids:
            return []
        chunks = db.query(models.Chunk).filter(models.Chunk.document_id == doc_id, models.Chunk.id.in_(ids)).all()
        by_id = {c.id: c for c in chunks}
        ordered = [by_id[cid] for cid in ids if cid in by_id]
        return [{"chunk": ch, "score": scores.get(ch.id, 0.0)} for ch in ordered][:top_k]

    # hybrid default
    return [{"chunk": p["chunk"], "score": float(p["score"])} for p in hybrid_search(db, doc_id, query, top_k)]
