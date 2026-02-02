from __future__ import annotations

import os
import uuid
from datetime import datetime
from typing import List

from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import SessionLocal
from app.db import models
from app.api.schemas import IngestJob, DocumentMetadata, Chunk, SearchRequest, SearchResult, BenchmarkConfig, BenchmarkResponse, StrategySignals, DocumentStats, RagRequest, RagResponse
from app.services.ingest_manager import create_job, get_job, job_to_dict
from app.services.retrieval import search as retrieval_search
from app.benchmarks.suite import run_benchmark

router = APIRouter()


def _public_benchmark_metrics(metrics: dict, details: dict) -> dict:
    """Flatten benchmark metrics to match the demo UI expectations."""
    retrieval = (metrics or {}).get("retrieval", {}) if isinstance(metrics, dict) else {}
    perf = (metrics or {}).get("performance", {}) if isinstance(metrics, dict) else {}
    total = int(retrieval.get("total_queries") or 0)
    recall = float(retrieval.get("recall_at_k") or 0.0)
    mrr = float(retrieval.get("mrr") or 0.0)
    top_k = int(retrieval.get("top_k") or 0)
    passing = int(round(recall * total)) if total else 0

    ingest_ms = []
    for c in (details or {}).get("cases", []) if isinstance(details, dict) else []:
        ms = c.get("ingest_ms")
        if isinstance(ms, (int, float)):
            ingest_ms.append(float(ms))
    avg_ingest_seconds = (sum(ingest_ms) / len(ingest_ms) / 1000.0) if ingest_ms else None

    rss_mb = perf.get("rss_after_mb") if isinstance(perf, dict) else None

    out = {
        "recall_at_k": recall,
        "mrr": mrr,
        "total_queries": total,
        "passing_queries": passing,
        "avg_ingest_seconds": avg_ingest_seconds if avg_ingest_seconds is not None else None,
        "rss_mb": rss_mb,
        "top_k": top_k,
        "raw": metrics,
    }
    return out



def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/health")
def health():
    return {"status": "ok", "name": settings.app_name}


@router.post("/ingest")
async def ingest(file: UploadFile = File(...)):
    # Validate size as best-effort (UploadFile does not expose size reliably; we enforce by reading into disk while counting)
    filename = file.filename or "upload"
    ext = os.path.splitext(filename)[1].lower().lstrip(".")
    if ext not in {"pdf", "docx", "doc", "txt"}:
        raise HTTPException(status_code=400, detail=f"Unsupported filetype: {ext}")

    os.makedirs(settings.uploads_dir, exist_ok=True)
    tmp_name = f"upload_{uuid.uuid4().hex}.{ext}"
    tmp_path = os.path.join(settings.uploads_dir, tmp_name)

    max_bytes = settings.max_upload_mb * 1024 * 1024
    total = 0
    try:
        with open(tmp_path, "wb") as f:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_bytes:
                    raise HTTPException(status_code=413, detail=f"File too large (max {settings.max_upload_mb}MB)")
                f.write(chunk)
    finally:
        await file.close()

    job = create_job(file_path=tmp_path, filename=filename, filetype=ext)
    return {"job_id": job.job_id}


