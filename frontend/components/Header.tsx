import React from 'react';

type View = 'ingest' | 'documents' | 'benchmarks' | 'api';

interface Props {
  view: View;
  setView: (v: View) => void;
}

const Header: React.FC<Props> = ({ view, setView }) => {
  const linkClass = (v: View) =>
    `hover:text-pyxon-yellow transition-colors ${view === v ? 'text-pyxon-yellow' : ''}`;

  return (
    <header className="bg-black text-white py-4 px-6 md:px-12 flex justify-between items-center sticky top-0 z-50 shadow-md">
      <div className="flex items-center gap-2 cursor-pointer" onClick={() => setView('ingest')}>
        <div className="bg-pyxon-yellow text-black font-bold text-xl px-2 py-1 rounded">PYXON</div>
        <span className="font-medium text-lg hidden sm:inline">AI Document Parser</span>
      </div>
      <nav className="flex gap-6 text-sm font-medium items-center">
        <button className={linkClass('ingest')} onClick={() => setView('ingest')}>Ingest</button>
        <button className={linkClass('documents')} onClick={() => setView('documents')}>Documents</button>
        <button className={linkClass('benchmarks')} onClick={() => setView('benchmarks')}>Benchmarks</button>
        <button className={linkClass('api')} onClick={() => setView('api')}>API</button>
        <button
          onClick={() => setView('ingest')}
          className="bg-pyxon-yellow text-black px-4 py-1.5 rounded-full font-bold text-xs hover:bg-white transition-all"
        >
          GET STARTED
        </button>
      </nav>
    </header>
  );
};

export default Header;
