export type IngestStatus = 'idle' | 'processing' | 'completed' | 'failed';
export type ChunkingStrategy = 'fixed' | 'dynamic';

export interface StrategySignals {
  heading_ratio: number;
  short_line_density: number;
  colon_density: number;
  length_std: number;
}

export interface IngestStats {
  pages: number;
  chunks: number;
  elapsed_ms: number;
}

export interface IngestJob {
  job_id: string;
  status: IngestStatus;
  doc_id?: string;
  progress?: number;
  stage?: string;
  strategy?: ChunkingStrategy;
  strategy_signals?: StrategySignals;
  stats?: IngestStats;
  error?: string;
}

export interface Chunk {
  chunk_id: string;
  chunk_index: number;
  text_original: string;
  text_normalized: string;
  page_start: number;
  page_end: number;
  section_title: string;
  token_count: number;
  strategy: ChunkingStrategy;
  keywords?: string[];
  extra?: Record<string, any>;
}

export interface SearchResult {
  chunk_id: string;
  score: number;
  text_original: string;
  page_start: number;
  section_title: string;
  strategy: ChunkingStrategy;
}

export interface DocumentMetadata {
  doc_id: string;
  filename: string;
  filetype: string;
  language_guess: string;
  created_at: string;
  stats: {
    pages: number;
    chunks: number;
  };
  strategy: ChunkingStrategy;
  strategy_signals: StrategySignals;
  topics: string[];
}

export interface BenchmarkResponse {
  run_id: string;
  created_at: string;
  metrics: Record<string, any>;
  details: Record<string, any>;
}
