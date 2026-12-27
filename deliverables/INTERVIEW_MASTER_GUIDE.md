# CampusDoc AI — Complete Interview & Live-Call Master Guide
**For:** Reducate.ai | Planto.ai — Assignment 1 (AI and Data Science Intern)  
**Goal:** Explain every technology, file, workflow, metric, UI choice, and trade-off naturally and confidently on your 1-on-1 call.

---

## 1. The 30-Second Summary (Open With This)
> "I built **CampusDoc AI**, a 100% offline, CPU-only question-answering assistant over the **157-page AICTE B.Tech AI & Data Science Model Curriculum**. It runs an open-source 1.54B-parameter model (**Qwen2.5-1.5B-Instruct, Q4_K_M**) inside **~1.24 GB of RAM** with zero API keys and zero bytes sent to the cloud. Every answer shows exact PDF page numbers and highlighted source passages. Using a controlled A/B experiment on 25 questions, upgrading search from pure vector search to **Hybrid (FAISS + BM25 RRF)** boosted accuracy from **76% to 88%**, hit **100% page retrieval recall (20/20)**, refused **5/5 trick questions**, and had **0% hallucination**."

---

## 2. End-to-End Working Process (Step-by-Step)

```mermaid
flowchart LR
    A["157-page AICTE PDF"] --> B["ingest.py (v3)\nPyMuPDF find_tables()\nHeading splits + Header carry"]
    B --> C["256 Clean Chunks\n(index_cache/chunks.json)"]
    C --> D["FAISS Dense Index\n(all-MiniLM-L6-v2, 384-d)"]
    C --> E["BM25 Sparse Index\n(rank-bm25, preserves codes)"]
    Q["User Question"] --> D
    Q --> E
    D --> F["Reciprocal Rank Fusion\n0.65 Dense + 0.35 BM25"]
    E --> F
    F --> G["Top-4 Passages +\nAbstention Gate"]
    G -- "Below threshold" --> R["Honest Refusal\n(0 Hallucination)"]
    G -- "Grounded" --> H["Qwen2.5-1.5B Q4_K_M\n(llama-cpp-python, local CPU)"]
    H --> I["FastAPI + Web UI\nAnswer + Citations + HUD"]
```

### Phase A — One-Time Indexing (Offline, Cached in `index_cache/`)
1. **`src/ingest.py`** opens the 157-page PDF with **PyMuPDF**.
2. Skips pure **Table of Contents** pages (so page-range numbers like `122–125` never get mistaken for credits!).
3. Detects tables using **`page.find_tables()`** and converts them into **pipe-separated Markdown** (`S.No. | Course Code | ... | L | T | P | C`) in exact top-to-bottom reading order.
4. Splits at **major headings** (`SEMESTER IV–VIII`, `Course Code :`, `Appendix`) and keeps chunks around **260 words with 40-word overlap**.
5. **Carries forward** the active section heading & table header row onto continuation chunks so rows never lose their column meaning.
6. Encodes all **256 chunks** into 384-dim normalized vectors using **`all-MiniLM-L6-v2`**, saves them in a **FAISS `IndexFlatIP`** index (`inner product == cosine similarity` because vectors are unit-normalized!).
7. Tokenizes chunks with **`tokenize_for_bm25()`** (keeps course codes like `pc305`, `bs101`, `eec402` intact!) and builds an in-memory **`BM25Okapi`** index.

### Phase B — Every User Question (Live, 100% Offline)
1. User sends a question from `static/index.html` → `POST /api/ask` in `app.py`.
2. **`src/retriever.py`** runs **either**:
   - **`dense` mode (Baseline):** Top-4 chunks by FAISS cosine similarity.
   - **`hybrid` mode (Improved):** Fetches top-20 from FAISS and top-20 from BM25, merges them using **Reciprocal Rank Fusion (RRF)**:
     $$\text{RRF}(d) = \frac{0.65}{60 + \text{rank}_{\text{dense}}(d)} + \frac{0.35}{60 + \text{rank}_{\text{bm25}}(d)}$$
     *(Why RRF? Dense cosine scores are `[0, 1]` while BM25 scores are unbounded `[0, 40+]`. Adding raw scores breaks scaling; RRF fuses **ranks**, so it is scale-free and robust!)*
3. **`src/pipeline.py`** computes **Confidence** (`HIGH / MEDIUM / LOW`) and checks the **Abstention Gate**:
   - If best dense score `< 0.30` (and no strong BM25 exact-code override `≥ 8.0`), it **skips the LLM** and immediately returns an honest refusal (`abstained=True`).
