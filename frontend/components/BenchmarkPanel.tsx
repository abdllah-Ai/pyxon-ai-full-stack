import React, { useEffect, useState } from 'react';
import { api } from '../services/api';
import { BenchmarkResponse } from '../types';

const MetricRow: React.FC<{ label: string; value: any }> = ({ label, value }) => (
  <div className="flex items-center justify-between border-b py-2 text-sm">
    <div className="text-gray-700">{label}</div>
    <div className="font-semibold">{typeof value === 'number' ? value.toFixed(4) : String(value)}</div>
  </div>
);

const BenchmarkPanel: React.FC = () => {
  const [latest, setLatest] = useState<BenchmarkResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [topK, setTopK] = useState(5);

  const loadLatest = async () => {
    setError(null);
    try {
      const res = await api.getLatestBenchmark();
      setLatest(res);
    } catch {
      // ignore if no runs yet
      setLatest(null);
    }
  };

  useEffect(() => {
    loadLatest();
  }, []);

  const run = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.runBenchmarks(topK);
      setLatest(res);
    } catch (e: any) {
      setError(e.message || 'Benchmark failed');
    } finally {
      setLoading(false);
    }
  };

  const m = latest?.metrics || {};

  return (
    <div className="max-w-5xl mx-auto px-6 md:px-12 py-8">
      <div className="flex items-start justify-between mb-6">
        <div>
          <h2 className="text-2xl font-bold">Benchmark Suite</h2>
          <p className="text-sm text-gray-600">Runs built-in tests for retrieval accuracy, Arabic/diacritics handling, and basic performance.</p>
        </div>
        <button
          onClick={loadLatest}
          className="text-xs font-semibold px-4 py-2 border rounded-full hover:bg-gray-50"
          disabled={loading}
        >
          Refresh
        </button>
      </div>

      {error ? (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg mb-6">{error}</div>
      ) : null}

      <div className="bg-white rounded-xl border shadow-sm p-6">
        <div className="flex flex-col md:flex-row gap-3 md:items-end md:justify-between">
          <div>
            <div className="text-sm font-semibold">Run benchmarks</div>
            <div className="text-xs text-gray-500 mt-1">The suite will ingest small sample docs (English + Arabic with diacritics) and measure recall@k + MRR.</div>
          </div>
          <div className="flex gap-3 items-end">
            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-1">Top K</label>
              <input
                type="number"
                min={1}
                max={20}
                value={topK}
                onChange={(e) => setTopK(parseInt(e.target.value || '5', 10))}
                className="w-28 px-3 py-2 border rounded-lg"
              />
            </div>
            <button
              onClick={run}
              disabled={loading}
              className="bg-black text-white px-6 py-2 rounded-lg font-semibold hover:bg-gray-800 disabled:bg-gray-300"
            >
              {loading ? 'Running...' : 'Run'}
            </button>
          </div>
        </div>

        {latest ? (
          <div className="mt-6">
            <div className="text-xs text-gray-500">Latest run: {latest.run_id} • {new Date(latest.created_at).toLocaleString()}</div>

            <div className="mt-4 grid grid-cols-1 md:grid-cols-2 gap-6">
              <div>
                <h3 className="font-bold mb-2">Retrieval metrics</h3>
                <div className="border rounded-lg px-4">
                  <MetricRow label="recall@k" value={m.recall_at_k ?? '—'} />
                  <MetricRow label="mrr" value={m.mrr ?? '—'} />
                  <MetricRow label="queries" value={m.total_queries ?? '—'} />
                  <MetricRow label="passing" value={m.passing_queries ?? '—'} />
                </div>
              </div>
              <div>
                <h3 className="font-bold mb-2">Performance</h3>
                <div className="border rounded-lg px-4">
                  <MetricRow label="avg_ingest_seconds" value={m.avg_ingest_seconds ?? '—'} />
                  <MetricRow label="rss_mb" value={m.rss_mb ?? '—'} />
                </div>
              </div>
            </div>

            <div className="mt-6">
              <h3 className="font-bold mb-2">Details</h3>
              <div className="bg-gray-50 border rounded-lg p-4 text-xs whitespace-pre-wrap">
                {JSON.stringify(latest.details, null, 2)}
              </div>
            </div>
          </div>
        ) : (
          <div className="mt-6 text-sm text-gray-600">No benchmark runs yet. Click <span className="font-semibold">Run</span> to execute the suite.</div>
        )}
      </div>
    </div>
  );
};

export default BenchmarkPanel;
