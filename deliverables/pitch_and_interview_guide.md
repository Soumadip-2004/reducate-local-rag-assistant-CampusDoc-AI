# Part D Pitch Script (3 Minutes) & Rule #4 Video Interview Guide (1–2 Minutes)

---

## A. 3-Minute Demo & Pitch Video (To a University Vice Chancellor or Enterprise CTO)
**Audience:** Non-technical decision-maker (Vice Chancellor / Provost / Enterprise CTO).  
**Tone:** Calm, confident, business-first, zero jargon.  
**Screen setup:** Open `http://localhost:8000` with **Task Manager / Wi-Fi toggle** nearby so you can even show it works offline!

### Minute 0:00 – 0:35 | The Hook (Problem in Plain Language)
> "Good evening. Imagine a university with 30,000 students, hundreds of curriculum PDFs, exam handbooks, and confidential student records. Today, if you plug those into a cloud AI tool like ChatGPT, two things happen: first, **your private data leaves your campus servers** — which raises serious privacy, compliance, and student-data risks. Second, **you pay per question, forever**, and it stops working the moment campus Wi-Fi drops.
>
> Today I want to show you **CampusDoc AI** — an AI assistant that runs **100% inside a normal 8 GB laptop**. Zero cloud. Zero API bills. Zero bytes leave your campus."

### Minute 0:35 – 1:45 | Live Demo (Show, Don't Just Tell!)
1. **Point at the top bar:** *"Look at the green badge right here: `100% Offline • 0 Cloud Bytes`, running a compact 1.5-billion-parameter open-source model right inside this laptop's memory."*
2. **Click Easy Question (`Total credits?`):** *"A student asks how many credits are needed for a 4-year AI & Data Science degree. In seconds, it answers **163 credits** and **points directly to PDF page 15** — with the exact original paragraph highlighted right beside it. No guessing. No blind trust."*
3. **Demo the "Unique Thinking" difference (`PC305 details`):**
   - Switch to **Dense (FAISS)** and briefly explain: *"Standard AI search sometimes misses exact course codes like PC305."*
   - Switch to **Hybrid (FAISS + BM25)** and click Ask: *"When we combine meaning-based search with exact code matching, it pulls the exact PC305 Applied AI syllabus, credit split, and practical labs."*
4. **Click the Red Trap Chip (`Annual tuition fee at VIT Vellore?`):** *"This is what executives care about most: what happens when a student asks something NOT in the handbook? Most AI tools confidently make up a number. Our assistant has a built-in safety shield — it **refuses honestly** instead of inventing a fake fee."*

### Minute 1:45 – 2:30 | Honest Proof (Why Trust It?)
- **Click Tab 2 (`Evaluation Lab`):**
  > "We didn't just build it — we **tested it honestly on 25 questions**: 10 easy, 10 hard, and 5 traps where the answer isn't in the document. Changing just *one* thing — upgrading search from pure vector search to Hybrid search — **raised accuracy from 76% to 88% (+12 points)**, hit **100% page retrieval recall (20/20)**, blocked **5 out of 5 trick questions with zero hallucinations**, and ran in **24 seconds inside just 1.24 GB of RAM**! And we openly show our 3 remaining misses — all on the right page — with a clear path past 92% on the next model tier."
- **Click Tab 3 (`Campus Fit Rankings`):**
  > "We also scored **25 private Indian universities** using public NIRF 2025, NAAC, and AI-lab data to identify where a privacy-first campus AI creates the biggest Day-1 impact — led by **VIT Vellore, MAHE Manipal, BITS Pilani, SRMIST, and Amrita**."

### Minute 2:30 – 3:00 | Plain-Language Close (Why On-Device Matters for Data)
> "To summarize in plain English: **Your data is your university's crown jewel.** With on-device AI, student records, internal policies, and faculty research **never leave your building**. It runs on ordinary laptops you already own, costs zero per query after setup, and tells students **'I don't know'** instead of lying.
>
> That means faster student support, zero data leaks, and predictable budgets — starting on day one. Thank you!"

---

## B. Rule #4 Short Video Interview (1–2 Minutes) — NO SCRIPT READING!
**Rules:** Camera on, face clearly visible, good lighting, quiet room, speak naturally (do NOT read word-for-word!).  
Keep these **3 bullet anchors** on a sticky note off-screen:

1. **Who I am (15–20 sec)**
   - Name, degree/college/city, brief background in Python / AI / data projects.
2. **Why Reducate.ai & this role (25–35 sec)**
   - Excited by building **real, practical, privacy-first AI** for Indian education — not just toy API wrappers.
   - Love that this role mixes **both building AND pitching** (measuring honestly + explaining clearly to real decision-makers).
3. **The ONE thing in this assignment I am most proud of (35–50 sec)**
   - Pick ONE concrete technical highlight you genuinely love explaining, e.g.:
     - *"Building the honest **controlled A/B experiment (Dense FAISS vs Hybrid BM25+FAISS via RRF)** plus the **anti-hallucination abstention gate** — running on a real 8 GB RAM laptop with zero cloud calls — and even catching real discrepancies inside the 157-page AICTE PDF itself (like the 55 vs 54 credit header typo and EEC202 semester mismatch)."*
4. **Warm close (10 sec)**
   - Look forward to walking through every line of code live on the call!
