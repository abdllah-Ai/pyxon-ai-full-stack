from __future__ import annotations

import asyncio
import os
import time
import uuid
from dataclasses import dataclass, asdict
from typing import Dict, Optional, Callable

from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import SessionLocal
from app.db import models
from app.services.parser import parse_and_chunk
from app.services.vector_store import get_vector_store


@dataclass
class JobState:
    job_id: str
    status: str = "processing"
    doc_id: Optional[str] = None
    progress: float = 0.0
    stage: str = "uploading"
    strategy: Optional[str] = None
    strategy_signals: Optional[dict] = None
    stats: Optional[dict] = None
    error: Optional[str] = None


_jobs: Dict[str, JobState] = {}


def get_job(job_id: str) -> Optional[JobState]:
    return _jobs.get(job_id)


def create_job(file_path: str, filename: str, filetype: str) -> JobState:
    job_id = f"job_{uuid.uuid4().hex[:10]}"
    job = JobState(job_id=job_id)
    _jobs[job_id] = job
    asyncio.create_task(_run_job(job_id, file_path, filename, filetype))
    return job


async def _run_job(job_id: str, file_path: str, filename: str, filetype: str) -> None:
    job = _jobs[job_id]
    t0 = time.perf_counter()

    def update(stage: str, progress: float):
        job.stage = stage
        job.progress = max(0.0, min(progress, 1.0))

    try:
        update("extracting", 0.15)
        # run CPU-bound parsing in executor
        loop = asyncio.get_running_loop()
        result = await loop.run_in_executor(None, lambda: parse_and_chunk(file_path, filetype))

        update("analyzing", 0.35)
        await asyncio.sleep(0)  # yield

        update("chunking", 0.55)
        chunks = result["chunks"]

        update("embedding", 0.75)

        # persist to SQL
        doc_id = f"doc_{uuid.uuid4().hex[:10]}"
        job.doc_id = doc_id
        job.strategy = result["strategy"]
        job.strategy_signals = result["strategy_signals"]

        db: Session = SessionLocal()
        try:
            doc = models.Document(
                id=doc_id,
                filename=filename,
                filetype=filetype,
                language_guess=result.get("language_guess", "unknown"),
                strategy=result.get("strategy", "fixed"),
                strategy_signals=result.get("strategy_signals", {}),
                topics=result.get("topics", []),
                stats={"pages": int(result.get("pages", 0)), "chunks": int(len(chunks))},
            )
            db.add(doc)
            db.flush()

            # create chunks
            chunk_ids = []
            texts_for_vector = []
            metadatas = []
            for ch in chunks:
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

        finally:
            db.close()

        update("storing", 0.9)

        # store in vector db
        vs = get_vector_store()
        vs.add_chunks(doc_id=doc_id, chunk_ids=chunk_ids, texts=texts_for_vector, metadatas=metadatas)

        elapsed_ms = int((time.perf_counter() - t0) * 1000)
        job.stats = {"pages": result.get("pages", 0), "chunks": len(chunks), "elapsed_ms": elapsed_ms}

        update("finished", 1.0)
        job.status = "completed"

    except Exception as e:
        job.status = "failed"
        job.error = str(e)
        job.stage = "failed"
        job.progress = 1.0

    # best-effort cleanup of uploaded file
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
    except Exception:
        pass


def job_to_dict(job: JobState) -> dict:
    d = asdict(job)
    # adapt to frontend types
    return {
        "job_id": d["job_id"],
        "status": d["status"],
        "doc_id": d.get("doc_id"),
        "progress": d.get("progress"),
        "stage": d.get("stage"),
        "strategy": d.get("strategy"),
        "strategy_signals": d.get("strategy_signals"),
        "stats": d.get("stats"),
        "error": d.get("error"),
    }
