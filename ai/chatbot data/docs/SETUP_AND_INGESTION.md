# Tammany Medical AI Chatbot — Setup, Qdrant Cloud Migration & Deployment Guide

## 1. Prerequisites

- **Python**: 3.12+ (tested on Python 3.14.6)
- **Google Gemini API Key**: Created in Google AI Studio (`GEMINI_API_KEY`)
- **Qdrant Cloud Cluster**: Cluster URL (`QDRANT_URL`) and API Key (`QDRANT_API_KEY`)
- *(Optional fallback)* **Ollama** locally or remotely if using `AI_PROVIDER=ollama` / `EMBEDDING_PROVIDER=ollama`

## 2. Backend Setup (`ai/chatbot data/`)

```powershell
cd "ai\chatbot data"
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Generate a 64-character `JWT_SECRET_KEY`:
```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Configure `.env` (kept private locally — never commit `.env` or expose keys to Flutter):
- `AI_PROVIDER=gemini`
- `GEMINI_API_KEY=<your-gemini-api-key>`
- `GEMINI_CHAT_MODEL=gemini-2.5-flash`
- `EMBEDDING_PROVIDER=bge_m3_onnx` *(runs 1024-d `Xenova/bge-m3` INT8 ONNX locally without Ollama; requires ~1.5-2 GB RAM host. On 512 MB RAM tiers, set `EMBEDDING_PROVIDER=huggingface` + `HF_TOKEN=<your-hf-token>`)*
- `QDRANT_URL=https://<your-cluster>.cloud.qdrant.io:6333`
- `QDRANT_API_KEY=<your-qdrant-cloud-api-key>`

## 3. One-Time Migration to Qdrant Cloud

The repository ships 70 official health-education & first-aid articles in `data/medical_kb/documents.jsonl` plus 14,978 structured English medical Q&A items in `data/medical_kb/medical_qa_clean.json`. FastAPI **never** re-uploads data on startup. Run the migration script **once**:

```powershell
# Inspect source & target counts without writing
python scripts\migrate_qdrant_to_cloud.py --dry-run

# Upload all indexed chunks (preserving 1024-d bge-m3 vectors & metadata) once, safely deduplicated
python scripts\migrate_qdrant_to_cloud.py
```

If running from a fresh Git clone that does not have local `data/qdrant_db/`:
```powershell
python scripts\migrate_qdrant_to_cloud.py --from-jsonl data\medical_kb\documents.jsonl
```

To incrementally ingest `medical_qa_clean.json` or add a single medical URL locally:
```powershell
python scripts\ingest_medical_kb.py --from-qa-json data\medical_kb\medical_qa_clean.json
python scripts\ingest_medical_kb.py --add-url https://medlineplus.gov/asthma.html --doc-id mpl_asthma --title "Asthma - MedlinePlus" --org MedlinePlus --lang en --category chronic
```

## 4. Running Locally & Verifying Tests

```powershell
# Run full automated test suite (existing + Gemini SDK + Qdrant Cloud + migration tests)
pytest -v

# Start FastAPI server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1 --proxy-headers --forwarded-allow-ips="*"
```

Verify readiness:
- Health: `http://127.0.0.1:8000/health`
- Status: `http://127.0.0.1:8000/api/v1/chat/status` (confirm `"ragReady": true`, `"indexedChunks": 823`, `"vectorStoreMode": "qdrant_cloud"`, `"aiConfigured": true`)
- Swagger Docs: `http://127.0.0.1:8000/docs`

## 5. Online HTTPS Deployment (Docker / Cloud Platforms)

This folder includes a production [Dockerfile](../Dockerfile) ready for **Railway**, **Google Cloud Run**, **Render (2 GB+ instance)**, **Hugging Face Spaces**, or any Docker VPS:

```bash
# Build & test container locally
docker build -t tammany-medical-ai .
docker run --rm -p 8000:8000 --env-file .env tammany-medical-ai
```

### Deployment Checklist
1. **Set Backend Secrets Only on Host Dashboard** (`GEMINI_API_KEY`, `QDRANT_URL`, `QDRANT_API_KEY`, `JWT_SECRET_KEY`). Never embed them in Flutter code.
2. **Use Persistent Database on Ephemeral Containers**: Set `DATABASE_URL=postgresql://...` (managed Postgres such as Neon / Supabase / Railway Postgres) so conversation history persists across redeploys.
3. **Keep `--workers 1`**: Keeps the synchronized BM25 lexical index consistent inside one worker process (`Dockerfile` configures this automatically).
4. **Memory Sizing**: `bge_m3_onnx` (`onnx/model_int8.onnx`) is `542 MB` on disk and needs `>= 1.5–2 GB` container RAM (`--memory=2Gi` on Cloud Run / Starter+ plans). For `512 MB` free tiers, set `EMBEDDING_PROVIDER=huggingface` and `HF_TOKEN=...`.
5. **Connect Flutter Client over HTTPS**: Point the Flutter app to the deployed HTTPS base URL (`--dart-define=AI_BASE_URL=https://your-service.example.com`) so all `/api/v1/chat/*` calls reach this backend cleanly without localhost.
