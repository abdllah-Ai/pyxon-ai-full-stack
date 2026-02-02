from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import dataclass
from typing import Dict, Any, List, Tuple

import psutil

from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.db import models
from app.services.parser import parse_and_chunk
from app.services.vector_store import get_vector_store
from app.services.retrieval import search as retrieve_search
from app.utils.text import estimate_tokens


def _load_cases() -> Dict[str, Any]:
    root = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(root, "cases.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _ingest_for_benchmark(db: Session, doc_path: str, filetype: str) -> str:
    result = parse_and_chunk(doc_path, filetype)
    doc_id = f"bench_{uuid.uuid4().hex[:10]}"

    doc = models.Document(
        id=doc_id,
        filename=os.path.basename(doc_path),
        filetype=filetype,
        language_guess=result.get("language_guess", "unknown"),
        strategy=result.get("strategy", "fixed"),
        strategy_signals=result.get("strategy_signals", {}),
        topics=result.get("topics", []),
        stats={"pages": int(result.get("pages", 0)), "chunks": int(len(result.get("chunks", [])))}
    )
    db.add(doc)
    db.flush()

    chunk_ids = []
    texts_for_vector = []
    metadatas = []

    for ch in result.get("chunks", []):
        cid = f"ch_{uuid.uuid4().hex[:12]}"
        chunk_ids.append(cid)
        texts_for_vector.append(ch["text_normalized"] or ch["text_original"])
        metadatas.append({
            "chunk_id": cid,
            "chunk_index": ch["chunk_index"],
            "page_start": ch["page_start"],
            "page_end": ch["page_end"],
            "section_title": ch.get("section_title", ""),
            "strategy": ch.get("strategy", "fixed"),
        })

        db.add(models.Chunk(
            id=cid,
            document_id=doc_id,
            chunk_index=int(ch["chunk_index"]),
            section_title=ch.get("section_title", ""),
            page_start=int(ch.get("page_start", 1)),
            page_end=int(ch.get("page_end", 1)),
            token_count=int(ch.get("token_count", 0)),
            strategy=ch.get("strategy", "fixed"),
            text_original=ch.get("text_original", ""),
            text_normalized=ch.get("text_normalized", ""),
            keywords=ch.get("keywords", []),
            extra=ch.get("extra", {}),
        ))

    db.commit()

    vs = get_vector_store()
    vs.add_chunks(doc_id=doc_id, chunk_ids=chunk_ids, texts=texts_for_vector, metadatas=metadatas)
    return doc_id


def run_benchmark(top_k: int = 5) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    cases = _load_cases()["cases"]

    proc = psutil.Process(os.getpid())
    rss_before = proc.memory_info().rss
    t0 = time.perf_counter()

    db = SessionLocal()
    details: Dict[str, Any] = {"cases": []}

    total_queries = 0
    hits_at_k = 0
    rr_sum = 0.0

    chunk_stats = []

    try:
        for c in cases:
            doc_path = c["doc_path"]
            # make path relative to backend root
            backend_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            abs_path = os.path.join(backend_root, os.path.relpath(doc_path, start="app")) if doc_path.startswith("app/") else os.path.join(backend_root, doc_path)
            if not os.path.exists(abs_path):
                # fallback: relative to current file
                abs_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.path.basename(doc_path))

            ingest_start = time.perf_counter()
            doc_id = _ingest_for_benchmark(db, abs_path, c.get("filetype", "txt"))
            ingest_ms = int((time.perf_counter() - ingest_start) * 1000)

            # chunking quality (simple): average chunk token length and variance
            chunks = db.query(models.Chunk).filter(models.Chunk.document_id == doc_id).order_by(models.Chunk.chunk_index.asc()).all()
            tok = [ch.token_count for ch in chunks]
            avg_tok = sum(tok) / max(len(tok), 1)
            var_tok = sum((x - avg_tok) ** 2 for x in tok) / max(len(tok), 1)
            chunk_stats.append({"doc_id": doc_id, "avg_tokens": avg_tok, "var_tokens": var_tok, "ingest_ms": ingest_ms, "strategy": chunks[0].strategy if chunks else ""})

            case_out = {"id": c["id"], "doc_id": doc_id, "ingest_ms": ingest_ms, "queries": []}

            for q in c.get("queries", []):
                query = q["q"]
                expected = q.get("expected_spans", [])

                res = retrieve_search(db, doc_id=doc_id, query=query, top_k=top_k, mode="hybrid")
                total_queries += 1

                found_rank = None
                retrieved_texts = []
                for rank, item in enumerate(res, start=1):
                    ch = item["chunk"]
                    retrieved_texts.append(ch.text_original)
                    text_blob = (ch.text_original or "") + "\n" + (ch.text_normalized or "")
                    if any(span.lower() in text_blob.lower() for span in expected):
                        found_rank = rank
                        break

                hit = found_rank is not None
                if hit:
                    hits_at_k += 1
                    rr_sum += 1.0 / found_rank

                case_out["queries"].append({
                    "q": query,
                    "hit": hit,
                    "found_rank": found_rank,
                    "expected_spans": expected,
                    "top_chunks_preview": [t[:180] for t in retrieved_texts[: min(3, len(retrieved_texts))]],
                })

            details["cases"].append(case_out)

    finally:
        db.close()

    elapsed_ms = int((time.perf_counter() - t0) * 1000)
    rss_after = proc.memory_info().rss

    recall_at_k = hits_at_k / max(total_queries, 1)
    mrr = rr_sum / max(total_queries, 1)

    avg_chunk_tokens = sum(s["avg_tokens"] for s in chunk_stats) / max(len(chunk_stats), 1)

    metrics = {
        "retrieval": {
            "total_queries": total_queries,
            "recall_at_k": recall_at_k,
            "mrr": mrr,
            "top_k": top_k,
        },
        "chunking": {
            "avg_chunk_tokens": avg_chunk_tokens,
            "docs": chunk_stats,
        },
        "performance": {
            "elapsed_ms": elapsed_ms,
            "rss_before_mb": round(rss_before / (1024 * 1024), 2),
            "rss_after_mb": round(rss_after / (1024 * 1024), 2),
            "rss_delta_mb": round((rss_after - rss_before) / (1024 * 1024), 2),
        }
    }

    return metrics, details
