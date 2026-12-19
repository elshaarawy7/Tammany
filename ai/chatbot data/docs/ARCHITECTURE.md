# Tammany Medical AI Chatbot — System & RAG Architecture

## 1. High-Level System Architecture

The Medical AI Chatbot is hosted as a standalone FastAPI RAG service in `ai/chatbot data/`, providing bilingual REST APIs for the **Tammany (`tamenny`)** application alongside the existing **Mohamed Fathy Auth API** (`backend/Mohamed Fathy/`) and **FirstAidApi** (.NET OSM nearby-facilities service).

```mermaid
flowchart TB
    subgraph Client["Tammany Client Application (Mobile / Web)"]
        UI["Bilingual Chat Client (RTL Arabic / LTR English)"]
        Http["HTTPS Client (Optional Bearer JWT + X-Chat-Session-Id)"]
        UI --> Http
    end

    subgraph Backend["Medical AI FastAPI Service (ai/chatbot data/app/)"]
        ChatAPI["/api/v1/chat/* (routers/chat.py)"]
        Sec["Security & Rate Limit (OptionalCurrentUser, SlidingWindowRateLimiter)"]
        DB[("SQLite / PostgreSQL DB (chat_conversations, chat_messages)")]
        RAG["MedicalRagPipeline (app/rag/pipeline.py)"]
        ChatAPI --> Sec --> RAG
        ChatAPI --> DB
    end

    subgraph Knowledge["Knowledge & Cloud AI Infrastructure"]
        Qdrant[("Qdrant Cloud (1024-d Cosine) + BM25 Index")]
        Migrate["One-Time Migration (scripts/migrate_qdrant_to_cloud.py)"]
        Embed["EmbeddingProvider (BGE-M3 ONNX / HuggingFace / Ollama Fallback)"]
        LLM["LLMProvider (Google Gemini SDK default / Ollama Fallback)"]
        Migrate --> Qdrant
        RAG --> Embed
        RAG --> Qdrant
        RAG --> LLM
    end

    Http -->|"HTTPS / JSON"| ChatAPI
```

## 2. End-to-End Bilingual RAG Pipeline Workflow

```mermaid
flowchart TD
    Q["User Question (Arabic / Egyptian Arabic / English)"] --> P1["1. Query Preprocessing & Normalization"]
    P1 --> P2["2. Language Detection (AR / EN + Egyptian Dialect Flag)"]
    P2 --> P3["3. Pre-Retrieval Emergency Triage & Ambiguity Check"]
    P3 --> P4["4. Follow-Up Contextualization (Last User Turn if <= 10 words)"]
    P4 --> P5["5. Bilingual Query Expansion (Egyptian/MSA -> AR+EN Medical Cues)"]
    P5 --> P6["6. Generate Query Embedding (1024-d bge-m3)"]
    P6 --> P7["7. Hybrid Retrieval (Qdrant Cloud Cosine + BM25 Lexical Fusion)"]
    P7 --> P8{"8. Relevance Filter\n(dense_score >= RAG_SIMILARITY_THRESHOLD?)"}

    P8 -- "No Chunks Pass" --> Fallback["Return Safe Uncertainty or Clarification Response (No LLM Guessing, citations=[])"]
    P8 -- "Relevant Chunks Found" --> Ctx["9. Build Bounded Context [1]..[k] (max 4500 chars)"]

    Ctx --> Prompt["10. Inject Evidence-Grounded Bilingual System Prompt + Safety Rules"]
    Prompt --> Gen["11. LLM Generation (temperature=0.15)"]
    Gen --> Val["12. Post-Generation Validation:\n- Strip invalid [n] & ungrounded URLs\n- Verify Emergency Notice (123) & Disclaimer\n- Attach Verified Metadata Citations"]
    Val --> DB["13. Persist User & Assistant Turns in SQLite / PostgreSQL"]
    Fallback --> DB
    DB --> UI["14. Return Bilingual Answer + Verified Citations JSON to Client"]
```

## 3. AI Module Structure

| Layer | Location | Purpose |
| --- | --- | --- |
| FastAPI App & Middleware | `ai/chatbot data/app/main.py` & `app/core/` | CORS, sliding-window rate limiting, JWT session scoping, standardized error handling |
| FastAPI Chat API | `ai/chatbot data/app/routers/chat.py` | `/api/v1/chat/status`, `/message`, `/conversations`, `/conversations/{id}` |
| Database Models | `ai/chatbot data/app/models/chat.py` & `app/db/chat_repository.py` | `ChatConversation` and `ChatMessageRecord` tables in SQLite |
| RAG & Safety Engine | `ai/chatbot data/app/rag/` | `arabic_nlp.py`, `safety.py`, `prompts.py`, `embeddings.py`, `vector_store.py`, `llm.py`, `pipeline.py` |
| KB Ingestion Pipeline | `ai/chatbot data/app/rag/ingest.py` & `scripts/ingest_medical_kb.py` | Fetches, cleans, deduplicates (SHA-256), chunks, embeds, and indexes WHO/MedlinePlus/NHS/CDC articles and `medical_qa_clean.json` QA corpora |
| Evaluation Framework | `ai/chatbot data/eval/` | 26-case bilingual evaluation dataset & automated evaluation runner |
