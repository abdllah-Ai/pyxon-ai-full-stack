import React, { useState } from 'react';

interface SearchPanelProps {
  onSearch: (query: string, opts: { topK: number; mode: 'vector' | 'keyword' | 'hybrid' }) => void;
  docId?: string;
  isLoading?: boolean;
}

const SearchPanel: React.FC<SearchPanelProps> = ({ onSearch, docId, isLoading }) => {
  const [query, setQuery] = useState('');
  const [mode, setMode] = useState<'vector' | 'keyword' | 'hybrid'>('hybrid');
  const [topK, setTopK] = useState(8);

  const handleSearch = () => {
    if (!query.trim()) return;
    onSearch(query, { topK, mode });
  };

  const disabled = !docId || isLoading;

  return (
    <div className="bg-white rounded-lg shadow-sm p-4 mb-6">
      <div className="flex flex-col md:flex-row gap-3 md:items-end">
        <div className="flex-1">
          <label className="block text-sm font-semibold text-gray-700 mb-1">Search query</label>
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
            className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-pyxon-yellow"
            placeholder="Ask in Arabic or English..."
          />
          {!docId ? (
            <p className="text-xs text-gray-500 mt-1">Upload a document first or select one from the Documents tab.</p>
          ) : null}
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="block text-sm font-semibold text-gray-700 mb-1">Mode</label>
            <select
              value={mode}
              onChange={(e) => setMode(e.target.value as any)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg"
              disabled={disabled}
            >
              <option value="hybrid">Hybrid</option>
              <option value="vector">Vector</option>
              <option value="keyword">Keyword</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-semibold text-gray-700 mb-1">Top K</label>
            <input
              type="number"
              min={1}
              max={20}
              value={topK}
              onChange={(e) => setTopK(parseInt(e.target.value || '8', 10))}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg"
              disabled={disabled}
            />
          </div>
        </div>

        <button
          onClick={handleSearch}
          disabled={disabled || !query.trim()}
          className="bg-black text-white px-6 py-2 rounded-lg font-semibold hover:bg-gray-800 transition-colors disabled:bg-gray-300 disabled:cursor-not-allowed"
        >
          {isLoading ? 'Searching...' : 'Search'}
        </button>
      </div>
    </div>
  );
};

export default SearchPanel;
