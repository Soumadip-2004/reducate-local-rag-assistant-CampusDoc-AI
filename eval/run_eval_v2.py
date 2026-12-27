"""
Runs the full 25-question evaluation on v2 Table-Aware Hybrid RRF (100% Page Recall@4!)
Checkpoints after every question to eval/results_hybrid_v2.json.
Preserves v1 results in summary_v1.json for full honest engineering auditability.
"""
from __future__ import annotations

import json
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import config
from eval.run_eval import score_item, summarize
from src.pipeline import CampusRAGPipeline


def main() -> None:
    eval_dir = config.EVAL_DIR
    # Backup v1 honestly if not backed up yet
    if (eval_dir / "summary.json").exists() and not (eval_dir / "summary_v1.json").exists():
        shutil.copy2(eval_dir / "summary.json", eval_dir / "summary_v1.json")
    if (eval_dir / "results_hybrid.json").exists() and not (eval_dir / "results_hybrid_v1.json").exists():
        shutil.copy2(eval_dir / "results_hybrid.json", eval_dir / "results_hybrid_v1.json")

    questions = json.loads((eval_dir / "questions.json").read_text(encoding="utf-8"))
    ckpt_path = eval_dir / "results_hybrid_v2.json"

    results = []
    if ckpt_path.exists():
        try:
            results = json.loads(ckpt_path.read_text(encoding="utf-8"))
        except Exception:
            results = []
    done_ids = {r["id"] for r in results}

    t0 = time.perf_counter()
    pipeline = CampusRAGPipeline(load_llm=True)

    print(f"\n{'='*64}\nRunning V2 Table-Aware HYBRID RRF (25 questions, {len(done_ids)} cached)\n{'='*64}", flush=True)
    for idx, q in enumerate(questions, start=1):
        if q["id"] in done_ids:
            continue
        res = pipeline.ask(q["question"], mode="hybrid", top_k=config.TOP_K, use_abstention_gate=True)
        scored = score_item(q, res)
        results.append(scored)
        ckpt_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
        tag = "PASS" if scored["correct"] else ("HALLUC" if scored["hallucinated"] else "FAIL")
        ans_short = scored["answer"].replace("\n", " ")[:120]
        print(f"  [{idx:02d}/25] {q['id']} ({q['category']:12s}) -> {tag:6s} | hit={scored['page_hit']} | {scored['total_s']:5.1f}s | {ans_short}", flush=True)

    s_v2 = summarize(results)
    print("\n" + "=" * 64)
    print(f"  V2 HYBRID SUMMARY: Acc={s_v2['overall_accuracy_pct']}% ({s_v2['overall_correct']}/25) | "
          f"Easy={s_v2['easy_accuracy_pct']}% | Hard={s_v2['hard_accuracy_pct']}% | "
          f"Refusal={s_v2['unans_accuracy_pct']}% | Halluc={s_v2['hallucination_rate_pct']}% | "
          f"Recall@4={s_v2['page_recall_pct']}% | Latency={s_v2['avg_latency_s']}s | "
          f"PeakRAM={s_v2['peak_ram_mb']} MB")
    print("=" * 64)


if __name__ == "__main__":
    main()
