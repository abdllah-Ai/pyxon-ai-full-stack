
import { IngestJob, DocumentMetadata, Chunk, SearchResult, StrategySignals, IngestStats } from '../types';

const MOCK_ARABIC_CHUNKS: Chunk[] = [
  {
    chunk_id: "ch_001",
    chunk_index: 1,
    text_original: "بِسْمِ اللَّهِ الرَّحْمَنِ الرَّحِيمِ. الْحَمْدُ لِلَّهِ رَبِّ الْعَالَمِينَ. الرَّحْمَنِ الرَّحِيمِ. مَالِكِ يَوْمِ الدِّينِ.",
    text_normalized: "بسم الله الرحمن الرحيم. الحمد لله رب العالمين. الرحمن الرحيم. مالك يوم الدين.",
    page_start: 1,
    page_end: 1,
    section_title: "الفاتحة",
    token_count: 45,
    strategy: "dynamic"
  },
  {
    chunk_id: "ch_002",
    chunk_index: 2,
    text_original: "يُعَدُّ النِّظَامُ العَرَبِيُّ فِي التَّشْكِيلِ (الحَرَكَاتُ) ضَرُورِيًّا لِفَهْمِ النَّصِّ بِدِقَّةٍ، حَيْثُ تَتَغَيَّرُ المَعَانِي بِتَغَيُّرِ حَرَكَةِ الحَرْفِ.",
    text_normalized: "يعد النظام العربي في التشكيل (الحركات) ضروريا لفهم النص بدقة، حيث تتغير المعاني بتغير حركة الحرف.",
    page_start: 1,
    page_end: 1,
    section_title: "مقدمة تقنية",
    token_count: 52,
    strategy: "dynamic"
  },
  {
    chunk_id: "ch_003",
    chunk_index: 3,
    text_original: "وَقَالَ ابْنُ جِنِّي: «إِنَّ الحَرَكَةَ بَعْضُ الحَرْفِ»، وَهَذَا يَدُلُّ عَلَى عُمْقِ الاتِّصَالِ بَيْنَ الصَّوْتِ وَالمَعْنَى.",
    text_normalized: "وقال ابن جني: «إن الحركة بعض الحرف»، وهذا يدل على عمق الاتصال بين الصوت والمعنى.",
    page_start: 2,
    page_end: 2,
    section_title: "أقوال العلماء",
    token_count: 38,
    strategy: "dynamic"
  }
];

class MockApiService {
  private activeJobs: Map<string, IngestJob> = new Map();

  async ingest(file: File): Promise<string> {
    const jobId = `job_${Math.random().toString(36).substr(2, 9)}`;
    const job: IngestJob = {
      job_id: jobId,
      status: 'processing',
      progress: 0,
      stage: 'uploading'
    };
    this.activeJobs.set(jobId, job);
    
    // Start async simulation
    this.simulateProgress(jobId);
    
    return jobId;
  }

  private async simulateProgress(jobId: string) {
    const stages = [
      { name: 'extracting', progress: 0.2 },
      { name: 'analyzing', progress: 0.4 },
      { name: 'chunking', progress: 0.6 },
      { name: 'embedding', progress: 0.8 },
      { name: 'completed', progress: 1.0 }
    ];

    for (const stage of stages) {
      await new Promise(resolve => setTimeout(resolve, 1200));
      const currentJob = this.activeJobs.get(jobId);
      if (currentJob) {
        if (stage.name === 'completed') {
          this.activeJobs.set(jobId, {
            ...currentJob,
            status: 'completed',
            progress: 1.0,
            stage: 'finished',
            doc_id: `doc_${Math.random().toString(36).substr(2, 9)}`,
            strategy: Math.random() > 0.5 ? 'dynamic' : 'fixed',
            strategy_signals: {
              heading_ratio: Math.random() * 0.4,
              short_line_density: Math.random() * 0.2,
              colon_density: Math.random() * 0.1,
              length_std: Math.random() * 0.5
            },
            stats: {
              pages: Math.floor(Math.random() * 20) + 1,
              chunks: Math.floor(Math.random() * 100) + 10,
              elapsed_ms: 3000 + Math.floor(Math.random() * 5000)
            }
          });
        } else {
          this.activeJobs.set(jobId, {
            ...currentJob,
            progress: stage.progress,
            stage: stage.name
          });
        }
      }
    }
  }

  async getJob(jobId: string): Promise<IngestJob> {
    const job = this.activeJobs.get(jobId);
    if (!job) throw new Error("Job not found");
    return job;
  }

  async getDocMetadata(docId: string): Promise<DocumentMetadata> {
    return {
      doc_id: docId,
      filename: "sample_document.pdf",
      filetype: "pdf",
      language_guess: "ar",
      created_at: new Date().toISOString(),
      stats: { pages: 10, chunks: 42 },
      strategy: "dynamic"
    };
  }

  async listChunks(docId: string): Promise<Chunk[]> {
    return MOCK_ARABIC_CHUNKS;
  }

  async search(query: string, docId: string): Promise<SearchResult[]> {
    // Basic mock search: filters our mock chunks based on whether the normalized query matches normalized text
    const normalizedQuery = query.toLowerCase();
    return MOCK_ARABIC_CHUNKS
      .filter(c => c.text_normalized.includes(normalizedQuery) || c.text_original.includes(query))
      .map(c => ({
        chunk_id: c.chunk_id,
        score: 0.85 + Math.random() * 0.1,
        text_original: c.text_original,
        page_start: c.page_start,
        section_title: c.section_title,
        strategy: c.strategy
      }));
  }
}

export const api = new MockApiService();
