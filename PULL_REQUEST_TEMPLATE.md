## Summary
Brief overview of the implementation.

## Contact Information (REQUIRED)
📧 Email: <abdallah.tech.ai@gmail.com>
📱 Phone: <0796698015>

## Demo Link (REQUIRED)
🔗 Frontend: <https://pyxon-ai-full-stack-1.onrender.com >
🔗 Backend (API): <https://pyxon-ai-full-stack.onrender.com>
🔗 Swagger: <https://pyxon-ai-full-stack.onrender.com/docs>

## Features Implemented
- [ ] Document parsing (PDF, DOCX, TXT)
- [ ] Content analysis and chunking strategy selection
- [ ] Fixed and dynamic chunking
- [ ] Vector DB integration
- [ ] SQL DB integration
- [ ] Arabic language support
- [ ] Arabic diacritics support
- [ ] Benchmark suite
- [ ] RAG integration ready

## Architecture
High-level system design and key components.
(See ARCHITECTURE.md for details.)

## Technologies Used
List of libraries and frameworks.

## Benchmark Results
Summarize key metrics and include how you ran benchmarks.
(See BENCHMARK_RESULTS.md for details.)

## How to Run
### Backend
```bash
cd backend
python -m venv .venv
# activate venv
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

## Architecture Decisions & Trade-offs
Explain key decisions (e.g., why Chroma, why SQLite, how hybrid scoring works) and trade-offs.



## Limitations / Future Improvements
- List limitations.
- List future improvements.
