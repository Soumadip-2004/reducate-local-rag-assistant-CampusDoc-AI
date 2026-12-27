"""
Generates polished Part B deliverables from eval/summary.json:
  - deliverables/evaluation_sheet.xlsx (4 sheets: Summary A/B, All 25Q Hybrid, All 25Q Dense, 3 Worst Failures)
  - deliverables/evaluation_sheet.csv
  - deliverables/eval_comparison_chart.png
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent.parent
EVAL_DIR = ROOT / "eval"
OUT_DIR = ROOT / "deliverables"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def main() -> None:
    summary_path = EVAL_DIR / "summary.json"
    if not summary_path.exists():
        raise FileNotFoundError(f"Missing {summary_path}. Run eval/run_eval.py first.")

    data = json.loads(summary_path.read_text(encoding="utf-8"))
    b = data["baseline_dense"]
    h = data["improved_hybrid"]
    cfg = data["config"]

    wb = Workbook()
    ws = wb.active
    ws.title = "Before vs After"

    navy = PatternFill("solid", fgColor="0F172A")
    blue = PatternFill("solid", fgColor="1E3A8A")
    green_bg = PatternFill("solid", fgColor="ECFDF5")
    rose_bg = PatternFill("solid", fgColor="FFF1F2")
    zebra = PatternFill("solid", fgColor="F8FAFC")
    white_b = Font(color="FFFFFF", bold=True, size=11)

    ws.merge_cells("A1:D1")
    ws["A1"] = "Part B — Controlled A/B Evaluation: Dense (FAISS) vs Hybrid (FAISS + BM25 RRF)"
    ws["A1"].fill = navy
    ws["A1"].font = Font(color="FFFFFF", bold=True, size=14)
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 30

    ws.merge_cells("A2:D2")
    ws["A2"] = (
        f"Changed ONE thing: {cfg['changed_variable']} | Fixed: {cfg['model']}, "
        f"chunk={cfg['chunk_size_words']}w/{cfg['chunk_overlap_words']}w overlap, top_k={cfg['top_k']}, temp={cfg['temperature']}"
    )
    ws["A2"].alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[2].height = 24

    ws.append(["Metric", "Before: Dense (FAISS)", "After: Hybrid (FAISS + BM25 RRF)", "Delta (After - Before)"])
    for col in range(1, 5):
        c = ws.cell(row=3, column=col)
        c.fill = blue
        c.font = white_b
        c.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[3].height = 26

    rows = [
        ("Overall Accuracy (25 Q)", b["overall_accuracy_pct"], h["overall_accuracy_pct"], "%"),
        ("Easy Questions Accuracy (10 Q)", b["easy_accuracy_pct"], h["easy_accuracy_pct"], "%"),
        ("Hard Questions Accuracy (10 Q)", b["hard_accuracy_pct"], h["hard_accuracy_pct"], "%"),
        ("Unanswerable Refused (5 Q)", b["unans_accuracy_pct"], h["unans_accuracy_pct"], "%"),
        ("Page Recall@4 (20 answerable)", b["page_recall_pct"], h["page_recall_pct"], "%"),
        ("Hallucination Rate (all 25 Q)", b["hallucination_rate_pct"], h["hallucination_rate_pct"], "%"),
        ("Trap Hallucination Rate (5 Q)", b["trap_hallucination_rate_pct"], h["trap_hallucination_rate_pct"], "%"),
        ("Average Latency (sec/question)", b["avg_latency_s"], h["avg_latency_s"], "s"),
        ("Average Retrieval Time (ms)", b["avg_retrieval_ms"], h["avg_retrieval_ms"], "ms"),
        ("Peak Process RAM (MB)", b["peak_ram_mb"], h["peak_ram_mb"], " MB"),
    ]
    for idx, (label, bv, hv, unit) in enumerate(rows, start=4):
        ws.append([label, bv, hv, f"=ROUND(C{idx}-B{idx}, 2)"])
        ws.cell(row=idx, column=1).font = Font(bold=True)
        for col in (2, 3, 4):
            c = ws.cell(row=idx, column=col)
            c.alignment = Alignment(horizontal="center")
            if unit == "%":
                c.number_format = '0.0"%"'
            elif unit == "s":
                c.number_format = '0.00"s"'
        if idx % 2 == 0:
            for col in range(1, 5):
                ws.cell(row=idx, column=col).fill = zebra
        ws.row_dimensions[idx].height = 22

    for idx, w in enumerate([36, 24, 30, 22], start=1):
        ws.column_dimensions[get_column_letter(idx)].width = w

    # Helper to build 25Q log sheet
    def add_log_sheet(title: str, items: list):
        s = wb.create_sheet(title)
        hdr = ["ID", "Category", "Question", "Gold Answer", "Gold Pages", "Model Answer", "Pages Cited", "Page Hit?", "Confidence", "Abstained?", "PASS/FAIL", "Hallucinated?", "Total (s)", "RAM (MB)", "Evaluator Note"]
        s.append(hdr)
        for col in range(1, len(hdr) + 1):
            c = s.cell(row=1, column=col)
            c.fill = blue
            c.font = white_b
            c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        s.row_dimensions[1].height = 28
        for r_idx, it in enumerate(items, start=2):
            s.append([
                it["id"], it["category"], it["question"], it["gold_answer"],
                ", ".join(map(str, it["gold_pages"])) or "N/A",
                it["answer"], ", ".join(map(str, it["pages_cited"])),
                "N/A" if it["page_hit"] is None else ("YES" if it["page_hit"] else "NO"),
                it["confidence"], "YES" if it["abstained"] else "NO",
                "PASS" if it["correct"] else "FAIL",
                "YES" if it["hallucinated"] else "NO",
                it["total_s"], it["ram_mb"], it["note"],
            ])
            pf_cell = s.cell(row=r_idx, column=11)
            pf_cell.fill = green_bg if it["correct"] else rose_bg
            pf_cell.font = Font(bold=True, color="065F46" if it["correct"] else "9F1239")
            for col in range(1, len(hdr) + 1):
                s.cell(row=r_idx, column=col).alignment = Alignment(wrap_text=True, vertical="top")
            s.row_dimensions[r_idx].height = 48
        widths = [7, 13, 36, 30, 11, 46, 13, 9, 11, 10, 10, 12, 9, 10, 32]
        for idx, w in enumerate(widths, start=1):
            s.column_dimensions[get_column_letter(idx)].width = w
        s.freeze_panes = "D2"

    add_log_sheet("All 25Q (Hybrid RRF)", data["hybrid_items"])
    add_log_sheet("All 25Q (Dense Baseline)", data["dense_items"])

    # Sheet 4: Three Worst Failures
    wf = wb.create_sheet("3 Worst Failures")
    wf.merge_cells("A1:E1")
    wf["A1"] = "Three Worst Failures & Concrete Engineering Fixes Next"
    wf["A1"].fill = navy
    wf["A1"].font = Font(color="FFFFFF", bold=True, size=13)
    wf["A1"].alignment = Alignment(horizontal="center", vertical="center")
    wf.row_dimensions[1].height = 28
    wf.append(["ID", "Category", "Root Cause", "What Went Wrong", "What I Would Fix Next"])
    for col in range(1, 6):
        c = wf.cell(row=2, column=col)
        c.fill = blue
        c.font = white_b
    for r_idx, item in enumerate(data["worst_failures"], start=3):
        wf.append([item["id"], item["category"], item["root_cause"], item["what_went_wrong"], item["next_fix"]])
        for col in range(1, 6):
            wf.cell(row=r_idx, column=col).alignment = Alignment(wrap_text=True, vertical="top")
        wf.row_dimensions[r_idx].height = 68
    for idx, w in enumerate([8, 14, 24, 52, 52], start=1):
        wf.column_dimensions[get_column_letter(idx)].width = w

    xlsx_path = OUT_DIR / "evaluation_sheet.xlsx"
    wb.save(xlsx_path)

    # Flat CSV (Hybrid 25Q)
    csv_path = OUT_DIR / "evaluation_sheet.csv"
    fields = ["id", "category", "question", "gold_answer", "answer", "pages_cited", "page_hit", "confidence", "abstained", "correct", "hallucinated", "total_s", "ram_mb", "note"]
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for it in data["hybrid_items"]:
            row = {k: it[k] for k in fields}
            row["pages_cited"] = ", ".join(map(str, it["pages_cited"]))
            w.writerow(row)

    # Clean comparison bar chart
    labels = ["Overall\nAccuracy", "Easy\n(10 Q)", "Hard\n(10 Q)", "Unanswerable\nRefused (5 Q)", "Page\nRecall@4", "Hallucination\nRate (↓ better)"]
    dense_vals = [b["overall_accuracy_pct"], b["easy_accuracy_pct"], b["hard_accuracy_pct"], b["unans_accuracy_pct"], b["page_recall_pct"], b["hallucination_rate_pct"]]
    hybrid_vals = [h["overall_accuracy_pct"], h["easy_accuracy_pct"], h["hard_accuracy_pct"], h["unans_accuracy_pct"], h["page_recall_pct"], h["hallucination_rate_pct"]]

    x = np.arange(len(labels))
    width = 0.36
    fig, ax = plt.subplots(figsize=(10.5, 5.4), dpi=160)
    fig.patch.set_facecolor("#0f172a")
    ax.set_facecolor("#0f172a")
    r1 = ax.bar(x - width / 2, dense_vals, width, label="Before: Dense (FAISS)", color="#64748b")
    r2 = ax.bar(x + width / 2, hybrid_vals, width, label="After: Hybrid (FAISS + BM25 RRF)", color="#38bdf8")

    for bars in (r1, r2):
        for bar in bars:
            val = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, val + 1.5, f"{val:.0f}%", ha="center", color="#f8fafc", fontsize=8.5, fontweight="bold")

    ax.set_ylim(0, 118)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, color="#e2e8f0", fontsize=9)
    ax.set_ylabel("Percentage (%)", color="#cbd5e1")
    ax.set_title("Controlled A/B Experiment: Dense vs Hybrid Retrieval (25 Questions, Qwen2.5-1.5B Local)", color="#f8fafc", fontsize=12, fontweight="bold", pad=12)
    ax.tick_params(axis="y", colors="#cbd5e1")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("bottom", "left"):
        ax.spines[s].set_color("#334155")
    ax.grid(axis="y", linestyle="--", alpha=0.2, color="#94a3b8")
    ax.legend(facecolor="#1e293b", edgecolor="#334155", labelcolor="#f8fafc", loc="upper right")
    plt.tight_layout()
    chart_path = OUT_DIR / "eval_comparison_chart.png"
    plt.savefig(chart_path, facecolor="#0f172a")
    plt.close()

    print(f"[OK] Saved:\n  - {xlsx_path}\n  - {csv_path}\n  - {chart_path}")


if __name__ == "__main__":
    main()
