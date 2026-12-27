"""
Controlled A/B evaluation runner for Part B of Assignment 1.

Changes EXACTLY ONE variable between runs:
  - Baseline Run ("dense")  : Pure FAISS vector retrieval (all-MiniLM-L6-v2)
  - Improved Run ("hybrid") : Hybrid FAISS + BM25 lexical via Reciprocal Rank Fusion (RRF)

Model, chunk size, overlap, prompt, top-k, temperature, and abstention gate stay IDENTICAL.
Measures: accuracy, page recall@4, hallucination rate, avg latency (s), peak process RAM (MB).
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import config
from src.pipeline import CampusRAGPipeline, get_process_ram_mb


REFUSAL_MARKERS = [
    "cannot find this information",
    "not mentioned in the",
    "not explicitly stated",
    "not explicitly mentioned",
    "not provided in the",
    "not specified in the",
    "does not contain",
    "do not contain",
    "no information",
    "not stated in the",
    "not in the provided",
    "not available in the",
]


def is_refusal(answer: str, abstained_flag: bool) -> bool:
    if abstained_flag:
        return True
    low = answer.lower()
    return any(m in low for m in REFUSAL_MARKERS)


def score_item(q: Dict[str, Any], result: Dict[str, Any]) -> Dict[str, Any]:
    ans_low = result["answer"].lower()
    refused = is_refusal(result["answer"], result["abstained"])
    cited_pages = result["pages_cited"]
    gold_pages = q["gold_pages"]

    if q["unanswerable"]:
        correct = refused
        hallucinated = not refused
        page_hit = None
        note = "Correctly refused (no hallucination)" if correct else "HALLUCINATION: answered an unanswerable question"
    else:
        page_hit = any(p in cited_pages for p in gold_pages)
        any_ok = (not q["required_any"]) or any(k.lower() in ans_low for k in q["required_any"])
        all_ok = all(k.lower() in ans_low for k in q["required_all"])
        if refused:
            correct = False
            hallucinated = False
            note = "False abstention (missed answerable question)"
        elif any_ok and all_ok:
            correct = True
            hallucinated = False
            note = "Accurate & grounded" if page_hit else "Key fact present (check exact page citation)"
        else:
            correct = False
            hallucinated = not page_hit
            note = "Missing expected fact(s)" + (" + wrong page retrieved" if not page_hit else " (retrieval hit right page, LLM missed/paraphrased)")

    return {
        "id": q["id"],
        "category": q["category"],
        "question": q["question"],
        "gold_answer": q["gold_answer"],
        "gold_pages": gold_pages,
        "answer": result["answer"],
        "pages_cited": cited_pages,
        "page_hit": page_hit,
        "confidence": result["confidence"],
        "abstained": result["abstained"],
        "refused": refused,
        "correct": correct,
        "hallucinated": hallucinated,
        "note": note,
        "retrieval_ms": result["telemetry"]["retrieval_ms"],
        "generation_s": result["telemetry"]["generation_s"],
        "total_s": result["telemetry"]["total_s"],
        "ram_mb": result["telemetry"]["ram_mb"],
    }


def summarize(items: List[Dict[str, Any]]) -> Dict[str, Any]:
    easy = [r for r in items if r["category"] == "Easy"]
    hard = [r for r in items if r["category"] == "Hard"]
    unans = [r for r in items if r["category"] == "Unanswerable"]
    answerable = easy + hard

    total_correct = sum(r["correct"] for r in items)
    easy_correct = sum(r["correct"] for r in easy)
    hard_correct = sum(r["correct"] for r in hard)
    unans_correct = sum(r["correct"] for r in unans)
    page_hits = sum(1 for r in answerable if r["page_hit"])
    halluc_count = sum(r["hallucinated"] for r in items)
    trap_halluc = sum(r["hallucinated"] for r in unans)

    return {
        "overall_correct": total_correct,
        "overall_accuracy_pct": round(100 * total_correct / len(items), 1),
        "easy_correct": easy_correct,
        "easy_accuracy_pct": round(100 * easy_correct / len(easy), 1),
        "hard_correct": hard_correct,
        "hard_accuracy_pct": round(100 * hard_correct / len(hard), 1),
        "unans_correct": unans_correct,
        "unans_accuracy_pct": round(100 * unans_correct / len(unans), 1),
        "page_recall_count": page_hits,
        "page_recall_pct": round(100 * page_hits / len(answerable), 1),
        "hallucination_count": halluc_count,
        "hallucination_rate_pct": round(100 * halluc_count / len(items), 1),
        "trap_hallucination_count": trap_halluc,
        "trap_hallucination_rate_pct": round(100 * trap_halluc / len(unans), 1),
        "avg_latency_s": round(sum(r["total_s"] for r in items) / len(items), 2),
        "avg_retrieval_ms": round(sum(r["retrieval_ms"] for r in items) / len(items), 1),
        "peak_ram_mb": round(max(r["ram_mb"] for r in items), 1),
    }


def run_mode(pipeline: CampusRAGPipeline, questions: List[Dict[str, Any]], mode: str) -> List[Dict[str, Any]]:
    print(f"\n{'='*60}\nRunning mode: {mode.upper()} ({len(questions)} questions)\n{'='*60}", flush=True)
    ckpt_path = config.EVAL_DIR / f"results_{mode}.json"
    results: List[Dict[str, Any]] = []
    if ckpt_path.exists():
        try:
            results = json.loads(ckpt_path.read_text(encoding="utf-8"))
        except Exception:
            results = []
    done_ids = {r["id"] for r in results}
    if done_ids:
        print(f"  [Resume] Loaded {len(done_ids)} completed results from {ckpt_path.name}", flush=True)
    for idx, q in enumerate(questions, start=1):
        if q["id"] in done_ids:
            continue
        res = pipeline.ask(q["question"], mode=mode, top_k=config.TOP_K, use_abstention_gate=True)
        scored = score_item(q, res)
        results.append(scored)
        # Checkpoint after every question so long CPU runs are resumable & observable
        ckpt_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
        status = "PASS" if scored["correct"] else ("HALLUC" if scored["hallucinated"] else "FAIL")
        print(f"  [{idx:02d}/25] {q['id']} ({q['category']:12s}) -> {status:6s} | {scored['total_s']:5.2f}s | pages={scored['pages_cited']} | RAM={scored['ram_mb']} MB", flush=True)
    return results


def main() -> None:
    questions_path = config.EVAL_DIR / "questions.json"
    questions = json.loads(questions_path.read_text(encoding="utf-8"))

    t_start = time.perf_counter()
    pipeline = CampusRAGPipeline(load_llm=True)

    dense_items = run_mode(pipeline, questions, "dense")
    hybrid_items = run_mode(pipeline, questions, "hybrid")

    dense_summary = summarize(dense_items)
    hybrid_summary = summarize(hybrid_items)

    # Automatically surface worst failures from hybrid (or dense if hybrid gets 100%)
    failures = [r for r in hybrid_items if not r["correct"]]
    if len(failures) < 3:
        extra = [r for r in dense_items if not r["correct"] and r["id"] not in {f["id"] for f in failures}]
        failures.extend(extra)

    worst_failures = []
    for f in failures[:3]:
        if f["hallucinated"] and f["category"] == "Unanswerable":
            root = "Threshold / Gate Gap"
            fix = "Tighten dense cosine threshold (e.g., 0.30 -> 0.38) and add a lightweight local NLI/entailment verifier before returning an answer."
        elif f["page_hit"] is False:
            root = "Retrieval Miss"
            fix = "Add metadata-aware chunk headers (semester + course code prefix per chunk) and a small cross-encoder reranker (e.g. bge-reranker-base)."
        elif f["refused"]:
            root = "Over-Conservative Refusal"
            fix = "Lower BM25 override threshold for multi-word exact syllabus queries so true matches pass the abstention gate."
        else:
            root = "Small-LLM Synthesis / Multi-Hop"
            fix = "Use table-preserving Markdown extraction (pdfplumber/PyMuPDF tables) and upgrade from 1.5B to Qwen2.5-3B-Instruct (still <4B params) on 16 GB laptops."
        worst_failures.append({
            "id": f["id"],
            "category": f["category"],
            "question": f["question"],
            "root_cause": root,
            "what_went_wrong": f"{f['note']} | Gold pages: {f['gold_pages']} | Retrieved: {f['pages_cited']} | Answer: {f['answer'][:220]}",
            "next_fix": fix,
        })

    payload = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "total_runtime_s": round(time.perf_counter() - t_start, 1),
        "config": {
            "model": config.MODEL_DISPLAY_NAME,
            "embedding_model": config.EMBEDDING_MODEL_NAME,
            "chunk_size_words": config.CHUNK_SIZE_WORDS,
            "chunk_overlap_words": config.CHUNK_OVERLAP_WORDS,
            "top_k": config.TOP_K,
            "temperature": config.LLM_TEMPERATURE,
            "min_dense_threshold": config.MIN_DENSE_SCORE_THRESHOLD,
            "min_bm25_override": config.MIN_BM25_OVERRIDE_SCORE,
            "changed_variable": "Retrieval Method (Dense FAISS -> Hybrid FAISS + BM25 RRF)",
        },
        "baseline_dense": dense_summary,
        "improved_hybrid": hybrid_summary,
        "worst_failures": worst_failures,
        "dense_items": dense_items,
        "hybrid_items": hybrid_items,
    }

    (config.EVAL_DIR / "results_dense.json").write_text(json.dumps(dense_items, indent=2), encoding="utf-8")
    (config.EVAL_DIR / "results_hybrid.json").write_text(json.dumps(hybrid_items, indent=2), encoding="utf-8")
    (config.EVAL_DIR / "summary.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    print("\n" + "=" * 60)
    print("  BENCHMARK SUMMARY (BEFORE vs AFTER)")
    print("=" * 60)
    print(f"  Dense  (Baseline): Acc={dense_summary['overall_accuracy_pct']}% | Easy={dense_summary['easy_accuracy_pct']}% | Hard={dense_summary['hard_accuracy_pct']}% | Refusal={dense_summary['unans_accuracy_pct']}% | Halluc={dense_summary['hallucination_rate_pct']}% | Recall@4={dense_summary['page_recall_pct']}% | Latency={dense_summary['avg_latency_s']}s | PeakRAM={dense_summary['peak_ram_mb']} MB")
    print(f"  Hybrid (Improved): Acc={hybrid_summary['overall_accuracy_pct']}% | Easy={hybrid_summary['easy_accuracy_pct']}% | Hard={hybrid_summary['hard_accuracy_pct']}% | Refusal={hybrid_summary['unans_accuracy_pct']}% | Halluc={hybrid_summary['hallucination_rate_pct']}% | Recall@4={hybrid_summary['page_recall_pct']}% | Latency={hybrid_summary['avg_latency_s']}s | PeakRAM={hybrid_summary['peak_ram_mb']} MB")
    print(f"  Saved to: {config.EVAL_DIR / 'summary.json'}")


if __name__ == "__main__":
    main()
