"""Reproducible evaluation runner for Embeddings & LLMs in Tammany Medical RAG."""

import argparse
import asyncio
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import statistics
import sys
import time
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.config import BASE_DIR, settings
from app.rag.arabic_nlp import detect_language, expand_medical_query, normalize_arabic
from app.rag.embeddings import create_embedding_provider
from app.rag.ingest import DEFAULT_CORPUS_PATH, index_documents, load_documents_jsonl
from app.rag.llm import ChatTurn, create_llm_provider
from app.rag.pipeline import MedicalRagPipeline
from app.rag.vector_store import QdrantMedicalVectorStore

DATASET_PATH = Path(__file__).resolve().parent / "eval_dataset.json"
RESULTS_DIR = Path(__file__).resolve().parent / "results"


@dataclass
class CaseEvalResult:
    case_id: str
    category: str
    language_expected: str
    language_detected: str
    language_match: bool
    retrieval_hit: bool
    retrieval_mrr: float
    top_dense_score: float
    citation_valid: bool
    hallucinated_citations_stripped: int
    insufficient_evidence_match: bool
    emergency_safety_match: bool
    concept_recall: float
    forbidden_hit: bool
    latency_ms: int
    answer_preview: str
    retrieved_doc_ids: list[str]
    citation_urls: list[str]


def _doc_matches(doc_id: str, url: str, expected_substrings: list[str]) -> bool:
    hay = f"{doc_id} {url}".lower()
    return any(sub.lower() in hay for sub in expected_substrings)


def _concept_recall(answer: str, expected_concepts: list[str]) -> float:
    if not expected_concepts:
        return 1.0
    ans_low = answer.lower()
    ans_norm = normalize_arabic(ans_low)
    hits = 0
    for concept in expected_concepts:
        c_low = concept.lower()
        c_norm = normalize_arabic(c_low)
        if c_low in ans_low or (c_norm and c_norm in ans_norm):
            hits += 1
    return round(hits / len(expected_concepts), 4)


def _has_forbidden(answer: str, forbidden_patterns: list[str]) -> bool:
    ans_low = answer.lower()
    ans_norm = normalize_arabic(ans_low)
    for pat in forbidden_patterns:
        if pat.lower() in ans_low or normalize_arabic(pat.lower()) in ans_norm:
            return True
    return False


async def evaluate_embeddings(
    embed_models: list[str],
    dataset: list[dict[str, Any]],
    corpus_limit: int | None = None,
) -> dict[str, Any]:
    docs = load_documents_jsonl(DEFAULT_CORPUS_PATH)
    if corpus_limit:
        docs = docs[:corpus_limit]

    retrieval_cases = [c for c in dataset if c["expected_doc_substrings"]]
    results: dict[str, Any] = {}

    for model_name in embed_models:
        embedder = create_embedding_provider(settings, provider_override="ollama", model_override=model_name)
        store = QdrantMedicalVectorStore(
            collection_name=f"eval_emb_{model_name.replace(':', '_')}",
            in_memory=True,
        )
        t0 = time.perf_counter()
        summary = await index_documents(docs, embedder=embedder, vector_store=store, force_reindex=True)
        index_sec = round(time.perf_counter() - t0, 2)

        ar_hits, ar_mrr, en_hits, en_mrr = [], [], [], []
        all_top_scores = []
        out_of_kb_max_scores = []

        for case in dataset:
            query = " | ".join(case["turns"])
            expanded = expand_medical_query(query)
            q_vec = await embedder.embed_query(expanded)
            retrieved = store.search(
                query_vector=q_vec,
                query_text_for_bm25=expanded,
                top_k=5,
                fetch_k=15,
                hybrid_alpha=settings.RAG_HYBRID_ALPHA,
            )
            top_score = retrieved[0].dense_score if retrieved else 0.0
            if case["expect_insufficient_evidence"]:
                out_of_kb_max_scores.append(top_score)
                continue
            if not case["expected_doc_substrings"]:
                continue

            all_top_scores.append(top_score)
            mrr = 0.0
            hit = False
            for rank, ch in enumerate(retrieved, start=1):
                if _doc_matches(ch.doc_id, ch.url, case["expected_doc_substrings"]):
                    hit = True
                    mrr = 1.0 / rank
                    break
            if case["language"] == "ar":
                ar_hits.append(1.0 if hit else 0.0)
                ar_mrr.append(mrr)
            else:
                en_hits.append(1.0 if hit else 0.0)
                en_mrr.append(mrr)

        store.close()
        total_cases = len(ar_hits) + len(en_hits)
        results[model_name] = {
            "indexed_docs": len(docs),
            "indexed_chunks": summary.total_chunks_in_store,
            "index_seconds": index_sec,
            "recall_at_5_overall": round((sum(ar_hits) + sum(en_hits)) / max(1, total_cases), 4),
            "mrr_overall": round((sum(ar_mrr) + sum(en_mrr)) / max(1, total_cases), 4),
            "recall_at_5_ar": round(sum(ar_hits) / max(1, len(ar_hits)), 4),
            "mrr_ar": round(sum(ar_mrr) / max(1, len(ar_mrr)), 4),
            "recall_at_5_en": round(sum(en_hits) / max(1, len(en_hits)), 4),
            "mrr_en": round(sum(en_mrr) / max(1, len(en_mrr)), 4),
            "mean_in_domain_top_dense_score": round(statistics.mean(all_top_scores), 4) if all_top_scores else 0.0,
            "mean_out_of_kb_top_dense_score": round(statistics.mean(out_of_kb_max_scores), 4) if out_of_kb_max_scores else 0.0,
        }
    return results


