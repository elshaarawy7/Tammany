# Tammany Medical AI Chatbot — Setup & Knowledge Base Ingestion Guide

## 1. Prerequisites

- **Python**: 3.14+ (project tested on Python 3.14.6)
- **Ollama** (for local offline-capable embeddings & LLM inference) — OR an API key for **Google Gemini** / **OpenAI-compatible** provider.

## 2. AI Backend Setup (`ai/ahmed mahmoud/`)

```powershell
cd "ai\ahmed mahmoud"
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Generate a 64-character `JWT_SECRET_KEY` and place it in `.env`:
```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

### Pulling Local Ollama Models (Default Provider)

Start the Ollama server and pull the selected embedding + chat models:
```powershell
ollama serve
ollama pull bge-m3
ollama pull gemma3:4b
```

*(Optional: to switch to Google Gemini or OpenAI-compatible APIs instead of Ollama, set `AI_PROVIDER=gemini` + `GEMINI_API_KEY=...` or `AI_PROVIDER=openai_compatible` + `OPENAI_API_KEY=...` in `.env` without modifying any code.)*

## 3. Medical Knowledge Base Ingestion

The ingestion script fetches official health education articles from **WHO (Arabic & English)**, **MedlinePlus**, **NHS**, and **CDC**, cleans boilerplate HTML, preserves exact source URLs, deduplicates by SHA-256 content hash, splits text into section-aware chunks, embeds them, and persists vectors into embedded **Qdrant** (`data/qdrant_db/`).

```powershell
# 1) Fetch live official medical sources and index into Qdrant:
python scripts\ingest_medical_kb.py --fetch-live

# 2) Re-index from previously fetched JSONL (skips unchanged documents automatically):
python scripts\ingest_medical_kb.py --from-jsonl data\medical_kb\documents.jsonl

# 3) Force full rebuild after switching embedding models:
python scripts\ingest_medical_kb.py --from-jsonl data\medical_kb\documents.jsonl --force-reindex

# 4) Add or update a single verified medical URL incrementally:
python scripts\ingest_medical_kb.py --add-url https://medlineplus.gov/asthma.html --doc-id mpl_asthma --title "Asthma - MedlinePlus" --org MedlinePlus --lang en --category chronic

# 5) Offline sample fallback (ONLY if internet/live sources are unavailable):
python scripts\ingest_medical_kb.py --sample-fallback
```

## 4. Running the Backend Server

> **Important:** When using embedded local Qdrant (`QDRANT_PATH`), run Uvicorn with a single worker (`--workers 1`) to avoid file lock contention. For multi-worker deployments, run a standalone Qdrant server and set `QDRANT_URL` in `.env`.

```powershell
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

- Swagger Docs: `http://127.0.0.1:8000/docs`
- Chat Status Check: `http://127.0.0.1:8000/api/v1/chat/status`

## 5. Client Connection Notes

Once the server is running on port `8000`, mobile/web clients connect to:
- **Local Desktop / Web / iOS Simulator**: `http://127.0.0.1:8000/api/v1/chat/*`
- **Android Emulator**: `http://10.0.2.2:8000/api/v1/chat/*`
- **Health Check**: `GET /health` and `GET /api/v1/chat/status` (see [API Documentation](API_DOCUMENTATION.md) for request/response schemas and `Bearer` JWT / `X-Chat-Session-Id` scoping).

## 6. Running Automated Tests & Benchmarks

```powershell
# AI backend unit + integration tests (uses temporary SQLite & in-memory Qdrant)
cd "ai\ahmed mahmoud"
pytest -v

# Reproducible RAG & LLM evaluation benchmark
python eval\run_evaluation.py --embed-models bge-m3 nomic-embed-text --llm-models gemma3:4b qwen2.5:3b llama3.2:3b qwen2.5-coder:7b
```
