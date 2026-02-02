
import React from 'react';
import { StrategySignals, ChunkingStrategy } from '../types';

interface Props {
  strategy: ChunkingStrategy;
  signals: StrategySignals;
}

const StrategySignalsCard: React.FC<Props> = ({ strategy, signals }) => {
  const getReasoning = () => {
    if (strategy === 'dynamic') {
      return "Selected Dynamic chunking because high heading ratio or length variation was detected, indicating a rich semantic structure that benefits from logical partitioning.";
    }
    return "Selected Fixed chunking due to high consistency in line density or repeating patterns (like tables/forms), ensuring stable context windows for high-density information.";
  };

  return (
    <div className="bg-black text-white p-6 rounded-2xl shadow-xl border border-pyxon-yellow/20">
      <div className="flex justify-between items-center mb-6">
        <h3 className="text-xl font-bold">Strategy Analysis</h3>
        <span className={`px-4 py-1 rounded-full text-sm font-bold ${strategy === 'dynamic' ? 'bg-pyxon-yellow text-black' : 'bg-white text-black'}`}>
          {strategy.toUpperCase()}
        </span>
      </div>
      
      <p className="text-sm text-gray-300 mb-6 leading-relaxed italic">
        "{getReasoning()}"
      </p>

      <div className="grid grid-cols-2 gap-4">
        <SignalItem label="Heading Ratio" value={signals.heading_ratio} />
        <SignalItem label="Short Line Density" value={signals.short_line_density} />
        <SignalItem label="Colon Density" value={signals.colon_density} />
        <SignalItem label="Length Variance" value={signals.length_std} />
      </div>
    </div>
  );
};

const SignalItem: React.FC<{ label: string; value: number }> = ({ label, value }) => (
  <div className="bg-white/5 p-3 rounded-lg border border-white/10">
    <div className="text-[10px] text-gray-400 uppercase tracking-wider mb-1 font-bold">{label}</div>
    <div className="text-lg font-mono text-pyxon-yellow">{(value * 100).toFixed(1)}%</div>
    <div className="w-full bg-white/10 h-1 mt-2 rounded-full overflow-hidden">
      <div 
        className="bg-pyxon-yellow h-full rounded-full transition-all duration-1000" 
        style={{ width: `${Math.min(value * 100, 100)}%` }}
      />
    </div>
  </div>
);

export default StrategySignalsCard;
