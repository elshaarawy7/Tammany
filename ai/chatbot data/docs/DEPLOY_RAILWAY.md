# Deploying the Chatbot API on Railway

Ollama cannot run on Railway, so the deployed service uses **Google Gemini** for chat and embeddings.
The vector index is a local Qdrant folder stored on a Railway Volume, and the knowledge base is indexed
**automatically in the background the first time the service starts** (no Qdrant Cloud account, no manual ingest).
Conversation history is stored in SQLite on the same Volume.

## 1. Prerequisite

**Gemini API key** — create one at https://aistudio.google.com/apikey and keep it private (never commit it or paste it in chat).

## 2. Create the Railway service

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
| `GEMINI_CHAT_MODEL` | `gemini-3.8-flash` |
| `GEMINI_EMBED_MODEL` | `gemini-embedding-2` |
| `AUTO_INGEST_ON_STARTUP` | `true` |
| `DATABASE_URL` | `sqlite:////data/medical_ai.db` |
| `QDRANT_PATH` | `/data/qdrant_db` |
| `JWT_SECRET_KEY` | the **same** value used by `backend/Mohamed Fathy`, so logged-in users can chat |

6. Deploy. When it is live, open `https://<your-domain>.up.railway.app/docs` (Swagger UI).

> Older Gemini models were retired: `text-embedding-004` was shut down on 2026-01-14, so always set
> `GEMINI_EMBED_MODEL=gemini-embedding-2`. Check https://ai.google.dev/gemini-api/docs/deprecations if a model returns 404.

## 3. First start: indexing takes a few minutes

On the first start the service embeds the whole knowledge base (about 70 documents / 800 chunks) in the background.
The API is already up during that time:

- `GET /api/v1/chat/status` → `indexedChunks` grows until indexing is done, then `ragReady: true`.
- Before that, chat questions return an "insufficient information" answer. Wait until `ragReady` is `true`.
- If Gemini rate-limits the free tier, the indexer waits and retries automatically.
- Restarts and redeploys skip documents that are already indexed, so this only happens once (the index lives on the Volume).
- Progress is visible in the Railway logs (`tammany.ingest` lines).

## 4. Verify

- `GET /health` → `{"status":"ok", ...}`
- `GET /api/v1/chat/status` → `ragReady: true`, `aiProvider: "gemini"`
- `POST /api/v1/chat/message` with `{"message": "ايدي اتحرقت بمية سخنة اعمل ايه؟"}` → answer with citations.

## Notes

- Without the Volume, the SQLite file and the index are wiped on every redeploy (history lost, re-indexing each time).
- Keep a single instance/worker: the local Qdrant folder can only be opened by one process.
- After you have the public URL, add it to the "Live API" section of the main README, like `backend/Mohamed Fathy/README.md` does.
- Prefer a hosted Qdrant instead? Set `QDRANT_URL` and `QDRANT_API_KEY` and run `python scripts/ingest_medical_kb.py --from-jsonl data/medical_kb/documents.jsonl` once from your machine.