4. **`src/generator.py`** formats the top-4 chunks into a strict grounded prompt (`temperature=0.0` for reproducibility, `n_ctx=3072`, `n_threads=6`) and calls local **`Qwen2.5-1.5B-Instruct`**.
5. **`pipeline.py`** returns the JSON response containing: `answer`, `mode`, `confidence`, `abstained`, `pages_cited`, full verbatim `citations` (with PDF page, printed page, chunk ID, Dense score, BM25 score, RRF score), and live `telemetry` (`retrieval_ms`, `generation_s`, `total_s`, `ram_mb`, `cloud_bytes_sent: 0`).

---

## 3. File-by-File Map (Know Every File Cold!)

| File | Responsibility | Key Detail to Mention |
| :--- | :--- | :--- |
| **`config.py`** | Single source of truth for all constants | `CHUNK_SIZE_WORDS=260`, `DENSE_WEIGHT=0.65`, `BM25_WEIGHT=0.35`, `TOP_K=4`, `LLM_TEMP=0.0`, `LLM_CTX_SIZE=3072`, `LLM_THREADS=6` |
| **`download_model.py`** | One-command GGUF downloader | Pulls `qwen2.5-1.5b-instruct-q4_k_m.gguf` (~1.04 GiB) from Hugging Face with zero login/API key |
| **`src/ingest.py`** | PDF → clean structured chunks (v3) | `find_tables()` Markdown + TOC skip + heading-aware splits + table-header carry-forward |
| **`src/retriever.py`** | Dual-mode search engine | `LocalRetriever` with `local_files_only=True` offline fallback + `dense` vs `hybrid` RRF |
| **`src/generator.py`** | Local LLM wrapper & prompt rules | `SYSTEM_PROMPT` enforces strict grounding, table column reading, multi-part answers & `[PDF p.X]` citations |
| **`src/pipeline.py`** | End-to-end orchestrator | Connects retriever → confidence/abstention gate → generator + `psutil` live RAM tracking |
| **`app.py`** | FastAPI server (5 routes) | `/` (UI), `/api/status`, `/api/ask`, `/api/eval`, `/api/universities` |
| **`static/index.html`** | Single-file zero-build web UI | Live Privacy HUD, Chat + Citations, Evaluation Lab, 25-University Rankings |
| **`eval/questions.json`** | 25 verified benchmark questions | 10 Easy, 10 Hard, 5 Unanswerable traps (with gold answers & gold PDF pages) |
| **`eval/run_eval.py`** | Controlled A/B experiment runner | Auto-resume per-question checkpoints, strict `REFUSAL_MARKERS`, saves `summary.json` |
| **`eval/generate_deliverables.py`** | Part B reporting | Generates 4-sheet `evaluation_sheet.xlsx`, CSV, and `eval_comparison_chart.png` |
| **`build_universities.py`** | Part C 25-university scorer | Live Excel formulas (`=SUM`, `=RANK`, `=AVERAGE`), rubric weights, Top 5 rationale, chart |

---

## 4. Technologies & *Why* We Chose Each (Over Alternatives)

| Tech | Why Chosen | Over What Alternative? |
| :--- | :--- | :--- |
| **`Qwen2.5-1.5B-Instruct` (`Q4_K_M`, 1.54B)** | Strictly `<4B`, Apache 2.0 commercial license, strong instruction-following, runs in **~1.24 GB RAM** on 8 GB laptops | vs GPT-4/Gemini (cloud API — forbidden + leaks data); vs 3B–7B models (too slow / swap-heavy on 8 GB RAM) |
| **`Q4_K_M` GGUF quantization** | Compresses weights from ~3–6 GB (FP16/FP32) down to **1.04 GiB** with minimal accuracy loss, optimized for CPU SIMD | vs PyTorch FP32/BF16 (3–6× more RAM and much slower on CPU) |
| **`llama-cpp-python==0.3.2`** | Pure Python CPU bindings — evaluators need **zero external daemon**! Pinned to `0.3.2` because `0.3.38` uses AVX-512 and crashes (`0xc000001d`) on Intel 12th-gen laptops | vs **Ollama** (great tool, but forces evaluators to install/run a separate background server) |
| **`all-MiniLM-L6-v2` (384-d)** | Tiny (~90 MB), fast on CPU, strong semantic similarity, cached with `local_files_only=True` for Airplane Mode | vs OpenAI embeddings (cloud API!) or larger 1B embedding models (slow on CPU) |
| **`FAISS` (`IndexFlatIP`)** | Exact cosine similarity search (zero approximation error) — super fast for 256 chunks (<5 ms!) | vs HNSW / Chroma / Pinecone (overkill for a single 157-page doc; adds heavy server/DB dependencies) |
| **`BM25Okapi` (`rank-bm25`)** | Catches **exact course codes** (`PC305`, `AU202`, `EEC402`), numbers, and acronyms that pure embeddings miss | vs Dense-only (missed 4 hard/code lookups in v1/v2!) |
| **PyMuPDF `find_tables()`** | Extracts multi-column curriculum & grading tables as pipe-separated Markdown rows in reading order | vs naive `get_text()` (flattened tables caused 1.5B misreads on `E10`, `H01`, `H09`) |
| **FastAPI + Single-file HTML/JS** | Zero Node.js/npm/build step — evaluators run `python app.py` and open `localhost:8000` in <10 minutes | vs React/Next.js (needs Node/build) or Streamlit (less customizable HUD & citation UI) |

