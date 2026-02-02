from __future__ import annotations

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime

IngestStatus = Literal["idle", "processing", "completed", "failed"]
ChunkingStrategy = Literal["fixed", "dynamic"]


class StrategySignals(BaseModel):
    heading_ratio: float = 0.0
    short_line_density: float = 0.0
    colon_density: float = 0.0
    length_std: float = 0.0


class IngestStats(BaseModel):
    pages: int = 0
    chunks: int = 0
    elapsed_ms: int = 0


class IngestJob(BaseModel):
    job_id: str
    status: IngestStatus
    doc_id: Optional[str] = None
    progress: Optional[float] = None
    stage: Optional[str] = None
    strategy: Optional[ChunkingStrategy] = None
    strategy_signals: Optional[StrategySignals] = None
    stats: Optional[IngestStats] = None
    error: Optional[str] = None


class DocumentStats(BaseModel):
    pages: int = 0
    chunks: int = 0


class DocumentMetadata(BaseModel):
    doc_id: str
    filename: str
    filetype: str
    language_guess: str
    created_at: datetime
    stats: DocumentStats
    strategy: ChunkingStrategy
    strategy_signals: StrategySignals = Field(default_factory=StrategySignals)
    topics: List[str] = Field(default_factory=list)


class Chunk(BaseModel):
    chunk_id: str
    chunk_index: int
    text_original: str
    text_normalized: str
    page_start: int
    page_end: int
    section_title: str
    token_count: int
    strategy: ChunkingStrategy
    keywords: List[str] = Field(default_factory=list)
    extra: Dict[str, Any] = Field(default_factory=dict)


class SearchRequest(BaseModel):
    query: str
    doc_id: str
    top_k: int = 8
    mode: Literal["vector", "keyword", "hybrid"] = "hybrid"


class SearchResult(BaseModel):
    chunk_id: str
    score: float
    text_original: str
    page_start: int
    section_title: str
    strategy: ChunkingStrategy


class BenchmarkConfig(BaseModel):
    top_k: int = 5


class BenchmarkResponse(BaseModel):
    run_id: str
    created_at: datetime
    metrics: Dict[str, Any]
    details: Dict[str, Any]


class RagRequest(BaseModel):
    doc_id: str
    query: str
    top_k: int = 5
    mode: Literal["vector", "keyword", "hybrid"] = "hybrid"
    llm: Literal["none"] = "none"  # placeholder for provider integration


class RagResponse(BaseModel):
    doc_id: str
    query: str
    answer: str
    context_chunks: List[SearchResult] = Field(default_factory=list)
