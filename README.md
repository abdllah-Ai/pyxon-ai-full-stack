# Pyxon AI – AI-Powered Document Parser Demo (Full Stack)

This repository contains a **full-stack** implementation of the Pyxon AI entry task:

- **Frontend** (React + Vite) demo UI
- **Backend** (FastAPI) document ingestion, chunking strategy selection, vector + SQL storage, and retrieval
- **Benchmark suite** to evaluate retrieval, chunking, and Arabic/diacritics handling

## Features

- Upload & parse: **PDF / DOC / DOCX / TXT**
- Content analysis + automatic choice of **fixed vs dynamic** chunking
- Arabic support including **diacritics (harakat)** with diacritic-insensitive search
- Storage:
  - **Vector DB**: Chroma (persisted on disk)
  - **SQL DB**: SQLite (persisted on disk)
- Retrieval modes: vector / keyword (BM25) / hybrid
- Benchmarks: recall@k + MRR + basic chunk stats + performance (RSS/memory)
- RAG-ready endpoint (context-only demo): `/api/rag/query`


### .DOC note

Legacy **.doc** support is best-effort:
- On **Windows**, it can convert via **MS Word** (COM automation) if Word is installed (uses `pywin32`).
- On **Linux/Docker**, it can use `antiword` / `catdoc` / LibreOffice if present.

If none of these are available, convert `.doc` → `.docx` before uploading.

---

## Quickstart (Local)

### 1) Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# run
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Backend will create `./data/` for SQLite + Chroma persistence.

### 2) Frontend

```bash
cd frontend
npm install

# configure API base URL
# create .env file (or edit) with:
# VITE_API_BASE_URL=http://localhost:8000

npm run dev
```

Open the UI at the Vite URL (usually `http://localhost:5173`).

---

## Benchmarks

### From API

- `POST /api/benchmarks/run` – runs the built-in suite and stores results
- `GET /api/benchmarks/latest` – fetches latest run

### From CLI

```bash
cd backend
python -m app.benchmarks.run
```

---

## Notes on Embeddings

The default embedder is a **HashingVectorizer** (no downloads needed, works offline).

Optional: for higher quality multilingual embeddings, set in `backend/.env`:

```
EMBEDDER=sentence_transformers
ST_MODEL_NAME=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
```

If the model cannot be downloaded/loaded, the backend automatically falls back to hashing.

---

## API (Most Used)

- `POST /api/ingest` (multipart file) → `{ job_id }`
- `GET /api/jobs/{job_id}` → job status + chosen strategy + stats
- `GET /api/documents` → list stored docs
- `GET /api/documents/{doc_id}/chunks` → list chunks
- `POST /api/search` → semantic retrieval (vector/keyword/hybrid)
- `POST /api/benchmarks/run` → run benchmark suite
- `POST /api/rag/query` → RAG-ready endpoint (context-only demo)

---

## Repo Structure

- `frontend/` – React UI
- `backend/` – FastAPI service + benchmark suite

