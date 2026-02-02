import { SearchResult, Chunk, IngestJob, DocumentMetadata, BenchmarkResponse } from '../types';

const API_BASE = (import.meta as any).env?.VITE_API_BASE_URL || 'http://localhost:8000';

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = {};
  const hasForm = options.body instanceof FormData;

  // merge caller headers (if any)
  if (options.headers) {
    Object.assign(headers, options.headers as Record<string, string>);
  }

  if (!hasForm && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `Request failed: ${res.status}`);
  }
  return (await res.json()) as T;
}

export const api = {
  async ingestDocument(file: File): Promise<string> {
    const fd = new FormData();
    fd.append('file', file);
    const data = await request<{ job_id: string }>('/api/ingest', { method: 'POST', body: fd });
    return data.job_id;
  },

  async getJobStatus(jobId: string): Promise<IngestJob> {
    return await request<IngestJob>(`/api/jobs/${jobId}`);
  },

  async listDocuments(): Promise<DocumentMetadata[]> {
    return await request<DocumentMetadata[]>('/api/documents');
  },

  async getDocument(docId: string): Promise<DocumentMetadata> {
    return await request<DocumentMetadata>(`/api/documents/${docId}`);
  },

  async getDocumentChunks(docId: string): Promise<Chunk[]> {
    return await request<Chunk[]>(`/api/documents/${docId}/chunks`);
  },

  async search(docId: string, query: string, topK: number = 8, mode: 'vector' | 'keyword' | 'hybrid' = 'hybrid'): Promise<SearchResult[]> {
    return await request<SearchResult[]>('/api/search', {
      method: 'POST',
      body: JSON.stringify({ doc_id: docId, query, top_k: topK, mode })
    });
  },

  async runBenchmarks(topK: number = 5): Promise<BenchmarkResponse> {
    return await request<BenchmarkResponse>('/api/benchmarks/run', {
      method: 'POST',
      body: JSON.stringify({ top_k: topK })
    });
  },

  async getLatestBenchmark(): Promise<BenchmarkResponse> {
    return await request<BenchmarkResponse>('/api/benchmarks/latest');
  }
};
