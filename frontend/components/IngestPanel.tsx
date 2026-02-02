import React, { useEffect, useRef, useState } from 'react';
import { api } from '../services/api';
import { Chunk, DocumentMetadata, IngestJob, SearchResult } from '../types';
import FileUploader from './FileUploader';
import StrategySignalsCard from './StrategySignalsCard';
import SearchPanel from './SearchPanel';
import ChunkCard from './ChunkCard';

const IngestPanel: React.FC = () => {
  const [job, setJob] = useState<IngestJob | null>(null);
  const [jobId, setJobId] = useState<string | null>(null);
  const [doc, setDoc] = useState<DocumentMetadata | null>(null);
  const [chunks, setChunks] = useState<Chunk[]>([]);
  const [results, setResults] = useState<SearchResult[]>([]);
  const [searchLoading, setSearchLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const timerRef = useRef<number | null>(null);

  const clearTimer = () => {
    if (timerRef.current) {
      window.clearInterval(timerRef.current);
      timerRef.current = null;
    }
  };

  useEffect(() => () => clearTimer(), []);

  const startPolling = (id: string) => {
    clearTimer();
    timerRef.current = window.setInterval(async () => {
      try {
        const status = await api.getJobStatus(id);
        setJob(status);
        if (status.status === 'completed' && status.doc_id) {
          clearTimer();
          const meta = await api.getDocument(status.doc_id);
          const ch = await api.getDocumentChunks(status.doc_id);
          setDoc(meta);
          setChunks(ch);
        }
        if (status.status === 'failed') {
          clearTimer();
        }
      } catch (e: any) {
        setError(e.message || 'Failed to poll job');
      }
    }, 650);
  };

  const handleFileSelected = async (file: File) => {
    setError(null);
    setDoc(null);
    setChunks([]);
    setResults([]);
    setJob(null);
    setJobId(null);

    try {
      const id = await api.ingestDocument(file);
      setJobId(id);
      setJob({ job_id: id, status: 'processing', progress: 0, stage: 'queued' });
      startPolling(id);
    } catch (e: any) {
      setError(e.message || 'Upload failed');
    }
  };

  const handleSearch = async (query: string, opts: { topK: number; mode: 'vector' | 'keyword' | 'hybrid' }) => {
    if (!doc?.doc_id) return;
    setSearchLoading(true);
    setError(null);
    try {
      const res = await api.search(doc.doc_id, query, opts.topK, opts.mode);
      setResults(res);
    } catch (e: any) {
      setError(e.message || 'Search failed');
    } finally {
      setSearchLoading(false);
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-6 md:px-12 py-10">
      <div className="mb-8">
        <h1 className="text-3xl md:text-4xl font-extrabold tracking-tight">AI-Powered Document Parser</h1>
        <p className="text-gray-600 mt-2 max-w-3xl">
          Upload PDF / DOC / DOCX / TXT. The backend analyzes structure, chooses an intelligent chunking strategy, stores chunks in a vector database + SQL,
          and enables semantic retrieval with Arabic + diacritics support.
        </p>
      </div>

      {error ? (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg mb-6">{error}</div>
      ) : null}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div>
          <div className="bg-white rounded-xl border shadow-sm p-6">
            <h2 className="text-lg font-bold mb-3">1) Upload & ingest</h2>
            <FileUploader onFileSelected={handleFileSelected} disabled={job?.status === 'processing'} />

            {job ? (
              <div className="mt-4">
                <div className="flex items-center justify-between text-sm">
                  <div className="font-semibold">Job status: <span className="font-mono">{job.status}</span></div>
                  <div className="text-gray-500">{job.stage || ''}</div>
                </div>
                <div className="w-full bg-gray-200 rounded-full h-2 mt-2">
                  <div className="bg-pyxon-yellow h-2 rounded-full" style={{ width: `${Math.min(100, Math.max(0, job.progress || 0))}%` }} />
                </div>
                <div className="text-xs text-gray-500 mt-2">Job ID: {jobId}</div>
              </div>
            ) : null}
          </div>

          {doc ? (
            <div className="bg-white rounded-xl border shadow-sm p-6 mt-6">
              <h2 className="text-lg font-bold mb-2">2) Analysis & strategy</h2>
              <div className="flex flex-wrap gap-2 text-xs mb-3">
                <span className="px-3 py-1 rounded-full bg-gray-100">Lang: {doc.language_guess}</span>
                <span className="px-3 py-1 rounded-full bg-gray-100">Strategy: {doc.strategy}</span>
                <span className="px-3 py-1 rounded-full bg-gray-100">Pages: {doc.stats.pages}</span>
                <span className="px-3 py-1 rounded-full bg-gray-100">Chunks: {doc.stats.chunks}</span>
              </div>
              <StrategySignalsCard signals={doc.strategy_signals} strategy={doc.strategy} />
              {doc.topics?.length ? (
                <div className="mt-3 text-sm">
                  <span className="font-semibold">Top keywords/topics:</span> {doc.topics.join(', ')}
                </div>
              ) : null}
            </div>
          ) : null}
        </div>

        <div>
          <div className="bg-white rounded-xl border shadow-sm p-6">
            <h2 className="text-lg font-bold mb-3">3) Retrieve (RAG-ready)</h2>
            <SearchPanel onSearch={handleSearch} docId={doc?.doc_id} isLoading={searchLoading} />

            {results.length ? (
              <div className="mb-2">
                <div className="text-sm font-semibold mb-2">Top results</div>
                <div className="space-y-3">
                  {results.map((r, i) => (
                    <div key={`${r.chunk_id}_${i}`} className="border rounded-lg p-4">
                      <div className="flex items-start justify-between gap-3">
                        <div>
                          <div className="text-sm font-semibold break-all">{r.chunk_id}</div>
                          <div className="text-xs text-gray-500 mt-1">p. {r.page_start} • {r.strategy}{r.section_title ? ` • ${r.section_title}` : ''}</div>
                        </div>
                        <div className="text-xs text-gray-500">score {r.score.toFixed(3)}</div>
                      </div>
                      <div className="mt-2 text-sm whitespace-pre-wrap arabic-text">
                        {r.text_original.slice(0, 420)}{r.text_original.length > 420 ? '…' : ''}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <div className="text-sm text-gray-600">Run a search to see retrieved chunks here.</div>
            )}
          </div>

          {chunks.length ? (
            <div className="bg-white rounded-xl border shadow-sm p-6 mt-6">
              <h2 className="text-lg font-bold mb-3">4) Chunks preview</h2>
              <div className="space-y-3 max-h-[520px] overflow-auto pr-1">
                {chunks.slice(0, 20).map((ch) => (
                  <ChunkCard key={ch.chunk_id} chunk={ch} />
                ))}
                {chunks.length > 20 ? (
                  <div className="text-xs text-gray-500">Showing first 20 chunks. Use the Documents tab for full list.</div>
                ) : null}
              </div>
            </div>
          ) : null}
        </div>
      </div>
    </div>
  );
};

export default IngestPanel;
