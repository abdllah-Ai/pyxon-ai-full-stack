import React, { useState } from 'react';
import { Chunk } from '../types';
import Modal from './Modal';

interface ChunkCardProps {
  chunk: Chunk;
  onSelect?: () => void;
  isActive?: boolean;
}

const ChunkCard: React.FC<ChunkCardProps> = ({ chunk, onSelect, isActive }) => {
  const [open, setOpen] = useState(false);
  return (
    <div
      className={`border rounded-lg p-4 cursor-pointer transition-all hover:shadow-md ${isActive ? 'border-pyxon-yellow shadow-md' : 'border-gray-200'}`}
      onClick={onSelect}
    >
      <div className="flex justify-between items-start mb-2">
        <div>
          <div className="flex items-center gap-2">
            <h3 className="font-semibold">Chunk {chunk.chunk_index}</h3>
            <span className={`text-xs px-2 py-0.5 rounded-full ${chunk.strategy === 'dynamic' ? 'bg-green-100 text-green-800' : 'bg-blue-100 text-blue-800'}`}
            >
              {chunk.strategy}
            </span>
            {chunk.section_title ? (
              <span className="text-xs px-2 py-0.5 rounded-full bg-gray-100 text-gray-700">
                {chunk.section_title}
              </span>
            ) : null}
          </div>
          <p className="text-xs text-gray-500 mt-1">
            Pages {chunk.page_start}–{chunk.page_end} • ~{chunk.token_count} tokens
          </p>
        </div>
        <button
          className="text-xs font-semibold px-3 py-1 border border-gray-300 rounded-full hover:bg-gray-100"
          onClick={(e) => {
            e.stopPropagation();
            setOpen(true);
          }}
        >
          View metadata
        </button>
      </div>
      <div className="text-sm text-gray-800 leading-relaxed arabic-text whitespace-pre-wrap">
        {chunk.text_original.length > 220 ? `${chunk.text_original.slice(0, 220)}…` : chunk.text_original}
      </div>

      <Modal title={`Chunk ${chunk.chunk_index} metadata`} isOpen={open} onClose={() => setOpen(false)}>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-sm">
          <div><span className="font-semibold">Chunk ID:</span> {chunk.chunk_id}</div>
          <div><span className="font-semibold">Strategy:</span> {chunk.strategy}</div>
          <div><span className="font-semibold">Pages:</span> {chunk.page_start}–{chunk.page_end}</div>
          <div><span className="font-semibold">Token count:</span> {chunk.token_count}</div>
          <div className="md:col-span-2"><span className="font-semibold">Section title:</span> {chunk.section_title || '—'}</div>
          <div className="md:col-span-2"><span className="font-semibold">Keywords:</span> {(chunk.keywords && chunk.keywords.length) ? chunk.keywords.join(', ') : '—'}</div>
        </div>
        <div className="mt-4">
          <div className="text-xs font-semibold text-gray-600 mb-1">Normalized (diacritics removed)</div>
          <div className="text-xs bg-gray-50 border rounded-lg p-3 whitespace-pre-wrap break-words">
            {chunk.text_normalized.slice(0, 600)}{chunk.text_normalized.length > 600 ? '…' : ''}
          </div>
        </div>
      </Modal>
    </div>
  );
};

export default ChunkCard;