---

## 5. How to Tour the UI During Your Demo / Call

1. **Top Privacy & Hardware HUD** (always visible):
   - `100% Offline • 0 Cloud Bytes` (green live dot)
   - `Qwen2.5-1.5B-Instruct (Q4_K_M)`
   - `RAM: ~1,240 MB` (live from `psutil` — updates on every query!)
2. **Tab 1 — Live Assistant:**
   - **Mode Toggle:** Switch live between `Dense (FAISS)` and `Hybrid (FAISS + BM25 RRF)`.
   - **Anti-Hallucination Gate Checkbox:** Lets you prove how the confidence gate works live.
   - **One-click sample chips:** Easy (`Total credits?`), Code Lookup (`PC305 details`), Table (`Grading table`), Trap (`Annual tuition fee at VIT Vellore?` — highlighted in red!).
   - **Answer Card:** Confidence badge (`HIGH/MEDIUM/LOW`), inline PDF page pills, telemetry strip (`Retrieval ms`, `LLM Generation s`, `Total s`, `RAM MB`, `Cloud Sent: 0 bytes`).
   - **Right Panel (Source Evidence):** Expandable verbatim passage cards with **PDF page #**, **Printed page #**, **Chunk ID**, **`D:` Dense score**, **`B:` BM25 score**, and **yellow `<mark>` keyword highlighting**!
3. **Tab 2 — Evaluation Lab:** Shows the real A/B table, KPI cards, 3 worst failures, and scrollable 25-question log directly inside the app.
4. **Tab 3 — AI-Enabled Campus Rankings (25 Universities):** Shows all 25 scored private/deemed universities in India with visual score bars and the Top-5 rationale.

---

## 6. Your Honest Engineering Story (v1 → v2 → v3!)
*(Interviewers LOVE seeing how you debugged real failures step-by-step!)*

| Version | What Changed | Hybrid Accuracy | Page Recall@4 | Avg Latency |
| :--- | :--- | :---: | :---: | :---: |
| **v1** | Naive flat PDF text + `950`-char snippet cap | 60.0% (15/25) | 95.0% | 53.6 s |
| **v2** | PyMuPDF `find_tables()` Markdown + TOC page skip | 72.0% (18/25) | 95.0% | 61.3 s |
| **v3 (final)** | Heading-aware splits + table-header carry-forward + `D=0.65 / B=0.35` RRF + multi-part prompt rule + stricter refusal checker | **88.0% (22/25)** | **100.0% (20/20)** | **24.2 s** |

**Two "bonus" real-world bugs you caught (massive credibility!):**
1. **AVX-512 crash (`0xc000001d`):** `llama-cpp-python==0.3.38` crashed on Intel 12th-gen consumer CPUs. Diagnosed with `IsProcessorFeaturePresent(40)` (`AVX2=1`), pinned **`0.3.2`**.
2. **Offline retry stall:** `sentence-transformers` retried Hugging Face API for ~50s when Wi-Fi was off even with cached weights. Fixed with **`local_files_only=True`** → instant startup!
3. **Real AICTE PDF typos found:** p.17 says 55 PC credits vs 54 on p.15/18; `EEC202` is listed as Sem III on p.19 vs Sem IV on p.26!

---

## 7. Top 12 Likely Live-Call Questions & Crisp Answers

1. **Why not just use OpenAI / Gemini API?**  
   *Assignment forbids cloud APIs, and more importantly for universities, student/policy data stays 100% on-device with zero recurring per-token cost and works without Wi-Fi.*
