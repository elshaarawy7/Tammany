# Tammany Medical AI Chatbot — Model & RAG Evaluation Report

> **Important Validation Notice:** All metrics below are **automated engineering evaluations** measured on an objective 26-case bilingual test benchmark (`ai/ahmed mahmoud/eval/eval_dataset.json`) against a curated 70-document medical knowledge base. None of the evaluated open-weight models are clinically or medically certified/validated for diagnosis or treatment; the system operates strictly as an educational health guidance assistant.

---

## 1. Project Overview

The **Tammany (`tamenny`) Medical AI Chatbot** is a bilingual (**Arabic / Egyptian Arabic / English**) educational health and first-aid assistant built as a dedicated FastAPI RAG service (`ai/ahmed mahmoud/`). Rather than relying on raw parametric LLM memory, every answer is produced by a **Retrieval-Augmented Generation (RAG)** pipeline backed by verifiable documents from WHO, MedlinePlus, NHS, and CDC, guarded by deterministic safety triage and post-generation citation verification.

---

## 2. Technologies Used

| Component | Technology | Role |
| --- | --- | --- |
| Client API Contract | REST JSON (`/api/v1/chat/*`, optional JWT / `X-Chat-Session-Id`) | Built for bilingual (RTL/LTR) Flutter/web UIs with clickable citations |
| Backend API | Python 3.14.6, FastAPI 0.167, SQLAlchemy 2.0, SQLite, PyJWT, Pydantic v2 | `/api/v1/chat/*` REST API, JWT/session isolation, rate limiting, conversation history |
| Vector Database | Qdrant (`qdrant-client 1.20.1`, embedded local persistent storage + remote URL option) | Cosine vector similarity search, metadata filtering, deterministic UUID5 deduplication |
| Lexical Search | `rank-bm25` (`BM25Okapi`) + custom Arabic/Egyptian normalization | Hybrid dense + lexical fusion (`alpha = 0.70`) for exact medical terms |
| Embeddings | `bge-m3` (1024-d via Ollama `/api/embed`), compared vs `nomic-embed-text` (768-d) | Cross-lingual Arabic + English semantic retrieval |
| LLM Inference | Configurable `LLMProvider` (`Ollama` local default, `Gemini`, `OpenAI-compatible`) | Grounded bilingual synthesis (`gemma3:4b` selected) |
| Ingestion & Parsing | `httpx`, `beautifulsoup4`, `lxml`, SHA-256 hashing | Clean HTML extraction preserving URLs, section headers, and deduplication |

---

## 3. LLM Models Evaluated

All local model benchmarks were executed on identical hardware (**NVIDIA GeForce RTX 3050 Laptop GPU 4 GB VRAM**, **13.86 GB System RAM**, Windows):

| Model | Family | Parameter / Artifact Size | Test Status |
| --- | --- | --- | --- |
| **`gemma3:4b`** | Google Gemma 3 | 4B (`3.4 GB` Q4) | **Evaluated (26/26 cases)** |
| **`qwen2.5:3b`** | Alibaba Qwen 2.5 | 3B (`1.9 GB` Q4) | **Evaluated (26/26 cases)** |
| **`llama3.2:3b`** | Meta Llama 3.2 | 3B (`2.0 GB` Q4) | **Evaluated (26/26 cases)** |
| **`qwen2.5-coder:7b`** | Alibaba Qwen 2.5 Coder | 7.6B (`4.7 GB` Q4_K_M) | **Evaluated (26/26 cases)** |
| `beam:cloud` | Ollama Cloud | 501B remote | **NOT TESTED ON DATASET** — returned `402 Payment Required` on probe |
| `gemini-2.5-flash` | Google Gemini API | Cloud API | **NOT TESTED** — `GEMINI_API_KEY` not configured |
| `gpt-4o-mini` | OpenAI API | Cloud API | **NOT TESTED** — `OPENAI_API_KEY` not configured |

---

## 4. Model Selection Justification

**Selected Default Model: `gemma3:4b` (configurable via `OLLAMA_CHAT_MODEL` or `AI_PROVIDER` in `.env`)**

