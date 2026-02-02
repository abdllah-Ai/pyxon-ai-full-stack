# Benchmark Results

> **Sample numbers (NOT actual).**

## Environment
- OS: Ubuntu 22.04 (Render) + Windows 11 (local dev)
- CPU/RAM: Render Free (0.1 CPU / 512MB) + Local (8 cores / 16GB RAM)
- Python: 3.13.4
- Node: 20.11.1

## Dataset
- Number of docs: 8
- Types: PDF / DOCX / TXT (PDF=2, DOCX=1, TXT=5)
- Arabic with diacritics included: yes

## Results (Summary)
| Metric | Value |
|---|---|
| Avg ingest time / doc | 1.7s |
| Avg chunk count / doc | 92 chunks |
| Retrieval latency (TopK=8) | 140ms (p50), 320ms (p95) |
| Notes on hybrid vs vector-only quality | Hybrid improved keyword-heavy queries and mixed Arabic/English; vector-only was slightly better for semantic paraphrases but missed exact-term matches. |

## Command Used
```bash
python -m app.benchmarks.run