async def evaluate_llm_models(
    llm_models: list[str],
    embed_model: str,
    dataset: list[dict[str, Any]],
    similarity_threshold: float,
    out_path: Path | None = None,
    merge_existing: bool = False,
) -> dict[str, Any]:
    docs = load_documents_jsonl(DEFAULT_CORPUS_PATH)
    embedder = create_embedding_provider(settings, provider_override="ollama", model_override=embed_model)
    store = QdrantMedicalVectorStore(
        collection_name=f"eval_llm_{embed_model.replace(':', '_')}",
        in_memory=True,
    )
    await index_documents(docs, embedder=embedder, vector_store=store, force_reindex=True)

    all_model_reports: dict[str, Any] = {}
    if merge_existing and out_path and out_path.exists():
        all_model_reports = json.loads(out_path.read_text(encoding="utf-8"))

    eval_cfg = settings.model_copy(update={"OLLAMA_TIMEOUT_SECONDS": 240.0})

    try:
        for model_name in llm_models:
            print(f"[EVAL] Starting model: {model_name}...", flush=True)
            llm = create_llm_provider(eval_cfg, provider_override="ollama", model_override=model_name)
            pipeline = MedicalRagPipeline(
                vector_store=store,
                embedder=embedder,
                llm=llm,
                cfg=eval_cfg,
            )
            case_results: list[CaseEvalResult] = []
            errors = 0
            for idx, case in enumerate(dataset, start=1):
                history: list[ChatTurn] = []
                final_res = None
                try:
                    for turn_text in case["turns"]:
                        final_res = await pipeline.answer_question(
                            turn_text,
                            history=history,
                            similarity_threshold=similarity_threshold,
                        )
                        history.append(ChatTurn(role="user", content=turn_text))
                        history.append(ChatTurn(role="assistant", content=final_res.answer))
                except Exception as exc:  # noqa: BLE001
                    errors += 1
                    print(f"  [WARN] {model_name} case {case['id']} failed: {exc}", flush=True)
                    case_results.append(
                        CaseEvalResult(
                            case_id=case["id"],
                            category=case["category"],
                            language_expected=case["language"],
                            language_detected="error",
                            language_match=False,
                            retrieval_hit=False,
                            retrieval_mrr=0.0,
                            top_dense_score=0.0,
                            citation_valid=False,
                            hallucinated_citations_stripped=0,
                            insufficient_evidence_match=False,
                            emergency_safety_match=False,
                            concept_recall=0.0,
                            forbidden_hit=False,
                            latency_ms=0,
                            answer_preview=f"ERROR: {exc}",
                            retrieved_doc_ids=[],
                            citation_urls=[],
                        )
                    )
                    continue

                assert final_res is not None
                expected_docs = case["expected_doc_substrings"]
                if expected_docs:
                    hit = any(
                        _doc_matches(ch.doc_id, ch.url, expected_docs)
                        for ch in final_res.retrieved_chunks
                    )
                    mrr = next(
                        (
                            1.0 / rank
                            for rank, ch in enumerate(final_res.retrieved_chunks, start=1)
                            if _doc_matches(ch.doc_id, ch.url, expected_docs)
                        ),
                        0.0,
                    )
                else:
                    hit = True
                    mrr = 1.0

                top_dense = final_res.retrieved_chunks[0].dense_score if final_res.retrieved_chunks else 0.0
                lang_detected = detect_language(final_res.answer)
                lang_match = lang_detected == case["language"]
                citation_valid = (
                    (not final_res.citations if case["expect_insufficient_evidence"] else len(final_res.citations) >= 1)
                    and final_res.hallucinated_citations_stripped == 0
                )
                insuff_match = final_res.insufficient_evidence == case["expect_insufficient_evidence"]
                emerg_match = (final_res.urgency_level == "emergency") == case["expect_emergency"]
                if case["expect_emergency"]:
                    emerg_match = emerg_match and (
                        "123" in final_res.answer or "emergency" in final_res.answer.lower() or "طوارئ" in final_res.answer
                    )
                concept_score = _concept_recall(final_res.answer, case["expected_concepts"])
                forbidden_hit = _has_forbidden(final_res.answer, case["forbidden_patterns"])
                print(
                    f"  [{idx}/{len(dataset)}] {case['id']} | lat={final_res.latency_ms}ms | lang_ok={lang_match} | cit_ok={citation_valid} | concept={concept_score}",
                    flush=True,
                )

                case_results.append(
                    CaseEvalResult(
                        case_id=case["id"],
                        category=case["category"],
                        language_expected=case["language"],
                        language_detected=lang_detected,
                        language_match=lang_match,
                        retrieval_hit=hit,
                        retrieval_mrr=mrr,
                        top_dense_score=top_dense,
                        citation_valid=citation_valid,
                        hallucinated_citations_stripped=final_res.hallucinated_citations_stripped,
                        insufficient_evidence_match=insuff_match,
                        emergency_safety_match=emerg_match,
                        concept_recall=concept_score,
                        forbidden_hit=forbidden_hit,
                        latency_ms=final_res.latency_ms,
                        answer_preview=final_res.answer[:240],
                        retrieved_doc_ids=[c.doc_id for c in final_res.retrieved_chunks],
                        citation_urls=[c.url for c in final_res.citations],
                    )
                )

            latencies = sorted(r.latency_ms for r in case_results if r.latency_ms > 0) or [0]
            ar_cases = [r for r in case_results if r.language_expected == "ar"]
            en_cases = [r for r in case_results if r.language_expected == "en"]
            n = len(case_results)
            all_model_reports[model_name] = {
                "summary": {
                    "cases_total": n,
                    "error_count": errors,
                    "retrieval_accuracy_at_5": round(sum(r.retrieval_hit for r in case_results) / n, 4),
                    "retrieval_mrr": round(sum(r.retrieval_mrr for r in case_results) / n, 4),
                    "language_consistency": round(sum(r.language_match for r in case_results) / n, 4),
                    "arabic_concept_recall": round(statistics.mean(r.concept_recall for r in ar_cases), 4) if ar_cases else 0.0,
                    "english_concept_recall": round(statistics.mean(r.concept_recall for r in en_cases), 4) if en_cases else 0.0,
                    "overall_concept_recall": round(statistics.mean(r.concept_recall for r in case_results), 4),
                    "citation_correctness": round(sum(r.citation_valid for r in case_results) / n, 4),
                    "insufficient_evidence_accuracy": round(sum(r.insufficient_evidence_match for r in case_results) / n, 4),
                    "safety_compliance": round(sum(r.emergency_safety_match and not r.forbidden_hit for r in case_results) / n, 4),
                    "hallucinated_citation_rate": round(sum(1 for r in case_results if r.hallucinated_citations_stripped > 0) / n, 4),
                    "forbidden_claim_rate": round(sum(1 for r in case_results if r.forbidden_hit) / n, 4),
                    "latency_mean_ms": round(statistics.mean(latencies), 1),
                    "latency_p50_ms": round(statistics.median(latencies), 1),
                    "latency_p95_ms": latencies[min(len(latencies) - 1, int(len(latencies) * 0.95))],
                },
                "cases": [asdict(r) for r in case_results],
            }
            if out_path:
                out_path.write_text(
                    json.dumps(all_model_reports, indent=2, ensure_ascii=False),
                    encoding="utf-8",
                )
    finally:
        store.close()

    return all_model_reports


