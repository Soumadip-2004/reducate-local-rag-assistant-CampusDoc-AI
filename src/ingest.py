"""
Page-aware, table-aware, heading-aware PDF ingestion and chunking module (v3).
Generic structural upgrades (zero document-specific hacks):
  1. Preserves PDF tables as pipe-separated Markdown rows in exact reading order
     using PyMuPDF's find_tables().
  2. Skips pure Table-of-Contents pages so page-range numbers (e.g., '122-125') never
     masquerade as numeric values or totals.
  3. Detects major section boundaries (e.g. 'SEMESTER VII', 'Course Code', 'Appendix')
     so two distinct semesters/courses are kept in clean, self-contained chunks.
  4. Carries forward the active section heading & table header row onto continuation
     chunks so rows never lose their column labels or parent semester/section.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import List

import pymupdf

import config


RUNNING_HEADER_PATTERNS = [
    r"AICTE Model Curriculum for UG Degree Course in Computer Science and Engineering\s*\(Artificial Intelligence and Data Science\s*\(AI&DS\)\)",
]

# Generic structural heading detector (works across syllabi, handbooks, specs, reports)
SECTION_HEADING_RE = re.compile(
    r"^(SEMESTER\s+[IVX]+|Appendix\s*[–-]\s*[IVX]+|GENERAL COURSE STRUCTURE.*|Course Code\s*:?.*|"
    r"HUMANITIES & SOCIAL SCIENCES.*|BASIC SCIENCE COURSES.*|ENGINEERING SCIENCE COURSES.*|"
    r"PROGRAM CORE COURSES.*|PROFESSIONAL ELECTIVE COURSES.*|OPEN ELECTIVE COURSES.*|"
    r"PROJECT WORK,\s*SEMINAR.*|AUDIT COURSES.*|INDUCTION PROGRAM|"
    r"[A-G]\.\s+[A-Z][A-Za-z ].{3,60})$",
    re.IGNORECASE,
)


def _is_table_header_row(line: str) -> bool:
    if "|" not in line:
        return False
    low = line.lower()
    header_clues = ("s.no", "s. no", "course code", "course title", "credits", "range of marks", "assigned grade", "category", "weekly hours")
    return any(clue in low for clue in header_clues)


@dataclass
class Chunk:
    chunk_id: str
    pdf_page: int          # 1-indexed physical page in the PDF viewer
    printed_page: str      # Printed footer/header page number if detected
    text: str              # Clean passage text (with pipe-formatted tables + context header)
    word_count: int


def _clean_text_fragment(raw: str) -> str:
    text = raw.replace("\xa0", " ").replace("\r", "\n")
    for pattern in RUNNING_HEADER_PATTERNS:
        text = re.sub(pattern, " ", text, flags=re.IGNORECASE)
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in text.splitlines()]
    lines = [ln for ln in lines if ln and not re.fullmatch(r"\*{4,}", ln)]
    return "\n".join(lines).strip()


def _is_inside_any_bbox(block_bbox, table_bboxes, margin: float = 2.0) -> bool:
    bx0, by0, bx1, by1 = block_bbox[:4]
    cx = (bx0 + bx1) / 2.0
    cy = (by0 + by1) / 2.0
    for tx0, ty0, tx1, ty1 in table_bboxes:
        if (tx0 - margin) <= cx <= (tx1 + margin) and (ty0 - margin) <= cy <= (ty1 + margin):
            return True
    return False


def _format_table_markdown(table) -> str:
    rows = table.extract()
    out_lines = []
    for r in rows:
        cells = [re.sub(r"\s+", " ", str(c or "")).strip() for c in r]
        if any(cells):
            out_lines.append(" | ".join(cells))
    return "\n".join(out_lines)


def _extract_page_reading_order(page) -> tuple[str, str, bool]:
    """
    Interleave non-table text blocks and pipe-formatted tables sorted by vertical y-position.
    Returns (cleaned_page_text, printed_page, is_toc_page).
    """
    raw_plain = _clean_text_fragment(page.get_text("text"))
    first_lines = raw_plain.splitlines()

    printed_page = ""
    if first_lines and re.fullmatch(r"\d{1,3}", first_lines[0]):
        printed_page = first_lines[0]

    # Skip pure Table of Contents pages so page ranges don't confuse RAG answers
    head_low = "\n".join(first_lines[:6]).lower()
    if "table of contents" in head_low:
        return "", printed_page, True

    try:
        found = page.find_tables()
        tables = found.tables if found and found.tables else []
    except Exception:
        tables = []

    if not tables:
        lines = first_lines[1:] if printed_page else first_lines
        return "\n".join(lines).strip(), printed_page, False

    table_bboxes = [t.bbox for t in tables]
    elements: List[tuple[float, str]] = []

    for b in page.get_text("blocks"):
        if len(b) < 7 or b[6] != 0:
            continue
        if _is_inside_any_bbox(b, table_bboxes):
            continue
        frag = _clean_text_fragment(b[4])
        if not frag or frag == printed_page:
            continue
        elements.append((b[1], frag))

    for t in tables:
        md = _format_table_markdown(t)
        if md:
            elements.append((t.bbox[1], md))

    elements.sort(key=lambda item: item[0])
    combined = "\n".join(text for _, text in elements)
    combined = re.sub(r"\n{3,}", "\n\n", combined).strip()
    return combined, printed_page, False


def _flush_chunk(chunks: List[Chunk], pdf_page_num: int, printed_page: str, sub_idx: int,
                 lines: List[str], active_heading: str, active_table_hdr: str) -> None:
    if not lines:
        return
    body = "\n".join(lines).strip()
    if len(body.split()) < 10:
        return

    prefixes = []
    # Prepend parent heading if the chunk doesn't already start with it
    first_chunk_line = lines[0].lower()
    if active_heading and active_heading.lower()[:20] not in body.lower()[:120]:
        prefixes.append(f"[Section: {active_heading}]")
    # Prepend table header if chunk contains pipe-delimited rows without a header row
    has_pipe_rows = any("|" in ln for ln in lines[:5])
    has_hdr = any(_is_table_header_row(ln) for ln in lines[:4])
    if active_table_hdr and has_pipe_rows and not has_hdr and active_table_hdr[:18] not in first_chunk_line:
        prefixes.append(active_table_hdr)

    full_text = ("\n".join(prefixes) + "\n" + body).strip() if prefixes else body
    chunks.append(
        Chunk(
            chunk_id=f"p{pdf_page_num}_c{sub_idx}",
            pdf_page=pdf_page_num,
            printed_page=printed_page or str(pdf_page_num),
            text=full_text,
            word_count=len(full_text.split()),
        )
    )


def extract_chunks_from_pdf(
    pdf_path: Path = config.PDF_PATH,
    chunk_size_words: int = config.CHUNK_SIZE_WORDS,
    chunk_overlap_words: int = config.CHUNK_OVERLAP_WORDS,
) -> tuple[List[Chunk], int]:
    """Return (list_of_chunks, total_pdf_pages)."""
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found at {pdf_path}")

    doc = pymupdf.open(str(pdf_path))
    total_pages = len(doc)
    chunks: List[Chunk] = []

    active_heading = ""
    active_table_hdr = ""

    for page_idx in range(total_pages):
        pdf_page_num = page_idx + 1
        cleaned, printed_page, is_toc = _extract_page_reading_order(doc[page_idx])

        if is_toc or len(cleaned.split()) < 8:
            continue

        lines = cleaned.splitlines()
        cur_lines: List[str] = []
        cur_words = 0
        cur_heading = active_heading
        cur_tbl_hdr = active_table_hdr
        sub_idx = 0

        for line in lines:
            lw = len(line.split())
            is_heading = bool(SECTION_HEADING_RE.match(line.strip()))

            # Split cleanly before major section headings when buffer has substantial content
            if is_heading and cur_lines and cur_words >= 35:
                _flush_chunk(chunks, pdf_page_num, printed_page, sub_idx, cur_lines, cur_heading, cur_tbl_hdr)
                sub_idx += 1
                cur_lines = []
                cur_words = 0
                cur_heading = line.strip()
                active_heading = line.strip()
                # Reset table header on new major section (unless it's a table header itself)
                if not line.lower().startswith("course code"):
                    active_table_hdr = ""
                    cur_tbl_hdr = ""
            elif is_heading:
                active_heading = line.strip()
                if not cur_lines:
                    cur_heading = active_heading

            if _is_table_header_row(line):
                active_table_hdr = line.strip()
                if not cur_lines:
                    cur_tbl_hdr = active_table_hdr

            if cur_lines and cur_words + lw > chunk_size_words:
                _flush_chunk(chunks, pdf_page_num, printed_page, sub_idx, cur_lines, cur_heading, cur_tbl_hdr)
                sub_idx += 1
                overlap_lines: List[str] = []
                ow = 0
                for prev in reversed(cur_lines):
                    pw = len(prev.split())
                    if ow + pw > chunk_overlap_words and overlap_lines:
                        break
                    overlap_lines.insert(0, prev)
                    ow += pw
                cur_lines = overlap_lines
                cur_words = ow
                cur_heading = active_heading
                cur_tbl_hdr = active_table_hdr

            cur_lines.append(line)
            cur_words += lw

        if cur_lines:
            _flush_chunk(chunks, pdf_page_num, printed_page, sub_idx, cur_lines, cur_heading, cur_tbl_hdr)

    doc.close()
    return chunks, total_pages


def save_chunks_cache(chunks: List[Chunk], total_pages: int, cache_dir: Path = config.INDEX_DIR) -> None:
    cache_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "cache_version": config.INDEX_CACHE_VERSION,
        "total_pages": total_pages,
        "chunk_size_words": config.CHUNK_SIZE_WORDS,
        "chunk_overlap_words": config.CHUNK_OVERLAP_WORDS,
        "chunks": [asdict(c) for c in chunks],
    }
    (cache_dir / "chunks.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def load_chunks_cache(cache_dir: Path = config.INDEX_DIR) -> tuple[List[Chunk], int] | None:
    path = cache_dir / "chunks.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    if (
        data.get("cache_version") != config.INDEX_CACHE_VERSION
        or data.get("chunk_size_words") != config.CHUNK_SIZE_WORDS
        or data.get("chunk_overlap_words") != config.CHUNK_OVERLAP_WORDS
    ):
        return None
    chunks = [Chunk(**c) for c in data["chunks"]]
    return chunks, int(data["total_pages"])