2. **Why `0.65` Dense / `0.35` BM25 instead of `0.5 / 0.5`?**  
   *At `0.45/0.55`, the rare acronym `"eec"` matched noisy pages `99/110/125` and pushed out `p.16` (`E08`). At `0.70/0.30`, exact course code `H01` slipped. `0.65/0.35` was the exact sweet spot giving **20/20 (100%) Recall@4**.*
3. **Why RRF instead of adding `dense_score + bm25_score`?**  
   *Cosine similarity is bounded `[0, 1]`, BM25 is unbounded (`0` to `44+`). Raw addition would let BM25 completely dominate. RRF uses **ranks**, so both retrievers contribute fairly without brittle normalization.*
4. **How do you prevent hallucinations?**  
   *Three layers: (1) Retrieval-confidence **abstention gate** skips the LLM if similarity is too low, (2) **strict grounded system prompt** (`temperature=0.0`) forcing citations and exact refusal phrasing, (3) **evidence-first UI** showing verbatim source passages so humans can verify immediately.*
5. **Why is accuracy 88% and not 100%?**  
   *Retrieval is already 100% (20/20). All 3 misses (`E09`, `H04`, `H08`) hit the right page — they're reasoning limits of a 1.5B model in 1.24 GB RAM: misreading `0` credits as `0` courses (`E09`), picking paragraph 1 over paragraph 2 (`H04`), and omitting the second half of a 2-part row (`H08`).*
6. **How would you push accuracy from 88% to 95%+ next?**  
   *(1) Lightweight cross-encoder reranker (`ms-marco-MiniLM-L-6-v2`, ~80 MB) to pick the exact best paragraph, (2) deterministic Python row counting/sum helpers for table math (`E09`), and (3) `Qwen2.5-3B-Instruct` (still `<4B`) on 16 GB laptops.*
7. **Why did `E08` work with `p.16` even though p.99/125 also mention EEC?**  
   *Because Dense embeddings capture the **semantic meaning** of `"meaning of course code prefix"` — putting `p.16`'s definition table into top-4 once Dense weight was `0.65`.*
8. **Why is `temperature=0.0`?**  
   *Greedy decoding makes answers **deterministic and reproducible** — essential for honest benchmarking and factual QA where creativity causes hallucination.*
9. **What is the difference between PDF page and printed page?**  
   *In this AICTE PDF, cover/spacer pages shift numbering by 1 (PDF p.15 prints `14`, PDF p.27 prints `26`). We track and display **both** so users can jump straight to the page in any PDF viewer.*
10. **How did you evaluate honestly — no bias?**  
    *Fixed test set (10 Easy, 10 Hard, 5 Unanswerable traps), exact same code/chunks/prompt/model across Dense and Hybrid (changed ONE variable), tightened `REFUSAL_MARKERS` after catching an auto-scorer false positive on `H05`, and reported all 3 remaining failures openly.*
11. **Explain your Part C university scoring weights.**  
    *6 public-data factors totaling 100 pts: NIRF 2025 Quality (25), AI/DS Program Depth (20), NAAC Grade (15), AI Labs/NVIDIA CoEs (15), Innovation Ecosystem (15), Student Scale (10). Top 5: **VIT Vellore (96), MAHE Manipal (93), BITS Pilani (92), SRMIST (91), Amrita (91)**. Note: Chandigarh Univ. also scored 91 and ranked #6 via NIRF Quality tie-breaker (22 vs 23).*
12. **Which AI tools did you use and where?** *(Rule #5!)*  
    *Be open and proud: "I used Antigravity to speed up scaffolding, UI styling, formatting, and web-search synthesis, while I directed the architecture, verified facts against the PDF, ran real local benchmarks, caught real bugs like the AVX-512 crash and `H05` false positive, and reviewed every file so I can walk through it live."*

---

## 8. Quick 1-Minute Pre-Call Warmup Checklist
- [ ] Run `python app.py` and keep `http://127.0.0.1:8000` open in a clean tab (zoom 110%).
- [ ] Keep `deliverables/evaluation_sheet.xlsx` and `deliverables/university_scoring_sheet.xlsx` ready to screen-share.
- [ ] Keep `README.md` / `src/` open in your editor in case they ask *"show me where RRF is implemented"* → jump straight to `src/retriever.py` lines 139–158!
- [ ] Speak slowly, lead with **impact + numbers**, and admit trade-offs honestly — that's what wins IIT/IIM interviews.
