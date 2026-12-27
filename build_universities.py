"""
Part C: Scored List of 25 Private / Deemed Universities in India
Best Fit for an AI-Enabled Campus (100% Public Data).

Outputs:
  - deliverables/university_scoring_sheet.xlsx (with LIVE Excel formulas, methodology, top-5 rationale & sources!)
  - deliverables/university_scoring_sheet.csv
  - deliverables/universities.json (used by the live CampusDoc AI web UI)
  - deliverables/university_ranking_chart.png
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "deliverables"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Transparent 100-point rubric weights
WEIGHTS = {
    "nirf_quality": 25,       # NIRF 2025 Engineering / University ranking tier
    "naac_grade": 15,         # NAAC Accreditation grade & CGPA
    "ai_programs": 20,        # Dedicated B.Tech/M.Tech AI, AI&DS, AI&ML, CS specialization depth
    "ai_labs_coe": 15,        # Publicly disclosed AI Labs, NVIDIA/DGX/Industry CoEs
    "student_scale": 10,      # Enrollment scale (campus-wide impact & license ROI)
    "innovation_eco": 15,     # NIRF Innovation band, incubation, startups, industry ecosystem
}

# Verified public-data dataset of 25 prominent private / deemed universities in India
# Scores are raw 0..max_weight points aligned to the documented rubric below.
RAW_UNIVERSITIES = [
    {
        "name": "BITS Pilani",
        "state": "Rajasthan",
        "type": "Deemed-to-be University (IoE)",
        "nirf_summary": "Eng #11 (2025)",
        "naac_grade": "A (IoE)",
        "ai_labs_note": "APPCAIR AI Research Centre; Generative/Agentic AI curriculum with NVIDIA/Microsoft/OpenAI practitioners",
        "nirf_quality": 25, "naac_grade_score": 13, "ai_programs": 19, "ai_labs_coe": 14, "student_scale": 7, "innovation_eco": 14,
        "source_url": "https://www.nirfindia.org/ | https://www.bits-pilani.ac.in/",
    },
    {
        "name": "VIT Vellore",
        "state": "Tamil Nadu",
        "type": "Deemed-to-be University",
        "nirf_summary": "Eng #16 (2025)",
        "naac_grade": "A++ (3.66)",
        "ai_labs_note": "NVIDIA DGX & DRIVE AGX systems; NVIDIA DLI hands-on workshops; massive AI/DS CSE cohort",
        "nirf_quality": 24, "naac_grade_score": 15, "ai_programs": 20, "ai_labs_coe": 14, "student_scale": 10, "innovation_eco": 13,
        "source_url": "https://www.nirfindia.org/ | https://vit.ac.in/",
    },
    {
        "name": "SRM Institute of Science & Technology (SRMIST)",
        "state": "Tamil Nadu",
        "type": "Deemed-to-be University",
        "nirf_summary": "Eng #14 (2025)",
        "naac_grade": "A++ (3.54)",
        "ai_labs_note": "Dedicated AI/ML/NLP labs & cloud-native computing infrastructure across Kattankulathur campus",
        "nirf_quality": 24, "naac_grade_score": 14, "ai_programs": 19, "ai_labs_coe": 12, "student_scale": 10, "innovation_eco": 12,
        "source_url": "https://www.nirfindia.org/ | https://www.srmist.edu.in/",
    },
    {
        "name": "Manipal Academy of Higher Education (MAHE)",
        "state": "Karnataka",
        "type": "Deemed-to-be University (IoE)",
        "nirf_summary": "Univ #3 | Overall #14 | Eng #59 (2025)",
        "naac_grade": "A++ (3.65)",
        "ai_labs_note": "IBM-MIT AI/GPU labs, mobility CoE, healthcare AI research; NIRF 2025 Innovation Band 11-50",
        "nirf_quality": 24, "naac_grade_score": 15, "ai_programs": 18, "ai_labs_coe": 13, "student_scale": 9, "innovation_eco": 14,
        "source_url": "https://www.nirfindia.org/ | https://www.manipal.edu/",
    },
    {
        "name": "Amrita Vishwa Vidyapeetham",
        "state": "Tamil Nadu",
        "type": "Deemed-to-be University",
        "nirf_summary": "Eng #23 (2025)",
        "naac_grade": "A++ (3.72)",
        "ai_labs_note": "NVIDIA-backed GPU supercomputing heritage, Robotics & Automation CoE (RACE) with Jetson edge AI",
        "nirf_quality": 23, "naac_grade_score": 15, "ai_programs": 18, "ai_labs_coe": 13, "student_scale": 9, "innovation_eco": 13,
        "source_url": "https://www.nirfindia.org/ | https://www.amrita.edu/",
    },
    {
        "name": "Thapar Institute of Engineering & Technology",
        "state": "Punjab",
        "type": "Deemed-to-be University",
        "nirf_summary": "Univ #26 | Eng #29 (2025)",
        "naac_grade": "A+ (3.29)",
        "ai_labs_note": "Landmark 2024 NVIDIA partnership — TSAAI with DGX H100/A100 Tensor Core GPUs & Jetson kits",
        "nirf_quality": 22, "naac_grade_score": 13, "ai_programs": 19, "ai_labs_coe": 15, "student_scale": 7, "innovation_eco": 12,
        "source_url": "https://www.nirfindia.org/ | https://www.thapar.edu/",
    },
    {
        "name": "Chandigarh University",
        "state": "Punjab",
        "type": "State Private University",
        "nirf_summary": "Univ #19 | Eng #31 (2025)",
        "naac_grade": "A+ (3.28)",
        "ai_labs_note": "IndiaAI Data Lab with Intel; NVIDIA DGX; AI/CV CoE; NIRF 2025 Innovation Band 11-50",
        "nirf_quality": 22, "naac_grade_score": 13, "ai_programs": 18, "ai_labs_coe": 14, "student_scale": 10, "innovation_eco": 14,
        "source_url": "https://www.nirfindia.org/ | https://www.cuchd.in/",
    },
    {
        "name": "Lovely Professional University (LPU)",
        "state": "Punjab",
        "type": "State Private University",
        "nirf_summary": "Eng #48 (2025)",
        "naac_grade": "A++ (3.68)",
        "ai_labs_note": "Large-scale AI/ML & analytics labs with industry partners; NIRF 2025 Innovation Band 11-50",
        "nirf_quality": 19, "naac_grade_score": 15, "ai_programs": 17, "ai_labs_coe": 12, "student_scale": 10, "innovation_eco": 14,
        "source_url": "https://www.nirfindia.org/ | https://www.lpu.in/",
    },
    {
        "name": "Amity University, Noida",
        "state": "Uttar Pradesh",
        "type": "State Private University",
        "nirf_summary": "Univ #22 | Eng #37 (2025)",
        "naac_grade": "A+ (3.27)",
        "ai_labs_note": "Amity Centre for AI (ACAI) with NVIDIA DGX A100; 'AI for All' cross-school; Innovation Band 11-50",
        "nirf_quality": 21, "naac_grade_score": 13, "ai_programs": 17, "ai_labs_coe": 14, "student_scale": 10, "innovation_eco": 14,
        "source_url": "https://www.nirfindia.org/ | https://www.amity.edu/",
    },
    {
        "name": "KIIT (Kalinga Institute of Industrial Technology)",
        "state": "Odisha",
        "type": "Deemed-to-be University",
        "nirf_summary": "Univ #17 | Eng #36 (2025)",
        "naac_grade": "A++ (3.52)",
        "ai_labs_note": "CoE in AI & ML, Central Research Facility GPUs, KIIT-TBI startup incubator",
        "nirf_quality": 22, "naac_grade_score": 14, "ai_programs": 17, "ai_labs_coe": 12, "student_scale": 9, "innovation_eco": 13,
        "source_url": "https://www.nirfindia.org/ | https://kiit.ac.in/",
    },
    {
        "name": "Siksha 'O' Anusandhan (SOA)",
        "state": "Odisha",
        "type": "Deemed-to-be University",
        "nirf_summary": "Eng #22 (2025)",
        "naac_grade": "A++ (3.88)",
        "ai_labs_note": "ITER computing/AI research labs in ML, image processing & computational intelligence",
        "nirf_quality": 23, "naac_grade_score": 15, "ai_programs": 16, "ai_labs_coe": 10, "student_scale": 9, "innovation_eco": 11,
        "source_url": "https://www.nirfindia.org/ | https://www.soa.ac.in/",
    },
    {
        "name": "Symbiosis International University",
        "state": "Maharashtra",
        "type": "Deemed-to-be University",
        "nirf_summary": "Univ #24 (2025)",
        "naac_grade": "A++ (3.56)",
        "ai_labs_note": "Symbiosis Artificial Intelligence Institute (SAII) & SCAAI applied AI research centre",
        "nirf_quality": 21, "naac_grade_score": 14, "ai_programs": 17, "ai_labs_coe": 13, "student_scale": 8, "innovation_eco": 12,
        "source_url": "https://www.nirfindia.org/ | https://siu.edu.in/",
    },
    {
        "name": "SASTRA Deemed University",
        "state": "Tamil Nadu",
        "type": "Deemed-to-be University",
        "nirf_summary": "Univ #29 | Eng #40 (2025)",
        "naac_grade": "A++ (3.76)",
        "ai_labs_note": "HPC deep learning & computational biology labs; strong national R&D ties",
        "nirf_quality": 21, "naac_grade_score": 15, "ai_programs": 16, "ai_labs_coe": 11, "student_scale": 7, "innovation_eco": 11,
        "source_url": "https://www.nirfindia.org/ | https://www.sastra.edu/",
    },
    {
        "name": "KL University (KLEF)",
        "state": "Andhra Pradesh",
        "type": "Deemed-to-be University",
        "nirf_summary": "Eng #35 (2025)",
        "naac_grade": "A++ (3.57)",
        "ai_labs_note": "AI, Robotics & IoT centres; Microsoft/AWS/IBM industry-partnered CoEs",
        "nirf_quality": 20, "naac_grade_score": 14, "ai_programs": 17, "ai_labs_coe": 11, "student_scale": 9, "innovation_eco": 11,
        "source_url": "https://www.nirfindia.org/ | https://www.kluniversity.in/",
    },
    {
        "name": "Shiv Nadar Institution of Eminence",
        "state": "Uttar Pradesh",
        "type": "Private University (IoE)",
        "nirf_summary": "Univ #57 | Overall #85 (2025)",
        "naac_grade": "A (IoE)",
        "ai_labs_note": "Research-intensive CS/AI multi-GPU compute nodes; interdisciplinary deep-tech research",
        "nirf_quality": 18, "naac_grade_score": 12, "ai_programs": 17, "ai_labs_coe": 12, "student_scale": 5, "innovation_eco": 13,
        "source_url": "https://www.nirfindia.org/ | https://snu.edu.in/",
    },
    {
        "name": "UPES Dehradun",
        "state": "Uttarakhand",
        "type": "State Private University",
        "nirf_summary": "Univ #45 | Eng #43 (2025)",
        "naac_grade": "A (3.02)",
        "ai_labs_note": "Domain-specific AI labs (energy, logistics, legal tech) with cloud sandbox environments",
        "nirf_quality": 19, "naac_grade_score": 11, "ai_programs": 17, "ai_labs_coe": 11, "student_scale": 8, "innovation_eco": 12,
        "source_url": "https://www.nirfindia.org/ | https://www.upes.ac.in/",
    },
    {
        "name": "Graphic Era (Deemed to be University)",
        "state": "Uttarakhand",
        "type": "Deemed-to-be University",
        "nirf_summary": "Univ #47 | Eng #52 (2025)",
        "naac_grade": "A+",
        "ai_labs_note": "Dedicated AI/ML/Big Data engineering labs & strong regional placement demand",
        "nirf_quality": 19, "naac_grade_score": 13, "ai_programs": 16, "ai_labs_coe": 10, "student_scale": 8, "innovation_eco": 11,
        "source_url": "https://www.nirfindia.org/ | https://geu.ac.in/",
    },
    {
        "name": "JAIN (Deemed-to-be University)",
        "state": "Karnataka",
        "type": "Deemed-to-be University",
        "nirf_summary": "Univ #62 | Eng #84 (2025)",
        "naac_grade": "A++ (3.71)",
        "ai_labs_note": "Applied AI & analytics labs across B.Tech/BCA/MCA with AWS & cloud partnerships",
        "nirf_quality": 17, "naac_grade_score": 15, "ai_programs": 16, "ai_labs_coe": 10, "student_scale": 8, "innovation_eco": 11,
        "source_url": "https://www.nirfindia.org/ | https://www.jainuniversity.ac.in/",
    },
    {
        "name": "NMIMS (SVKM's Deemed University)",
        "state": "Maharashtra",
        "type": "Deemed-to-be University",
        "nirf_summary": "Univ #52 | Overall #95 (2025)",
        "naac_grade": "A++ (3.67)",
        "ai_labs_note": "AI in Business Analytics, FinTech & Engineering labs; strong enterprise Mumbai network",
        "nirf_quality": 18, "naac_grade_score": 15, "ai_programs": 15, "ai_labs_coe": 10, "student_scale": 8, "innovation_eco": 11,
        "source_url": "https://www.nirfindia.org/ | https://www.nmims.edu/",
    },
    {
        "name": "Christ (Deemed to be University)",
        "state": "Karnataka",
        "type": "Deemed-to-be University",
        "nirf_summary": "Univ #63 | Eng #76 (2025)",
        "naac_grade": "A+ (3.42)",
        "ai_labs_note": "Applied AI/DS computing labs across Bengaluru campuses; strong analytics programs",
        "nirf_quality": 17, "naac_grade_score": 13, "ai_programs": 16, "ai_labs_coe": 9, "student_scale": 9, "innovation_eco": 11,
        "source_url": "https://www.nirfindia.org/ | https://christuniversity.in/",
    },
    {
        "name": "Chitkara University",
        "state": "Punjab",
        "type": "State Private University",
        "nirf_summary": "Univ #78 | Eng #89 (2025)",
        "naac_grade": "A+ (3.26)",
        "ai_labs_note": "Applied AI/IoT labs & startup incubator; NIRF 2025 Innovation Band 11-50",
        "nirf_quality": 16, "naac_grade_score": 13, "ai_programs": 15, "ai_labs_coe": 10, "student_scale": 8, "innovation_eco": 13,
        "source_url": "https://www.nirfindia.org/ | https://www.chitkara.edu.in/",
    },
    {
        "name": "PES University",
        "state": "Karnataka",
        "type": "State Private University",
        "nirf_summary": "Eng Band 101-150 (2025)",
        "naac_grade": "A+",
        "ai_labs_note": "Center for Data Sciences; ML/NLP research clusters; Bengaluru tech-hub proximity",
        "nirf_quality": 14, "naac_grade_score": 13, "ai_programs": 17, "ai_labs_coe": 11, "student_scale": 7, "innovation_eco": 13,
        "source_url": "https://www.nirfindia.org/ | https://pes.edu/",
    },
    {
        "name": "Bennett University",
        "state": "Uttar Pradesh",
        "type": "State Private University",
        "nirf_summary": "Emerging (Times Group)",
        "naac_grade": "A+ (3.48)",
        "ai_labs_note": "Dedicated AI, ML, CV & NLP labs; strong Times Group media/enterprise linkages",
        "nirf_quality": 12, "naac_grade_score": 13, "ai_programs": 17, "ai_labs_coe": 12, "student_scale": 6, "innovation_eco": 12,
        "source_url": "https://www.bennett.edu.in/",
    },
    {
        "name": "Parul University",
        "state": "Gujarat",
        "type": "State Private University",
        "nirf_summary": "Univ Band 101-150 (2025)",
        "naac_grade": "A++ (3.55)",
        "ai_labs_note": "Large 30,000+ student base; AI/DS programs; NIRF 2025 Innovation Band 11-50",
        "nirf_quality": 14, "naac_grade_score": 14, "ai_programs": 14, "ai_labs_coe": 9, "student_scale": 10, "innovation_eco": 12,
        "source_url": "https://www.nirfindia.org/ | https://paruluniversity.ac.in/",
    },
    {
        "name": "Galgotias University",
        "state": "Uttar Pradesh",
        "type": "State Private University",
        "nirf_summary": "Univ/Eng Band 101-150 (2025)",
        "naac_grade": "A+ (3.37)",
        "ai_labs_note": "20,000+ students; broad B.Tech AI/DS/ML specialization intake & innovation participation",
        "nirf_quality": 14, "naac_grade_score": 13, "ai_programs": 15, "ai_labs_coe": 9, "student_scale": 10, "innovation_eco": 11,
        "source_url": "https://www.nirfindia.org/ | https://www.galgotiasuniversity.edu.in/",
    },
]

# Compute total scores and sort descending
for u in RAW_UNIVERSITIES:
    u["total_score"] = float(
        u["nirf_quality"]
        + u["naac_grade_score"]
        + u["ai_programs"]
        + u["ai_labs_coe"]
        + u["student_scale"]
        + u["innovation_eco"]
    )

RAW_UNIVERSITIES.sort(key=lambda x: (-x["total_score"], -x["nirf_quality"], x["name"]))
for i, u in enumerate(RAW_UNIVERSITIES, start=1):
    u["rank"] = i

FEATURE_EXPLANATIONS = [
    ("NIRF 2025 Rank & Academic Quality", 25, "nirfindia.org", "Measures national peer-benchmarked teaching, research output, and graduation outcomes — predicts institutional credibility and budget readiness."),
    ("NAAC Accreditation & CGPA", 15, "naac.gov.in / disclosures", "Signals governance maturity, audit discipline, and accreditation pressure to adopt compliant, on-premise AI solutions."),
    ("AI / Data Science / CS Program Depth", 20, "Official university websites", "Counts specialized B.Tech/M.Tech AI, AI&DS, AI&ML, and CS tracks — immediate curriculum demand for AI-enabled labs and study assistants."),
    ("AI Labs, GPU Compute & Industry CoEs", 15, "Public press releases / portals", "Rewards publicly verified NVIDIA DGX/Jetson setups, Intel/IBM/Microsoft CoEs, and dedicated AI research centres."),
    ("Student Enrollment Scale", 10, "NIRF disclosures / websites", "Larger student bodies increase campus-wide impact, cross-department adoption potential, and institutional licensing ROI."),
    ("Innovation & Startup Ecosystem", 15, "NIRF Innovation 2025 / incubators", "Rewards NIRF Innovation 11-50 presence, active incubators (e.g., KIIT-TBI), and industry-partnered experimentation culture."),
]

TOP5_REASONS = {
    "VIT Vellore": "Highest combined fit: #16 NIRF 2025 Engineering, NAAC A++ (3.66), massive AI/DS student cohort (scale 10/10), and active NVIDIA DGX / DLI infrastructure — ideal for high-volume on-device AI deployment across tens of thousands of student laptops.",
    "Manipal Academy of Higher Education (MAHE)": "Best multi-disciplinary research + innovation profile: #3 NIRF 2025 University, IoE status, NAAC A++ (3.65), IBM-MIT AI/GPU labs, healthcare AI bridge, and NIRF Innovation Band 11-50 — strong data-privacy appetite (medical + student records).",
    "BITS Pilani": "Highest-ranked private engineering university in India (#11 NIRF 2025 Engineering), IoE status, APPCAIR AI research hub, and aggressive 2024-25 Generative/Agentic AI curriculum led with NVIDIA/Microsoft/OpenAI practitioners — prime design-partner brand.",
    "SRM Institute of Science & Technology (SRMIST)": "Rare blend of elite rank (#14 NIRF 2025 Engineering), NAAC A++ (3.54), massive multi-campus enrollment (scale 10/10), and dedicated AI/NLP computing labs — immediate campus-wide rollout potential.",
    "Amrita Vishwa Vidyapeetham": "Top-tier accreditation (NAAC A++ 3.72), steady #23 NIRF 2025 Engineering, early NVIDIA GPU supercomputing heritage, and Jetson-powered edge AI labs (RACE) — philosophically aligned with sovereign, privacy-first on-device AI.",
}

top5_rationale = [
    {"rank": u["rank"], "name": u["name"], "score": u["total_score"], "reason": TOP5_REASONS.get(u["name"], "Top-5 composite score across NIRF 2025 quality, NAAC accreditation, AI programs, GPU labs, scale, and innovation ecosystem.")}
    for u in RAW_UNIVERSITIES[:5]
]

# Save JSON for web app
json_payload = {
    "weights": WEIGHTS,
    "features": [
        {"feature": f[0], "weight": f[1], "source": f[2], "explanation": f[3]}
        for f in FEATURE_EXPLANATIONS
    ],
    "top5_rationale": top5_rationale,
    "universities": RAW_UNIVERSITIES,
}
(OUT_DIR / "universities.json").write_text(json.dumps(json_payload, indent=2), encoding="utf-8")

# Save CSV
csv_fields = [
    "rank", "name", "state", "type", "nirf_summary", "naac_grade",
    "nirf_quality", "naac_grade_score", "ai_programs", "ai_labs_coe",
    "student_scale", "innovation_eco", "total_score", "ai_labs_note", "source_url",
]
with (OUT_DIR / "university_scoring_sheet.csv").open("w", newline="", encoding="utf-8") as fh:
    writer = csv.DictWriter(fh, fieldnames=csv_fields)
    writer.writeheader()
    for u in RAW_UNIVERSITIES:
        writer.writerow({k: u[k] for k in csv_fields})

# Save formatted Excel workbook with LIVE formulas
wb = Workbook()
ws = wb.active
ws.title = "University Scores (25)"

navy_fill = PatternFill("solid", fgColor="0F172A")
accent_fill = PatternFill("solid", fgColor="1E3A8A")
top5_fill = PatternFill("solid", fgColor="ECFDF5")
zebra_fill = PatternFill("solid", fgColor="F8FAFC")
white_bold = Font(color="FFFFFF", bold=True, size=11)
title_font = Font(color="FFFFFF", bold=True, size=14)

ws.merge_cells("A1:O1")
ws["A1"] = "Part C — Scored List of 25 Private & Deemed Universities in India (AI-Enabled Campus Fit, Public Data)"
ws["A1"].fill = navy_fill
ws["A1"].font = title_font
ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
ws.row_dimensions[1].height = 30

headers = [
    "Rank", "University Name", "State", "Type", "NIRF 2025 Summary", "NAAC Grade",
    "NIRF Quality\n(/25)", "NAAC Score\n(/15)", "AI Programs\n(/20)", "AI Labs/CoE\n(/15)",
    "Scale\n(/10)", "Innovation\n(/15)", "Total Score\n(/100)", "Key AI Labs / CoE Notes", "Public Sources",
]
ws.append(headers)
for col_idx in range(1, len(headers) + 1):
    cell = ws.cell(row=2, column=col_idx)
    cell.fill = accent_fill
    cell.font = white_bold
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
ws.row_dimensions[2].height = 32

for i, u in enumerate(RAW_UNIVERSITIES, start=3):
    ws.append([
        f"=RANK(M{i},$M$3:$M$27,0)",
        u["name"], u["state"], u["type"], u["nirf_summary"], u["naac_grade"],
        u["nirf_quality"], u["naac_grade_score"], u["ai_programs"], u["ai_labs_coe"],
        u["student_scale"], u["innovation_eco"],
        f"=SUM(G{i}:L{i})",
        u["ai_labs_note"], u["source_url"],
    ])
    row_fill = top5_fill if (i - 2) <= 5 else (zebra_fill if i % 2 == 0 else None)
    for col_idx in range(1, len(headers) + 1):
        c = ws.cell(row=i, column=col_idx)
        if row_fill:
            c.fill = row_fill
        c.alignment = Alignment(vertical="center", wrap_text=True, horizontal="center" if col_idx in (1, 6, 7, 8, 9, 10, 11, 12, 13) else "left")
        if col_idx == 13:
            c.font = Font(bold=True, color="065F46" if (i - 2) <= 5 else "0F172A")
    ws.row_dimensions[i].height = 28

# Summary avg row
avg_row = 28
ws.cell(row=avg_row, column=2, value="Average (25 Universities)").font = Font(bold=True)
for col_idx in range(7, 14):
    col_letter = get_column_letter(col_idx)
    c = ws.cell(row=avg_row, column=col_idx, value=f"=ROUND(AVERAGE({col_letter}3:{col_letter}27),1)")
    c.font = Font(bold=True)
    c.alignment = Alignment(horizontal="center")

col_widths = [7, 36, 15, 24, 24, 14, 12, 12, 12, 12, 10, 12, 13, 44, 34]
for idx, w in enumerate(col_widths, start=1):
    ws.column_dimensions[get_column_letter(idx)].width = w
ws.freeze_panes = "C3"

# Sheet 2: Methodology & Feature Weights
ws2 = wb.create_sheet("Methodology & Weights")
ws2.merge_cells("A1:D1")
ws2["A1"] = "Scoring Rubric & Feature Definitions (Total = 100 Points)"
ws2["A1"].fill = navy_fill
ws2["A1"].font = title_font
ws2["A1"].alignment = Alignment(horizontal="center", vertical="center")
ws2.row_dimensions[1].height = 28

ws2.append(["Feature", "Max Weight", "Public Data Source", "Why It Matters for an AI-Enabled Campus"])
for col in range(1, 5):
    c = ws2.cell(row=2, column=col)
    c.fill = accent_fill
    c.font = white_bold
    c.alignment = Alignment(horizontal="center", vertical="center")
for feat, wt, src, exp in FEATURE_EXPLANATIONS:
    ws2.append([feat, wt, src, exp])
ws2.append(["TOTAL", "=SUM(B3:B8)", "", "Every university is scored transparently using publicly disclosed indicators."])
ws2.cell(row=9, column=1).font = Font(bold=True)
ws2.cell(row=9, column=2).font = Font(bold=True)
for idx, w in enumerate([34, 14, 26, 70], start=1):
    ws2.column_dimensions[get_column_letter(idx)].width = w
for r in range(3, 10):
    ws2.row_dimensions[r].height = 30
    ws2.cell(row=r, column=4).alignment = Alignment(wrap_text=True, vertical="center")

# Sheet 3: Why Top 5 Are At The Top
ws3 = wb.create_sheet("Top 5 Rationale")
ws3.merge_cells("A1:D1")
ws3["A1"] = "Why the Top 5 Private Universities Lead for an AI-Enabled Campus"
ws3["A1"].fill = navy_fill
ws3["A1"].font = title_font
ws3["A1"].alignment = Alignment(horizontal="center", vertical="center")
ws3.row_dimensions[1].height = 28

ws3.append(["Rank", "University", "Score (/100)", "Strategic Rationale (Public Data)"])
for col in range(1, 5):
    c = ws3.cell(row=2, column=col)
    c.fill = accent_fill
    c.font = white_bold
for item in top5_rationale:
    ws3.append([item["rank"], item["name"], item["score"], item["reason"]])
for idx, w in enumerate([8, 36, 14, 80], start=1):
    ws3.column_dimensions[get_column_letter(idx)].width = w
for r in range(3, 8):
    ws3.row_dimensions[r].height = 46
    ws3.cell(row=r, column=4).alignment = Alignment(wrap_text=True, vertical="center")

xlsx_path = OUT_DIR / "university_scoring_sheet.xlsx"
wb.save(xlsx_path)

# Generate clean ranking chart (exactly top 5 highlighted in green)
short_map = {
    "SRM Institute of Science & Technology (SRMIST)": "SRMIST Chennai",
    "Manipal Academy of Higher Education (MAHE)": "MAHE Manipal",
    "Amrita Vishwa Vidyapeetham": "Amrita Vishwa Vidyapeetham",
    "Thapar Institute of Engineering & Technology": "Thapar (TIET)",
    "KIIT (Kalinga Institute of Industrial Technology)": "KIIT Bhubaneswar",
    "Lovely Professional University (LPU)": "LPU Phagwara",
    "Symbiosis International University": "Symbiosis (SIU)",
    "Siksha 'O' Anusandhan (SOA)": "SOA Bhubaneswar",
    "SASTRA Deemed University": "SASTRA University",
    "Graphic Era (Deemed to be University)": "Graphic Era Univ.",
    "NMIMS (SVKM's Deemed University)": "NMIMS Mumbai",
    "Shiv Nadar Institution of Eminence": "Shiv Nadar IoE",
    "JAIN (Deemed-to-be University)": "JAIN University",
    "Christ (Deemed to be University)": "Christ University",
}
ordered = list(reversed(RAW_UNIVERSITIES))
names = [short_map.get(u["name"], u["name"]).strip() for u in ordered]
scores = [u["total_score"] for u in ordered]
colors = ["#10b981" if u["rank"] <= 5 else "#3b82f6" for u in ordered]

fig, ax = plt.subplots(figsize=(11, 8.5), dpi=160)
fig.patch.set_facecolor("#0f172a")
ax.set_facecolor("#0f172a")
bars = ax.barh(names, scores, color=colors, height=0.68, edgecolor="none")
for bar, sc in zip(bars, scores):
    ax.text(sc + 0.8, bar.get_y() + bar.get_height() / 2, f"{sc:.0f}", va="center", color="#f1f5f9", fontsize=8.5, fontweight="bold")
ax.set_xlim(0, 108)
ax.set_title("Top 25 Private & Deemed Universities in India — AI-Enabled Campus Fit Score (/100)", color="#f8fafc", fontsize=12.5, fontweight="bold", pad=14)
ax.set_xlabel("Composite Fit Score (Green = Top 5 Priority Targets)", color="#94a3b8", fontsize=10)
ax.tick_params(axis="x", colors="#cbd5e1")
ax.tick_params(axis="y", colors="#e2e8f0", labelsize=8.5)
for spine in ("top", "right"):
    ax.spines[spine].set_visible(False)
for spine in ("bottom", "left"):
    ax.spines[spine].set_color("#334155")
ax.grid(axis="x", linestyle="--", alpha=0.2, color="#94a3b8")
plt.tight_layout()
chart_path = OUT_DIR / "university_ranking_chart.png"
plt.savefig(chart_path, facecolor="#0f172a")
plt.close()

print(f"[OK] Generated:\n  - {xlsx_path}\n  - {OUT_DIR / 'university_scoring_sheet.csv'}\n  - {OUT_DIR / 'universities.json'}\n  - {chart_path}")
print("\nTOP 5:")
for t in top5_rationale:
    print(f"  #{t['rank']} {t['name']} -> {t['score']}/100")