@router.get("/jobs/{job_id}", response_model=IngestJob)
def get_job_status(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job_to_dict(job)


@router.get("/documents", response_model=List[DocumentMetadata])
def list_documents(db: Session = Depends(get_db)):
    docs = db.query(models.Document).order_by(models.Document.created_at.desc()).limit(50).all()
    out = []
    for d in docs:
        out.append(DocumentMetadata(
            doc_id=d.id,
            filename=d.filename,
            filetype=d.filetype,
            language_guess=d.language_guess,
            created_at=d.created_at,
            stats=DocumentStats(pages=int((d.stats or {}).get("pages", 0)), chunks=int((d.stats or {}).get("chunks", 0))),
            strategy=d.strategy,
            strategy_signals=StrategySignals(**(d.strategy_signals or {})),
            topics=list(d.topics or []),
        ))
    return out


@router.get("/documents/{doc_id}", response_model=DocumentMetadata)
def get_document(doc_id: str, db: Session = Depends(get_db)):
    d = db.query(models.Document).filter(models.Document.id == doc_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Document not found")
    return DocumentMetadata(
        doc_id=d.id,
        filename=d.filename,
        filetype=d.filetype,
        language_guess=d.language_guess,
        created_at=d.created_at,
        stats=DocumentStats(pages=int((d.stats or {}).get("pages", 0)), chunks=int((d.stats or {}).get("chunks", 0))),
        strategy=d.strategy,
        strategy_signals=StrategySignals(**(d.strategy_signals or {})),
        topics=list(d.topics or []),
    )


@router.get("/documents/{doc_id}/chunks", response_model=List[Chunk])
def list_chunks(doc_id: str, db: Session = Depends(get_db)):
    chunks = db.query(models.Chunk).filter(models.Chunk.document_id == doc_id).order_by(models.Chunk.chunk_index.asc()).all()
    return [
        Chunk(
            chunk_id=c.id,
            chunk_index=c.chunk_index,
            text_original=c.text_original,
            text_normalized=c.text_normalized,
            page_start=c.page_start,
            page_end=c.page_end,
            section_title=c.section_title or "",
            token_count=c.token_count,
            strategy=c.strategy,
            keywords=list(c.keywords or []),
            extra=dict(c.extra or {}),
        )
        for c in chunks
    ]


@router.post("/search", response_model=List[SearchResult])
def search(req: SearchRequest, db: Session = Depends(get_db)):
    # validate doc
    exists = db.query(models.Document).filter(models.Document.id == req.doc_id).first()
    if not exists:
        raise HTTPException(status_code=404, detail="Document not found")

    pairs = retrieval_search(db, doc_id=req.doc_id, query=req.query, top_k=req.top_k, mode=req.mode)
    out = []
    for p in pairs:
        ch = p["chunk"]
        out.append(SearchResult(
            chunk_id=ch.id,
            score=float(p["score"]),
            text_original=ch.text_original,
            page_start=ch.page_start,
            section_title=ch.section_title or "",
            strategy=ch.strategy,
        ))
    return out


@router.post("/benchmarks/run", response_model=BenchmarkResponse)
def run_bench(cfg: BenchmarkConfig = BenchmarkConfig(), db: Session = Depends(get_db)):
    metrics, details = run_benchmark(top_k=cfg.top_k)
    run_id = f"run_{uuid.uuid4().hex[:10]}"
    br = models.BenchmarkRun(id=run_id, metrics=metrics, details=details)
    db.add(br)
    db.commit()

    return BenchmarkResponse(run_id=run_id, created_at=br.created_at, metrics=_public_benchmark_metrics(metrics, details), details=details)


@router.get("/benchmarks/latest", response_model=BenchmarkResponse)
def latest_bench(db: Session = Depends(get_db)):
    br = db.query(models.BenchmarkRun).order_by(models.BenchmarkRun.created_at.desc()).first()
    if not br:
        raise HTTPException(status_code=404, detail="No benchmark runs yet")
    return BenchmarkResponse(run_id=br.id, created_at=br.created_at, metrics=_public_benchmark_metrics(br.metrics or {}, br.details or {}), details=br.details or {})


@router.post("/rag/query", response_model=RagResponse)
def rag_query(req: RagRequest, db: Session = Depends(get_db)):
    exists = db.query(models.Document).filter(models.Document.id == req.doc_id).first()
    if not exists:
        raise HTTPException(status_code=404, detail="Document not found")

    pairs = retrieval_search(db, doc_id=req.doc_id, query=req.query, top_k=req.top_k, mode=req.mode)
    context = []
    ctx_results = []
    for p in pairs:
        ch = p["chunk"]
        context.append(ch.text_original)
        ctx_results.append(
            SearchResult(
                chunk_id=ch.id,
                score=float(p["score"]),
                text_original=ch.text_original,
                page_start=ch.page_start,
                section_title=ch.section_title or "",
                strategy=ch.strategy,
            )
        )

    # Placeholder answer: return context only; in production connect an LLM provider here.
    answer = "\n\n".join(["[Context-only demo: connect an LLM provider to generate answers.]", "---", *context[: min(3, len(context))]])

    return RagResponse(doc_id=req.doc_id, query=req.query, answer=answer, context_chunks=ctx_results)
