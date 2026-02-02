import React from 'react';

const ApiPanel: React.FC = () => {
  return (
    <div className="max-w-5xl mx-auto px-6 md:px-12 py-8">
      <h2 className="text-2xl font-bold mb-2">API</h2>
      <p className="text-sm text-gray-600 mb-6">Quick reference for the backend endpoints used by this demo UI.</p>

      <div className="bg-white border rounded-xl shadow-sm p-6">
        <h3 className="font-bold mb-3">Environment</h3>
        <div className="bg-gray-50 border rounded-lg p-4 text-sm">
          Frontend uses <code className="font-semibold">VITE_API_BASE_URL</code> (default: <code>http://localhost:8000</code>)
        </div>

        <h3 className="font-bold mt-6 mb-3">Endpoints</h3>
        <div className="space-y-3 text-sm">
          <div className="border rounded-lg p-4"><code className="font-semibold">POST /api/ingest</code> — upload a document (multipart form-data: <code>file</code>)</div>
          <div className="border rounded-lg p-4"><code className="font-semibold">GET /api/jobs/{'{job_id}'}</code> — poll ingestion status</div>
          <div className="border rounded-lg p-4"><code className="font-semibold">GET /api/documents</code> — list stored documents</div>
          <div className="border rounded-lg p-4"><code className="font-semibold">GET /api/documents/{'{doc_id}'}</code> — document metadata</div>
          <div className="border rounded-lg p-4"><code className="font-semibold">GET /api/documents/{'{doc_id}'}/chunks</code> — list chunks</div>
          <div className="border rounded-lg p-4"><code className="font-semibold">POST /api/search</code> — retrieve top chunks (vector / keyword / hybrid)</div>
          <div className="border rounded-lg p-4"><code className="font-semibold">POST /api/benchmarks/run</code> — run benchmark suite</div>
          <div className="border rounded-lg p-4"><code className="font-semibold">GET /api/benchmarks/latest</code> — latest benchmark results</div>
          <div className="border rounded-lg p-4"><code className="font-semibold">POST /api/rag/query</code> — RAG-ready endpoint (context-only demo)</div>
        </div>

        <h3 className="font-bold mt-6 mb-3">Swagger UI</h3>
        <div className="bg-gray-50 border rounded-lg p-4 text-sm">
          When the backend is running, open <code>http://localhost:8000/docs</code> for interactive API docs.
        </div>
      </div>
    </div>
  );
};

export default ApiPanel;