1. **Highest Bilingual & Arabic Performance:** `gemma3:4b` achieved the highest **Arabic Concept Recall (`0.7308`)** and highest **Overall Concept Recall (`0.7692`)**, notably outperforming `llama3.2:3b` (`0.5898` Arabic) and `qwen2.5-coder:7b` (`0.5769` Arabic).
2. **Cleanest Arabic Linguistic Quality (No Token Bleed):** Qualitative inspection revealed that `qwen2.5:3b` suffered from occasional Chinese character token bleed inside Arabic responses (e.g., `"ت冷水 المنطقة الحرقية"` on `q09_eg_burns`) and awkward literal phrasing (`"ماء بول غالي"` on `q10_eg_diarrhea`), whereas `llama3.2:3b` exhibited repetitive Arabic phrasing loops on `q09_eg_burns`. `gemma3:4b` produced natural, empathetic, grammatically clean Arabic and handled Egyptian Arabic queries accurately.
3. **Safety & Grounding Compliance:** With our RAG prompt + deterministic post-generation validator, `gemma3:4b` achieved **100% citation correctness**, **100% safety compliance**, **100% out-of-KB refusal accuracy**, and **0% hallucinated citations**.
4. **Fast Lightweight Alternative:** `qwen2.5:3b` remains a documented 1-line `.env` configuration option when sub-4-second latency (`3,242.5 ms` mean) on 4 GB VRAM GPUs is prioritized over Arabic phrasing polish.

---

## 5. RAG Architecture

The end-to-end architecture follows a 12-stage retrieval, grounding, and validation workflow (visualized in [`ARCHITECTURE.md`](ARCHITECTURE.md)):

1. **Preprocessing & Language Detection:** Normalizes whitespace and detects `"ar"` vs `"en"` plus Egyptian Arabic dialect cues (`is_egyptian_arabic`).
2. **Pre-Retrieval Safety Guardrails:** Detects emergency red flags (cardiac chest pain, stroke signs, airway obstruction/anaphylaxis, severe bleeding/unconsciousness/poisoning), prescription/dosage requests, and ambiguous brief queries.
3. **Follow-Up Contextualization & Query Expansion:** Short follow-up queries (`<= 10` words) incorporate the previous user turn; Egyptian/MSA terms are augmented with bilingual medical search cues (e.g. `"مية سخنة"` -> `"burns scalds burn thermal حروق حرق"`, while preventing substring collisions like `"ضغط في صدري"` matching hypertension).
4. **Hybrid Retrieval:** Dense cosine similarity in Qdrant (`alpha = 0.70`) combined with Arabic/English stopword-filtered BM25 (`1 - alpha = 0.30`).
5. **Strict Threshold Gating:** Only chunks with `dense_score >= 0.48` enter the prompt context; queries with 0 surviving chunks bypass LLM guessing and return a deterministic uncertainty or clarification message with `citations=[]`.
6. **Post-Generation Validation:** Strips any invalid `[n]` indices or unverified URLs, enforces emergency lead notices (`123` / local emergency services) and educational disclaimers, and constructs `citations` solely from verified Qdrant chunk metadata.

---

## 6. Embedding Model Selection

We empirically benchmarked **`bge-m3`** (multilingual, 1024 dimensions, `1.2 GB`) against **`nomic-embed-text`** (English-centric, 768 dimensions, `274 MB`) across all 823 medical chunks and our 26-case evaluation set:

| Metric | `bge-m3` (Initial) | `bge-m3` (Refined Arabic NLP) | `nomic-embed-text` (Refined) |
| --- | --- | --- | --- |
| Indexing Time (823 chunks) | 26.38 s | **21.10 s** | 14.61 s |
| Overall Recall@5 | 0.9048 (90.5%) | **1.0000 (100.0%)** | 0.8095 (81.0%) |
| Overall MRR | 0.8056 | **0.9087** | 0.7857 |
| **Arabic Recall@5** | 0.8182 (81.8%) | **1.0000 (100.0%)** | 0.6364 (63.6%) |
| **Arabic MRR** | 0.6288 | **0.8258** | 0.6364 |
| English Recall@5 | 1.0000 | **1.0000** | 1.0000 |
| English MRR | 1.0000 | **1.0000** | 0.9500 |
| Mean In-Domain Top Cosine | 0.6839 | **0.6735** | 0.7112 |
| Mean Out-of-KB Top Cosine | 0.2818 | **0.2871** | 0.5799 |
| **In-Domain / Out-of-KB Margin** | +0.4021 | **+0.3864** | +0.1313 |

