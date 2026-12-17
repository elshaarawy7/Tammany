# Tammany Medical AI Chatbot & RAG System (Ahmed Mahmoud)

Standalone FastAPI + Qdrant + Bilingual RAG service providing the Medical AI Chatbot API for the Tammany application.

## Features

- **Bilingual Medical RAG**: Supports Arabic, Egyptian Arabic dialect cues, and English using `bge-m3` embeddings, Qdrant cosine vector search, and stopword-filtered BM25 hybrid retrieval.
- **Verified Official Medical Knowledge Base**: 70 official health-education & first-aid articles (**823 chunks**) ingested from **WHO (Arabic & English)**, **MedlinePlus**, **NHS**, and **CDC** with original source URLs preserved (`data/medical_kb/documents.jsonl`).
- **Clinical Safety & Hallucination Guardrails**: Pre-retrieval emergency triage (`123` / urgent care callouts), prescription/dosage refusal, ambiguity clarification, strict `dense_score >= 0.48` out-of-KB refusal, and post-generation `[n]`/URL verification.
- **Configurable Providers**: Local **Ollama** (`gemma3:4b` + `bge-m3`) by default, or switchable via `.env` to **Google Gemini** or **OpenAI-compatible** endpoints.

## Quick Start

```powershell
cd "ai\ahmed mahmoud"
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env

# Pull default Ollama models & ingest medical KB into Qdrant
ollama serve
ollama pull bge-m3
ollama pull gemma3:4b
python scripts\ingest_medical_kb.py --from-jsonl data\medical_kb\documents.jsonl

# Run API server (single worker for embedded Qdrant)
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

## Endpoints

- `GET /health` — Service liveness
- `GET /api/v1/chat/status` — RAG readiness, indexed chunk count, active model
- `POST /api/v1/chat/message` — Send medical question & get source-grounded answer + citations
- `GET /api/v1/chat/conversations` — List owned conversations
- `GET /api/v1/chat/conversations/{conversationId}` — Get conversation messages & citations
- `DELETE /api/v1/chat/conversations/{conversationId}` — Delete conversation

## Documentation

- [Architecture & RAG Workflow](docs/ARCHITECTURE.md)
- [API Documentation](docs/API_DOCUMENTATION.md)
- [Setup & Knowledge Base Ingestion](docs/SETUP_AND_INGESTION.md)
- [Model & RAG Evaluation Report](docs/MODEL_EVALUATION_REPORT.md)
