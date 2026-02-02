import React, { useEffect, useState } from 'react';
import Header from './components/Header';
import IngestPanel from './components/IngestPanel';
import DocumentsPanel from './components/DocumentsPanel';
import BenchmarkPanel from './components/BenchmarkPanel';
import ApiPanel from './components/ApiPanel';

type View = 'ingest' | 'documents' | 'benchmarks' | 'api';

const App: React.FC = () => {
  const [view, setView] = useState<View>('ingest');

  // optional: keep view in URL hash for simple navigation
  useEffect(() => {
    const fromHash = (window.location.hash || '').replace('#', '') as View;
    if (fromHash === 'ingest' || fromHash === 'documents' || fromHash === 'benchmarks' || fromHash === 'api') {
      setView(fromHash);
    }

    const handler = () => {
      const h = (window.location.hash || '').replace('#', '') as View;
      if (h === 'ingest' || h === 'documents' || h === 'benchmarks' || h === 'api') {
        setView(h);
      }
    };
    window.addEventListener('hashchange', handler);
    return () => window.removeEventListener('hashchange', handler);
  }, []);

  const navigate = (v: View) => {
    window.location.hash = v;
    setView(v);
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <Header view={view} setView={navigate} />
      {view === 'ingest' ? <IngestPanel /> : null}
      {view === 'documents' ? <DocumentsPanel /> : null}
      {view === 'benchmarks' ? <BenchmarkPanel /> : null}
      {view === 'api' ? <ApiPanel /> : null}
      <footer className="text-center text-xs text-gray-500 py-6">
        Pyxon AI Document Parser Demo • Frontend + FastAPI Backend
      </footer>
    </div>
  );
};

export default App;