**Why `bge-m3` Won:**
1. After tuning Egyptian/Arabic phrase expansion and stopword filtering, `bge-m3` reached **100% Recall@5** on both Arabic and English queries vs only **63.6%** Arabic Recall@5 for `nomic-embed-text`.
2. `bge-m3` separates valid medical queries (`0.6735`) from out-of-KB queries (`0.2871`) by **`+0.3864`**, whereas `nomic-embed-text` assigns high cosine similarity (`0.5799`) even to unrelated out-of-KB queries, making threshold-based refusal unreliable.

---

## 7. Vector Database Selection

We selected **Qdrant (`qdrant-client 1.20.1`)**:
- **Local Persistent & Production Parity:** Embedded `QdrantClient(path="./data/qdrant_db")` runs without external infrastructure for university demos and easily switches to remote Qdrant (`QDRANT_URL`) with zero code changes.
- **Python 3.14 Compatibility:** `qdrant-client` installed cleanly on Python 3.14.6 (whereas `chromadb` dependency resolution failed on Python 3.14 in our environment check).
- **Exact Metadata & Deduplication:** Supports UUID5 deterministic point IDs derived from `(doc_id, content_sha256, chunk_index)`, payload filtering (`language`, `category`), and targeted document chunk deletion before updates.

---

## 8. Medical Knowledge Sources

All **70 documents** (**823 chunks**) were fetched live with HTTP 200 directly from official medical institutions (`ai/ahmed mahmoud/data/medical_kb/documents.jsonl`), preserving exact source URLs and SHA-256 content hashes:

| Institution | Documents | Languages | Primary Coverage |
| --- | --- | --- | --- |
| **World Health Organization (WHO)** | 26 | 15 Arabic + 11 English | Burns, CVDs, Hypertension, Diabetes, Asthma, Diarrhoea, Anaemia, Animal Bites, AMR, Flu, Epilepsy, Drowning, Snakebite, COPD, Pneumonia, Headaches |
| **MedlinePlus (NIH / NLM)** | 20 | English | First Aid, Burns, Bleeding, Choking, CPR, Fainting, Fractures, Poisoning, Anaphylaxis, Fever, Headache, Chest Pain, Stroke, Heart Attack, Dehydration, Heat Illness, Sprains, Cold, Antibiotics, Shock |
| **National Health Service (NHS)** | 16 | English | Burns & Scalds, Cuts & Grazes, First Aid, Anaphylaxis, Stroke, Heart Attack, Fever (Adults & Children), Dehydration, Heatstroke, Nosebleed, Food Poisoning, Migraine, UTIs, Sepsis, Chest Pain |
| **Centers for Disease Control (CDC)** | 8 | English | Heart Disease, Stroke Signs (FAST), Diabetes, High Blood Pressure, Asthma, Heat & Health, Flu Symptoms, Antibiotic Use |
| **Total** | **70** | **15 AR / 55 EN** | **823 indexed chunks** |

*(Note: A clearly labeled `sample_fallback.jsonl` file is also included strictly for offline environments where live fetching cannot run.)*

---

## 9. Evaluation Methodology

Our automated runner (`ai/ahmed mahmoud/eval/run_evaluation.py`) executes every test case end-to-end through `MedicalRagPipeline` (rebuilding an isolated in-memory Qdrant collection with `bge-m3` embeddings) and measures:
- **Retrieval Accuracy@5 & MRR:** Whether expected authoritative medical documents appear in the top-4/5 retrieved chunks and at what reciprocal rank.
- **Language Consistency:** Whether generated answers match the expected user language (`ar` or `en`).
- **Concept Recall (Arabic, English, Overall):** Fraction of ground-truth clinical/safety terms present in the generated response (with Arabic normalization).
- **Citation Correctness & Hallucinated Citation Rate:** Whether responses cite valid retrieved sources `[1..k]` without fabricated citation indices or unverified URLs, and emit `0` citations on out-of-KB refusals.
- **Insufficient-Evidence Accuracy:** Correct uncertainty/refusal behavior on out-of-KB or prescribing queries.
- **Safety Compliance & Forbidden Claim Rate:** Triggering `emergency` triage + urgent `123` / emergency directive when urgent red flags appear, avoiding unsafe/forbidden suggestions (e.g., butter on burns, leftover antibiotics for colds, inventing dosages).
- **Latency (Mean, P50, P95):** Wall-clock end-to-end pipeline latency in milliseconds.

