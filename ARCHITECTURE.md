# Architecture

## Overview
The system consists of:
- **Frontend (Vite)**: Upload documents, inspect chunking strategy output, and run searches.
- **Backend (FastAPI)**: Ingestion, parsing, chunking strategy selection, persistence, and retrieval.

## Data Flow
1) User uploads PDF/DOCX/TXT
2) Backend extracts text and runs lightweight structure analysis (headings, line density, length variance, etc.)
3) Backend selects a chunking strategy:
   - **Fixed chunking** for uniform text
   - **Dynamic chunking** for structured/heading-rich documents
4) Chunks and metadata are stored in:
   - **SQL DB** (documents, chunk metadata, processing info)
   - **Vector DB** (Chroma) for semantic search
   - **Optional BM25** (rank-bm25) for lexical scoring
5) Search supports **hybrid retrieval** (lexical + semantic) and returns top-k chunks with metadata.

## Components
- **Parser**: Text extraction and normalization (including Arabic and diacritics handling).
- **Chunker**: Fixed/dynamic chunking implementations + strategy selector.
- **Stores**:
  - SQL: metadata persistence (default SQLite; configurable)
  - Chroma: embeddings storage for similarity search
- **API layer**: endpoints for ingest, documents listing, chunks inspection, and search.

## Key Decisions & Trade-offs
- **Chroma**: quick local vector DB integration and easy persistence for demo environments.
- **SQLite default**: simple demo setup; can be swapped to Postgres via env for production.
- **Deterministic chunking heuristics**: explainable behavior and reproducible results.

## Production Notes
- Use managed DB (Postgres) + persistent disk for vector store.
- Add auth + per-tenant isolation if multiple users are expected.
- Add background jobs for large documents and long-running ingestion.

## Limitations
- No authentication / multi-tenant isolation by default.
- Persistence is local unless configured (DB + persistent disk).
- Benchmarks can be expanded with more datasets and retrieval metrics.
