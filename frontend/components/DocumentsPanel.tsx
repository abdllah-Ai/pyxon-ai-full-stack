import React, { useEffect, useMemo, useState } from 'react';
import { api } from '../services/api';
import { Chunk, DocumentMetadata, SearchResult } from '../types';
import SearchPanel from './SearchPanel';
import StrategySignalsCard from './StrategySignalsCard';
import ChunkCard from './ChunkCard';

const DocumentsPanel: React.FC = () => {
  const [docs, setDocs] = useState<DocumentMetadata[]>([]);
  const [loadingDocs, setLoadingDocs] = useState(false);
  const [selectedDocId, setSelectedDocId] = useState<string | null>(null);
  const [docMeta, setDocMeta] = useState<DocumentMetadata | null>(null);
  const [chunks, setChunks] = useState<Chunk[]>([]);
  const [results, setResults] = useState<SearchResult[]>([]);
  const [searchLoading, setSearchLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadDocs = async () => {
    setLoadingDocs(true);
    setError(null);
    try {
      const data = await api.listDocuments();
      setDocs(data);
      if (!selectedDocId && data.length) {
        setSelectedDocId(data[0].doc_id);
      }
    } catch (e: any) {
      setError(e.message || 'Failed to load documents');
    } finally {
      setLoadingDocs(false);
    }
  };

  useEffect(() => {
    loadDocs();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    const run = async () => {
      if (!selectedDocId) {
        setDocMeta(null);
        setChunks([]);
        setResults([]);
        return;
      }
      setError(null);
      try {
        const meta = await api.getDocument(selectedDocId);
        const ch = await api.getDocumentChunks(selectedDocId);
        setDocMeta(meta);
        setChunks(ch);
        setResults([]);
      } catch (e: any) {
        setError(e.message || 'Failed to load selected document');
      }
    };
    run();
  }, [selectedDocId]);

  const handleSearch = async (query: string, opts: { topK: number; mode: 'vector' | 'keyword' | 'hybrid' }) => {
    if (!selectedDocId) return;
    setSearchLoading(true);
    setError(null);
    try {
      const res = await api.search(selectedDocId, query, opts.topK, opts.mode);
      setResults(res);
    } catch (e: any) {
      setError(e.message || 'Search failed');
    } finally {
      setSearchLoading(false);
    }
  };

  const selectedTitle = useMemo(() => {
    const d = docs.find((x) => x.doc_id === selectedDocId);
    return d ? d.filename : '—';
  }, [docs, selectedDocId]);

  return (
    <div className="max-w-7xl mx-auto px-6 md:px-12 py-8">
      <div className="flex items-start justify-between mb-6">
        <div>
          <h2 className="text-2xl font-bold">Documents</h2>
          <p className="text-sm text-gray-600">Browse ingested documents, inspect chunks, and run searches.</p>
        </div>
        <button
          onClick={loadDocs}
          className="text-xs font-semibold px-4 py-2 border rounded-full hover:bg-gray-50"
          disabled={loadingDocs}
        >
          {loadingDocs ? 'Refreshing...' : 'Refresh'}
        </button>
      </div>

      {error ? (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg mb-6">
          {error}
        </div>
      ) : null}

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        <div className="lg:col-span-1">
          <div className="bg-white rounded-xl border shadow-sm p-4">
            <div className="flex items-center justify-between mb-3">
              <h3 className="font-semibold">Stored documents</h3>
              <span className="text-xs text-gray-500">{docs.length}</span>
            </div>
            <div className="space-y-2 max-h-[520px] overflow-auto pr-1">
              {docs.map((d) => (
                <button
                  key={d.doc_id}
                  onClick={() => setSelectedDocId(d.doc_id)}
                  className={`w-full text-left px-3 py-2 rounded-lg border transition-all ${selectedDocId === d.doc_id ? 'border-pyxon-yellow bg-pyxon-yellow/10' : 'border-gray-200 hover:bg-gray-50'}`}
                >
                  <div className="text-sm font-semibold truncate">{d.filename}</div>
                  <div className="text-xs text-gray-500 flex gap-2">
                    <span>{d.filetype.toUpperCase()}</span>
                    <span>•</span>
                    <span>{d.stats.chunks} chunks</span>
                  </div>
                </button>
              ))}
              {!docs.length && !loadingDocs ? (
                <div className="text-sm text-gray-500">No documents yet. Upload from the Ingest tab.</div>
              ) : null}
            </div>
          </div>
        </div>

        <div className="lg:col-span-3">
          <div className="bg-white rounded-xl border shadow-sm p-5 mb-6">
            <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
              <div>
                <div className="text-xs text-gray-500">Selected</div>
                <div className="text-lg font-bold break-words">{selectedTitle}</div>
              </div>
              {docMeta ? (
                <div className="flex gap-2 flex-wrap">
                  <span className="text-xs px-3 py-1 rounded-full bg-gray-100">Lang: {docMeta.language_guess}</span>
                  <span className="text-xs px-3 py-1 rounded-full bg-gray-100">Strategy: {docMeta.strategy}</span>
                  <span className="text-xs px-3 py-1 rounded-full bg-gray-100">Pages: {docMeta.stats.pages}</span>
                  <span className="text-xs px-3 py-1 rounded-full bg-gray-100">Chunks: {docMeta.stats.chunks}</span>
                </div>
              ) : null}
            </div>

            {docMeta ? (
              <div className="mt-4">
                <StrategySignalsCard signals={docMeta.strategy_signals} strategy={docMeta.strategy} />
                {docMeta.topics?.length ? (
                  <div className="mt-3 text-sm">
                    <span className="font-semibold">Top keywords/topics:</span> {docMeta.topics.join(', ')}
                  </div>
                ) : null}
              </div>
            ) : null}
          </div>

          <SearchPanel onSearch={handleSearch} docId={selectedDocId || undefined} isLoading={searchLoading} />

          {results.length ? (
            <div className="mb-6">
              <h3 className="text-lg font-bold mb-3">Search results</h3>
              <div className="grid grid-cols-1 gap-3">
                {results.map((r, idx) => (
                <div key={`${r.chunk_id}_${idx}`} className="bg-white border rounded-lg p-4">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="text-sm font-semibold break-all">{r.chunk_id}</div>
                      <div className="text-xs text-gray-500 mt-1">
                        p. {r.page_start} • {r.strategy}{r.section_title ? ` • ${r.section_title}` : ''}
                      </div>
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
          ) : null}

          <div>
            <h3 className="text-lg font-bold mb-3">Chunks ({chunks.length})</h3>
            <div className="grid grid-cols-1 gap-3">
              {chunks.map((ch) => (
                <ChunkCard key={ch.chunk_id} chunk={ch} />
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default DocumentsPanel;
