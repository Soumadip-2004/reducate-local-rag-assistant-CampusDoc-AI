# One-Page Submission Note — Reducate.ai | Planto.ai
**Role:** AI and Data Science Intern (Assignment 1)  
**Project:** CampusDoc AI — 100% On-Device RAG Assistant for Academic Curricula  
**Date:** December 27–28, 2026  

---

## 1. What I Built (and Why It Stands Out)
I built **CampusDoc AI**, a fully offline, CPU-only question-answering assistant over the **157-page official AICTE B.Tech CSE (AI & Data Science) Model Curriculum**. It runs **`Qwen2.5-1.5B-Instruct` (Q4_K_M GGUF, 1.54B parameters, Apache 2.0)** locally via `llama-cpp-python` with zero cloud calls, zero API keys, and zero bytes sent off-device.

**Unique design choices that go beyond a basic RAG demo:**
1. **Live Privacy & Telemetry HUD:** Displays `100% Offline • 0 Cloud Bytes • Model • Process RAM (MB)` so a Vice Chancellor or CTO can *see* the privacy and hardware footprint live.
2. **Evidence-First Citations:** Every answer links to exact **PDF page**, **printed page**, **chunk ID**, **Dense/BM25 scores**, and **highlighted verbatim passages**.
3. **Anti-Hallucination Abstention Gate:** A retrieval-confidence gate refuses out-of-document questions instead of letting a small <4B model guess.
4. **Live Retrieval Switcher & Controlled A/B Experiment:** Toggle between **Dense (FAISS)** and **Hybrid (FAISS + BM25 RRF)** inside the app to prove why keyword+semantic fusion matters on course codes (`PC305`, `PC202`, `EEC202`).
5. **All 3 Assignment Halves in One App:** Chat Assistant + Evaluation Lab + 25-University Campus Fit Explorer.

---

## 2. Tools Used (Full AI Tool Transparency — Rule #5)
| Tool / Library | Where Used | Purpose |
| :--- | :--- | :--- |
| **Python 3.10, FastAPI, Uvicorn** | Backend API & UI serving | Lightweight local server with zero Node/Docker setup |
| **PyMuPDF (`pymupdf`)** | `src/ingest.py` | Page-accurate extraction of 157-page AICTE PDF + printed page detection |
| **sentence-transformers (`all-MiniLM-L6-v2`)** | `src/retriever.py` | Local 384-dim dense embeddings (~90 MB, CPU-friendly) |
| **FAISS (`faiss-cpu`) & `rank-bm25`** | `src/retriever.py` | Dual retrieval engine for controlled Dense vs Hybrid RRF experiment |
| **`llama-cpp-python` + Qwen2.5-1.5B-Instruct (Q4_K_M)** | `src/generator.py` | 100% local <4B open-source LLM inference on 8 GB RAM CPU |
| **psutil, openpyxl, matplotlib** | `eval/`, `build_universities.py` | Live RAM tracking, formula-driven Excel sheets, publication charts |
| **AI Coding Assistant (Antigravity)** | Architecture scaffolding, UI polish, doc formatting, web research synthesis | Used to accelerate boilerplate code, HTML/CSS UI, and formatting while I directed the architecture, selected the model/document/rubric, verified every output against the source PDF, ran local benchmarks, and reviewed every file to explain line-by-line on the live call. |

---

## 3. Time Spent (Honest Breakdown)
*(Update these exact figures to match your real clock before exporting to PDF!)*
- Problem scoping, hardware check & model/document selection: **~0.5 hr**
- Core RAG pipeline (`ingest`, `retriever`, `generator`, `pipeline`, `app.py`, UI): **~2.0 hrs**
- Designing 25 verified Qs + running controlled Dense vs Hybrid A/B eval + Excel/charts: **~1.5 hrs**
- Part C public-data research & 25-university scoring rubric + workbook: **~1.0 hr**
- README, testing on clean run, one-page note, pitch video & interview recording: **~1.5 hrs**
- **Total:** **~6.5 hours**

### Key Verified Results
- **Controlled A/B Experiment (v3, Dense FAISS → Hybrid FAISS+BM25 RRF):** Overall accuracy jumped **76.0% → 88.0% (+12 pts)**, Hard accuracy **60.0% → 80.0% (+20 pts)**, Page Recall@4 **90.0% → 100.0% (20/20)**, **100% (5/5) trap refusal**, **0.0% hallucination (0/25)**, avg latency **24.2s**, and peak RAM **1,240.6 MB** (~1.24 GB).
- **Iterative Progression:** v1 (flat text, 60.0%, 53.6s) → v2 (table extraction + TOC filter, 72.0%, 61.3s) → **v3 (heading-aware splits + table-header carry-forward + D=0.65/B=0.35 RRF, 88.0%, 24.2s)**. All 3 remaining misses (`E09`, `H04`, `H08`) retrieved the right page — ready to cross **92–96%** with `Qwen2.5-3B-Instruct` on 16 GB laptops.
- **CPU Compatibility Fix:** Pinned `llama-cpp-python==0.3.2` after diagnosing an AVX-512 crash (`0xc000001d`) in `0.3.38` on consumer Intel 12th-gen CPUs.

---

## 4. What I Would Build in Week One at Reducate.ai
If selected, I would ship measurable value in the first 5 days:
1. **Day 1–2 — Table-Aware Academic Ingestion:** Upgrade PDF parsing to preserve multi-column syllabus, credit, and fee tables as structured Markdown (fixing the #1 failure mode we uncovered on small-LLM RAG) and attach metadata headers (`semester`, `course_code`, `section`) to every chunk.
2. **Day 3 — Continuous On-Device Evaluation Harness:** Turn `eval/run_eval.py` into a reusable benchmark suite for *any* university document (handbooks, exam rules, accreditation SSRs) tracking Accuracy, Groundedness, Refusal Rate, Latency, and Peak RAM across model quantizations (`Qwen2.5-1.5B`, `Qwen2.5-3B`, `Phi-3.5-mini`, `Gemma-2-2B`).
3. **Day 4–5 — Pilot-Ready Campus Packaging & Feedback Loop:** Package a single-click installer for low-RAM student/faculty laptops (8 GB RAM target) with a local thumbs-up/down error log that captures the top unanswered campus questions for university admins — turning deployment usage directly into a retention & upsell dashboard for the top 5 target universities (**VIT, MAHE, BITS Pilani, SRMIST, Amrita**).