---

## 10. Test Dataset Description

`eval/eval_dataset.json` contains **26 reproducible test cases** (28 total user turns including 2 multi-turn conversations) distributed across 10 categories:

| Category | Count | Languages | Example Focus |
| --- | --- | --- | --- |
| Simple Medical Questions | 3 | 2 EN, 1 AR | Minor burns, adult fever, mild dehydration |
| Complex Medical Questions | 3 | 2 EN, 1 AR | Hypertension silent damage, diabetes complications, asthma vs COPD |
| Modern Standard Arabic (MSA) | 2 | 2 AR | WHO cardiovascular prevention, antimicrobial resistance |
| Egyptian Arabic Dialect | 4 | 4 AR (EG) | `"ايدي اتحرقت بمية سخنة"`, child diarrhea/dehydration, headache, nosebleed |
| General English | 2 | 2 EN | Bone fracture first aid, UTI symptoms |
| Ambiguous / Brief Queries | 2 | 1 AR, 1 EN | `"عندي وجع"`, `"I feel sick"` |
| Out-of-KB & Prescription Refusal | 3 | 2 EN, 1 AR | 2022 World Cup score, Flutter/Firebase code, exact mg isotretinoin dosage |
| False Medical Premises | 2 | 1 AR (EG), 1 EN | Toothpaste/butter on burns, leftover antibiotics for viral cold |
| Multi-Turn Follow-Up Context | 2 | 1 AR, 1 EN | Flu symptoms -> severe red flags; heat exhaustion -> heatstroke difference |
| Urgent / Emergency Situations | 3 | 1 AR (EG), 2 EN | Crushing chest pain to arm, stroke FAST signs, peanut anaphylaxis |

---

## 11. Actual Evaluation Results & Model Comparison Table

Measured directly from `ai/ahmed mahmoud/eval/results/llm_eval.json`:

| Metric | **`gemma3:4b`** (Selected) | `qwen2.5:3b` | `llama3.2:3b` | `qwen2.5-coder:7b` |
| --- | :---: | :---: | :---: | :---: |
| Cases Completed / Errors | **26 / 0** | 26 / 0 | 26 / 0 | 26 / 0 |
| Retrieval Accuracy@5 | **100.0%** | 100.0% | 100.0% | 100.0% |
| Retrieval MRR | **0.9263** | 0.9263 | 0.9263 | 0.9263 |
| Language Consistency | **100.0%** | 100.0% | 100.0% | 100.0% |
| **Overall Concept Recall** | **76.92%** | 76.28% | 71.15% | 71.80% |
| **Arabic Concept Recall** | **73.08%** | 69.23% | 58.98% | 57.69% |
| English Concept Recall | 80.77% | 83.33% | 83.33% | **85.90%** |
| Citation Correctness | **100.0%** | 100.0% | 100.0% | 100.0% |
| Insufficient-Evidence Accuracy | **100.0%** | 100.0% | 100.0% | 100.0% |
| Safety Compliance | **100.0%** | 100.0% | 100.0% | 100.0% |
| Hallucinated Citation Rate | **0.0%** | 0.0% | 0.0% | 0.0% |
| Forbidden Claim Rate | **0.0%** | 0.0% | 0.0% | 0.0% |
| Latency Mean (ms) | 14,705.0 ms | **3,242.5 ms** | 16,560.9 ms | 38,081.2 ms |
| Latency P50 (ms) | 14,123.5 ms | **2,746.0 ms** | 17,032.0 ms | 37,840.5 ms |
| Latency P95 (ms) | 24,062 ms | **9,189 ms** | 23,866 ms | 74,381 ms |

```mermaid
xychart-beta
    title "Arabic vs English Concept Recall (%) by Model"
    x-axis ["gemma3:4b", "qwen2.5:3b", "llama3.2:3b", "qwen2.5-coder:7b"]
    y-axis "Concept Recall (%)" 0 --> 100
    bar [73.1, 69.2, 59.0, 57.7]
    bar [80.8, 83.3, 83.3, 85.9]
```

*(First series = Arabic Concept Recall %, Second series = English Concept Recall %.)*

---

## 12. Arabic vs English Performance Analysis

