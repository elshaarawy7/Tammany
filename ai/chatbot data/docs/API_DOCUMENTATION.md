# Tammany Medical AI Chatbot — API Documentation

All chat endpoints are served by the FastAPI application in `ai/chatbot data/` under prefix `/api/v1` and use the repository's standardized error schema (`ApiError`):

```json
{
  "httpStatusCode": 422,
  "errorType": "VALIDATION_ERROR",
  "errorMessage": "message: Message cannot be empty or whitespace only.",
  "fallbackInstruction": "Fix the listed fields and send the request again."
}
```

## Authentication & Session Scoping

- **Authenticated mode**: Send `Authorization: Bearer <accessToken>` (from `/api/v1/auth/login` or `/register`). Conversations are bound strictly to `user.userId`. Malformed or expired tokens always return `401 SESSION_EXPIRED`.
- **Guest demo mode** (`CHAT_REQUIRE_AUTH=false`, default for unauthenticated Home access): Send `X-Chat-Session-Id: <uuid>` header or `sessionId` in the request body. Guest conversations are isolated by `guestSessionId` and cannot access authenticated users' conversations.
- Set `CHAT_REQUIRE_AUTH=true` in `.env` to require a valid JWT on every `/api/v1/chat/*` route.

---

## Endpoints

### 1. `GET /api/v1/chat/status`
Returns non-sensitive RAG pipeline health, indexed vector count, and active model configuration.

**Response `200 OK`:**
```json
{
  "status": "ok",
  "ragReady": true,
  "indexedChunks": 823,
  "aiProvider": "gemini",
  "chatModel": "gemini-2.5-flash",
  "aiConfigured": true,
  "embeddingProvider": "bge_m3_onnx",
  "embeddingModel": "BAAI/bge-m3",
  "vectorStoreMode": "qdrant_cloud",
  "similarityThreshold": 0.48,
  "requireAuth": false
}
```

### 2. `POST /api/v1/chat/message`
Processes a user medical question through language detection, safety triage, hybrid Qdrant+BM25 retrieval, grounded LLM generation, citation verification, and SQLite persistence.

**Request Body:**
```json
{
  "message": "ايدي اتحرقت بمية سخنة دلوقتي، أعمل إيه؟",
  "conversationId": null,
  "sessionId": "tammany-guest-session-1234",
  "languageHint": null
}
```
- `message`: required, `1..1500` chars (non-blank).
- `conversationId`: optional UUID to continue an existing conversation (inherits prior conversation history).
- `languageHint`: optional `"ar"` or `"en"` override.

**Response `200 OK`:**
```json
{
  "conversationId": "c7c9d2b0-...",
  "sessionId": "tammany-guest-session-1234",
  "messageId": 2,
  "answer": "وفقاً للمصادر الطبية المعتمدة، يُنصح بتبريد الحرق تحت ماء جارٍ فاتر لمدة 20 دقيقة [1]...",
  "language": "ar",
  "isEgyptianDialect": true,
  "urgencyLevel": "caution",
  "insufficientEvidence": false,
  "needsClarification": false,
  "citations": [
    {
      "index": 1,
      "docId": "who_ar_burns",
      "title": "الحروق - منظمة الصحة العالمية",
      "section": "الإسعافات الأولية",
      "sourceOrg": "WHO",
      "url": "https://www.who.int/ar/news-room/fact-sheets/detail/burns",
      "language": "ar",
      "snippet": "...",
      "score": 0.7812
    }
  ],
  "modelUsed": "gemini-2.5-flash",
  "providerUsed": "gemini",
  "latencyMs": 1840,
  "createdAt": "2026-12-17T19:20:00.123456Z"
}
```

**Error Codes:**
- `401 SESSION_EXPIRED`: invalid/expired Bearer token, or missing token when `CHAT_REQUIRE_AUTH=true`.
- `403 FORBIDDEN_CONVERSATION`: attempting to continue a conversation belonging to another user or guest session.
- `404 CONVERSATION_NOT_FOUND`: invalid `conversationId`.
- `422 VALIDATION_ERROR`: blank, overly long, or malformed request payload.
- `429 RATE_LIMIT_EXCEEDED`: exceeded `CHAT_RATE_LIMIT_PER_MINUTE`.
- `503 AI_SERVICE_UNAVAILABLE` / `EMBEDDING_UNAVAILABLE`: LLM or embedding service unreachable.

### 3. `GET /api/v1/chat/conversations`
Lists conversations belonging to the current authenticated user or matching `X-Chat-Session-Id`.

### 4. `GET /api/v1/chat/conversations/{conversationId}`
Returns full message history and stored verified citations for an owned conversation.

### 5. `DELETE /api/v1/chat/conversations/{conversationId}`
Deletes an owned conversation and its messages (`204 No Content`).
