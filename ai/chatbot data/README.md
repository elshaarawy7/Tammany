# Tammany Medical AI Chatbot & RAG System

Cloud-ready FastAPI + Qdrant Cloud + Google Gemini RAG backend providing bilingual medical education and first-aid guidance for the Tammany application.

## Features

- **Google Gemini SDK Integration**: Powered by the official `google-genai` Python SDK (`gemini-2.5-flash` default) with optional Ollama (`gemma3:4b`) fallback.
- **Qdrant Cloud + Preserved BGE-M3 Hybrid Search**: Connects via `QDRANT_URL` + `QDRANT_API_KEY` preserving **1024-d `bge-m3` embeddings** (via in-process `bge_m3_onnx`, remote HuggingFace `BAAI/bge-m3`, or Ollama fallback), verified source metadata payloads, and stopword-filtered BM25 hybrid retrieval.
- **Verified Official Medical Knowledge Base**: Curated health-education & first-aid articles from **WHO (Arabic & English)**, **MedlinePlus**, **NHS**, and **CDC** (`data/medical_kb/documents.jsonl` / `documents.core_backup.jsonl`) plus **14,978 structured English medical Q&A records** (`data/medical_kb/medical_qa_clean.json`) with original source URLs preserved.
- **Clinical Safety & Hallucination Guardrails**: Pre-retrieval emergency triage (`123` / urgent care callouts), prescription/dosage refusal, ambiguity clarification, strict `dense_score >= 0.48` out-of-KB refusal, and post-generation `[n]`/URL verification.
- **Production HTTPS Ready**: PostgreSQL (`psycopg` v3) + SQLite support, reverse-proxy header support, configurable CORS, JWT / guest session isolation, sliding-window rate limiting, Railway config (`railway.json`), and a production `Dockerfile`.

## Quick Start (Local with Gemini + Qdrant Cloud)

```powershell
cd "ai\chatbot data"
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Edit `.env` (never commit `.env`) and set:
- `GEMINI_API_KEY`
- `QDRANT_URL` and `QDRANT_API_KEY`
- `JWT_SECRET_KEY` (64-char hex from `python -c "import secrets; print(secrets.token_hex(32))"`)

### One-Time Qdrant Cloud Data Migration

Upload the local Qdrant vectors & metadata **once** without duplicating:

```powershell
# 1) Preview migration safely
python scripts\migrate_qdrant_to_cloud.py --dry-run

# 2) Execute one-time idempotent migration from ./data/qdrant_db -> Qdrant Cloud
python scripts\migrate_qdrant_to_cloud.py

# Or ingest documents.jsonl + medical_qa_clean.json incrementally:
# python scripts\ingest_medical_kb.py --include-qa-json

# Fallback if migrating from a fresh clone without ./data/qdrant_db:
# python scripts\migrate_qdrant_to_cloud.py --from-jsonl data\medical_kb\documents.jsonl
```

### Run Backend Server

```powershell
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1 --proxy-headers --forwarded-allow-ips="*"
```

## Endpoints

- `GET /health` — Service liveness
- `GET /api/v1/chat/status` — RAG readiness, Qdrant mode (`qdrant_cloud` / `local_qdrant`), chunk count, active provider/model
- `POST /api/v1/chat/message` — Send medical question & get source-grounded bilingual answer + verified citations
- `GET /api/v1/chat/conversations` — List owned conversations
- `GET /api/v1/chat/conversations/{conversationId}` — Get conversation messages & citations
- `DELETE /api/v1/chat/conversations/{conversationId}` — Delete conversation

## Documentation

- [Architecture & RAG Workflow](docs/ARCHITECTURE.md)
- [API Documentation](docs/API_DOCUMENTATION.md)
- [Setup, Migration & Online Deployment Guide](docs/SETUP_AND_INGESTION.md)
- [Railway Deployment Guide](docs/DEPLOY_RAILWAY.md)
- [Model & RAG Evaluation Report](docs/MODEL_EVALUATION_REPORT.md)