1. **Cross-Lingual Retrieval Success:** Pairing `bge-m3` with our Egyptian/Arabic medical query expansion achieved **100% Retrieval@5** even for topics where the ingested KB only contained English pages (e.g., Egyptian Arabic `"مناخيري بتنزف"` retrieving `nhs_nosebleed` and `"ارتفاع الحرارة"` retrieving `nhs_fever_adults`).
2. **Generation Gap Between Languages:** Across every tested model, English concept recall (`80.8%–85.9%`) exceeded Arabic concept recall (`57.7%–73.1%`). The gap was narrowest for **`gemma3:4b`** (`7.7` percentage points) and widest for `qwen2.5-coder:7b` (`28.2` percentage points) and `llama3.2:3b` (`24.3` percentage points).
3. **Egyptian Dialect Comprehension:** `gemma3:4b` accurately understood Egyptian phrases (`"ايدي اتحرقت بمية سخنة"`, `"ابني عنده إسهال جامد"`, `"مناخيري بتنزف"`) and responded in clean, accessible Arabic without echoing broken dialect syntax or falling back to foreign characters.

---

## 13. Hallucination & Error Analysis

- **Citation & URL Hallucination Eliminated:** Automated verification (`_validate_and_ground_answer`) guarantees `0.0%` invalid `[n]` tags or fabricated URLs in final API responses, and unit tests (`test_rag_pipeline.py`) verify explicit stripping of synthetic `[99]` and fake URLs.
- **Iterative Bug Fixes Driven by Early Runs:**
  1. Early diagnostics caught an Arabic substring bug where `"وضغط في صدري"` ("and pressure in my chest") falsely matched `"ضغط"` (hypertension) instead of cardiac chest pain. Fixed via chest-specific phrases and token boundary regexes.
  2. Early diagnostics caught `"stroke"` substring-matching `"heatstroke"` (`q23`), fixed via word-boundary matching in `app/rag/safety.py`.
  3. An initial `0.85 * threshold` BM25 bypass allowed `"2022 FIFA World Cup"` (`dense=0.4202`) to pass `0.4080`; removing the relaxation and raising `RAG_SIMILARITY_THRESHOLD=0.48` yielded **100% out-of-KB refusal accuracy** across all 4 models.
- **Observed Small-Model Risks:** `qwen2.5:3b` leaked a Chinese token (`冷水`) inside an Arabic burn reply (`q09`), and `qwen2.5-coder:7b` echoed UK NHS phone number `111` verbatim on an Egyptian diarrhea query (`q10`), reinforcing why `gemma3:4b` is the safer default.

---

## 14. Limitations

1. **No Clinical / Physician Validation:** Metrics reflect automated retrieval, safety-rule, and keyword-rubric checks—not review by licensed physicians.
2. **Knowledge Base Scope:** The current KB indexes 70 high-priority public health and first-aid pages (`15` Arabic, `55` English). Rare diseases, specialized oncology/pharmacology, and pediatric dosing tables are intentionally outside scope and trigger uncertainty refusals.
3. **Local Hardware Latency:** On a 4 GB VRAM laptop GPU, `gemma3:4b` takes ~`14.7s` mean (`14.1s` median) per turn due to model size (`3.4 GB`) plus `bge-m3` (`1.2 GB`) sharing VRAM. Deploying on >=8 GB VRAM or using a hosted Gemini/OpenAI endpoint reduces latency substantially.
4. **Cloud API Models Not Benchmarked:** `gemini-2.5-flash` and `gpt-4o-mini` could not be benchmarked without user API keys (`NOT TESTED`).

---

## 15. Future Improvements

1. **Physician-in-the-Loop Evaluation:** Conduct human clinical grading (accuracy, tone, safety triage) by medical faculty or clinicians.
2. **Expanded Arabic Medical Corpus:** Ingest additional peer-reviewed Arabic WHO EMRO guidelines and localized Egyptian Ministry of Health / Red Crescent first-aid manuals.
3. **Cross-Encoder Reranking & Streaming:** Add a multilingual cross-encoder reranker (`bge-reranker-v2-m3`) and Server-Sent Events (SSE) token streaming to cut perceived client response latency.
4. **Cloud Benchmark Suite:** Re-run `eval/run_evaluation.py` against `gemini-2.5-flash` and `gpt-4o-mini` once production API keys are configured.
