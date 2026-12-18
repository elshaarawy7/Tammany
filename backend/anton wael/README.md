# Tammany Medical AI Chatbot API

Backend deployment and API exposure for the **Tammany** AI Chatbot & RAG system.

## Live Deployment (Railway)
- **Base URL:** https://tammany-production-2ddc4c48.up.railway.app
- **Swagger Docs:** https://tammany-production-2ddc4c48.up.railway.app/docs

## Core Endpoints
- **Status Check (`GET`):** `/api/v1/chat/status`
- **Send Message (`POST`):** `/api/v1/chat/message`
- **List Conversations (`GET`):** `/api/v1/chat/conversations`
- **Conversation Detail (`GET`):** `/api/v1/chat/conversations/{conversation_id}`
- **Delete Conversation (`DELETE`):** `/api/v1/chat/conversations/{conversation_id}`

## Source Code Location
The full FastAPI & RAG source code deployed on Railway is located at:
`ai/chatbot data` (configured as the `Root Directory` in Railway).

## Notes for Frontend Team
- `POST /api/v1/chat/message` and conversation endpoints require `HTTPBearer` authorization.
- Environment variables (API keys for AI models & Qdrant) should be configured in Railway **Variables**.
- Test the live API directly via Swagger at `/docs`.
