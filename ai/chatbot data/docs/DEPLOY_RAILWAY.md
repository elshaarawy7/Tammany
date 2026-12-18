# Deploying the Chatbot API on Railway

Ollama cannot run on Railway, so the deployed service uses **Google Gemini** for both chat and embeddings, and a hosted **Qdrant Cloud** cluster for the vector index. Conversation history is stored in SQLite on a Railway Volume.

## 1. One-time prerequisites

1. **Gemini API key** — create one at https://aistudio.google.com/apikey
2. **Qdrant Cloud cluster** (free tier) — https://cloud.qdrant.io → create a cluster → copy the cluster **URL** and **API key**.

## 2. Index the knowledge base (run once, from your own machine)

Embeddings must be created with the same provider that the deployed service uses, so ingest with Gemini and point at Qdrant Cloud:

```powershell
cd "ai\chatbot data"
copy .env.example .env
```

Edit `.env`:

```
AI_PROVIDER=gemini
EMBEDDING_PROVIDER=gemini
GEMINI_API_KEY=<your key>
QDRANT_URL=<your qdrant cloud url>
QDRANT_API_KEY=<your qdrant api key>
```

Then:

```powershell
python scripts\ingest_medical_kb.py --from-jsonl data\medical_kb\documents.jsonl
```

Check that `indexedChunks` is greater than 0 later in `/api/v1/chat/status`.

## 3. Create the Railway service

1. Railway → **New Project** → **Deploy from GitHub repo** → pick `Tammany`.
2. Service **Settings → Source → Root Directory**: `ai/chatbot data`
   (`railway.json` in that folder already sets the start command and the `/health` check).
3. **Settings → Networking → Generate Domain**.
4. **Volumes → New Volume**, mount path: `/data`.
5. **Variables** (all required):

| Variable | Value |
|---|---|
| `AI_PROVIDER` | `gemini` |
| `EMBEDDING_PROVIDER` | `gemini` |
| `GEMINI_API_KEY` | your key |
| `QDRANT_URL` | Qdrant Cloud URL |
| `QDRANT_API_KEY` | Qdrant Cloud API key |
| `DATABASE_URL` | `sqlite:////data/medical_ai.db` |
| `JWT_SECRET_KEY` | the **same** value used by `backend/Mohamed Fathy`, so logged-in users can chat |

6. Deploy. When it is live, open `https://<your-domain>.up.railway.app/docs` (Swagger UI).

## 4. Verify

- `GET /health` → `{"status":"ok", ...}`
- `GET /api/v1/chat/status` → `ragReady: true`, `aiProvider: "gemini"`
- `POST /api/v1/chat/message` with `{"message": "ايدي اتحرقت بمية سخنة اعمل ايه؟"}` → answer with citations.

## Notes

- Without the Volume, the SQLite file is wiped on every redeploy and chat history is lost.
- Keep a single worker/instance (the default start command already does).
- After you have the public URL, add it to the "Live API" section of the main README, like `backend/Mohamed Fathy/README.md` does.
