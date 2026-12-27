# AI Tools, Assistants & Models Disclosure

> **Reducate.ai | Planto.ai — Assignment 1 (Rule #5 Compliance)**  
> *"AI tools are allowed. Tell us which tools you used and where. You must be able to explain every line of your work on a live call."*

This document transparently separates **two distinct categories**:
1. **Runtime Models inside the submitted application** (100% local, open-source, `< 4B` parameters, zero cloud/API calls).
2. **Development-time AI Assistants** used to accelerate engineering, research, and documentation.

---

## 1. Runtime Models Inside the Submitted Product (100% On-Device)

These are the **only** models used when CampusDoc AI answers a user question or runs the 25-question benchmark. **No paid API and no cloud LLM are called anywhere in the application.**

| Model | Parameters / Size | License | Runtime Engine | Where Used | Why Chosen |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`Qwen/Qwen2.5-1.5B-Instruct` (Q4_K_M GGUF)** | **1.54B parameters** (~1.04 GiB quantized file on disk) | Apache 2.0 | `llama-cpp-python==0.3.2` (CPU AVX2, `n_threads=8`, `n_ctx=2048`, `temperature=0.0`) | `src/generator.py` — grounded answer generation & abstention | Well below the 4B cap; strong instruction-following and refusal fidelity on academic text; fits comfortably in an 8 GB RAM CPU-only laptop without a GPU. |
| **`sentence-transformers/all-MiniLM-L6-v2`** | ~22.7M parameters (~90 MB, 384-dim embeddings) | Apache 2.0 | `sentence-transformers` + `faiss-cpu` (local cache, `local_files_only=True` offline fallback) | `src/retriever.py` — semantic dense vector retrieval (and Baseline run) | Fast CPU encoding across 211 chunks from the 157-page AICTE PDF with tiny memory footprint. |
| **`BM25Okapi` (lexical, non-neural)** | Statistical IR algorithm (no weights) | Apache 2.0 (`rank-bm25`) | CPU in-memory | `src/retriever.py` — lexical keyword/course-code retrieval fused with FAISS via RRF | Rescues exact course codes (`PC305`, `PC202`, `EEC202`) and exam/credit keywords missed by dense embeddings. |

**Privacy guarantee:** After the one-time local download (`download_model.py` + initial embedding cache), all inference runs with **`0 bytes` sent to the cloud** and works in Airplane Mode.

---

## 2. Development-Time AI Assistant Used to Build & Polish This Submission

| AI Tool | Where It Was Used | How It Was Used | How I Verified & Took Ownership |
| :--- | :--- | :--- | :--- |
| **Antigravity (AI Coding Assistant, powered by Google Gemini)** | Project scaffolding & code files (`config.py`, `src/*.py`, `app.py`, `static/index.html`, `eval/*.py`, `build_universities.py`) | Helped draft clean modular Python code, the single-file dark-mode HTML/CSS/JS dashboard, Excel export scripts (`openpyxl`), and Matplotlib charts (`eval_comparison_chart.png`, `university_ranking_chart.png`). | Reviewed the architecture and key code paths; executed everything locally on my 8 GB RAM Windows laptop; resolved real environment issues (e.g., `llama-cpp-python==0.3.38` AVX-512 crash → pinned `0.3.2`, offline Hugging Face retry loop → `local_files_only=True`). |
| **Antigravity (Web Research & Synthesis)** | Source discovery & Part C public-data gathering (`build_universities.py`) | Helped locate the official 157-page AICTE B.Tech AI & DS Model Curriculum PDF (`aicte.gov.in`) and synthesize publicly published NIRF 2025 rankings, NAAC grades, and official AI lab/CoE disclosures for 25 private/deemed universities in India. | All university rows cite public sources (`nirfindia.org`, official university portals) and use a transparent, formula-driven 100-point rubric in `university_scoring_sheet.xlsx`. No private/non-public data was used and no institution was contacted. |
| **Antigravity (Evaluation & Documentation)** | `eval/questions.json`, `README.md`, `deliverables/one_page_note.md`, `deliverables/pitch_and_interview_guide.md`, `deliverables/SUBMISSION_CHECKLIST.md` | Helped draft the 25-question benchmark structure (10 easy, 10 hard, 5 unanswerable), README instructions, one-page note template, and pitch talking points. | Verified every gold answer and page number directly against the extracted text of the 157-page AICTE PDF. Every reported accuracy, recall, hallucination, latency, and RAM number comes from **actual offline execution** of `eval/run_eval.py` on my laptop — zero fabricated metrics. |

---

## 3. What AI Assistants Were *Not* Used For
- **No cloud LLMs or paid APIs** (OpenAI, Anthropic, Gemini API, etc.) are imported, configured, or called anywhere in the submitted codebase.
- **No synthetic/fake benchmark numbers** — `eval/results_dense.json`, `eval/results_hybrid.json`, and `eval/summary.json` are generated strictly by executing the local `Qwen2.5-1.5B-Instruct` model.
- **No auto-generated video/audio impersonation** — the 3-minute demo pitch video (Part D) and the 1–2 minute camera-on video interview (Rule #4) are recorded personally by me in my own voice.
- **No contacting universities or external parties** claiming to represent Reducate.ai (Rule #7).

---

## 4. Live-Call Readiness (Rule #5)
I can walk through and explain every component of the submission on the 1-on-1 call, including:
- Why `Qwen2.5-1.5B-Instruct` (`Q4_K_M`) was chosen over larger models and why `llama-cpp-python==0.3.2` was pinned.
- How `src/ingest.py` cleans running headers, tracks both PDF page and printed page, and chunks with overlap (`240` words / `45` overlap).
- The exact math behind **Reciprocal Rank Fusion (RRF)** in `src/retriever.py` and why Hybrid outperformed Dense on course codes and curriculum constraints.
- How the **anti-hallucination abstention gate** works in `src/pipeline.py` and why domain-adjacent trap questions can still slip past a raw cosine threshold.
- How every feature weight and live Excel formula works in `university_scoring_sheet.xlsx`.