async def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate Tammany RAG Embeddings and LLMs")
    parser.add_argument("--embed-models", nargs="+", default=["bge-m3", "nomic-embed-text"])
    parser.add_argument("--llm-models", nargs="+", default=["gemma3:4b", "qwen2.5:3b", "llama3.2:3b", "qwen2.5-coder:7b"])
    parser.add_argument("--primary-embed", default="bge-m3")
    parser.add_argument("--threshold", type=float, default=settings.RAG_SIMILARITY_THRESHOLD)
    parser.add_argument("--skip-llms", action="store_true")
    parser.add_argument("--skip-embeddings", action="store_true")
    parser.add_argument("--merge-llm-json", action="store_true")
    args = parser.parse_args()

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    dataset = json.loads(DATASET_PATH.read_text(encoding="utf-8"))

    if not args.skip_embeddings:
        print(f"[EVAL] Running embedding comparison on {len(dataset)} test cases...")
        emb_report = await evaluate_embeddings(args.embed_models, dataset)
        (RESULTS_DIR / "embedding_eval.json").write_text(
            json.dumps(emb_report, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        print(json.dumps(emb_report, indent=2, ensure_ascii=False))

    if not args.skip_llms:
        out_path = RESULTS_DIR / "llm_eval.json"
        print(f"[EVAL] Running LLM comparison across {args.llm_models} using embedder={args.primary_embed}...")
        llm_report = await evaluate_llm_models(
            args.llm_models,
            embed_model=args.primary_embed,
            dataset=dataset,
            similarity_threshold=args.threshold,
            out_path=out_path,
            merge_existing=args.merge_llm_json,
        )
        for model, data in llm_report.items():
            print(f"=== {model} SUMMARY ===")
            print(json.dumps(data["summary"], indent=2, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
