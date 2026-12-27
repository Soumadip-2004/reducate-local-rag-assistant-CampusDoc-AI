"""
Central configuration for CampusDoc AI (Local On-Device RAG Assistant).
Every tunable parameter lives here so experiments stay clean and reproducible.
"""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = BASE_DIR / "models"
INDEX_DIR = BASE_DIR / "index_cache"
EVAL_DIR = BASE_DIR / "eval"
DELIVERABLES_DIR = BASE_DIR / "deliverables"
STATIC_DIR = BASE_DIR / "static"

# Source document (157-page official AICTE B.Tech AI & DS Model Curriculum)
PDF_PATH = DATA_DIR / "AICTE_BTech_AI_DS_Curriculum.pdf"
DOC_TITLE = "AICTE Model Curriculum — B.Tech CSE (AI & Data Science)"
DOC_SOURCE_URL = "https://www.aicte.gov.in/sites/default/files/CS%20(AIDS).pdf"

# Open-source small language model (< 4B params): Qwen2.5-1.5B-Instruct (1.54B, Apache 2.0)
MODEL_REPO_ID = "Qwen/Qwen2.5-1.5B-Instruct-GGUF"
MODEL_FILENAME = "qwen2.5-1.5b-instruct-q4_k_m.gguf"
MODEL_PATH = MODELS_DIR / MODEL_FILENAME
MODEL_DISPLAY_NAME = "Qwen2.5-1.5B-Instruct (Q4_K_M, 1.54B params)"

# Local embedding model (lightweight, fast CPU inference, ~90 MB)
EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

# Chunking settings (kept IDENTICAL across Baseline and Improved experiments)
CHUNK_SIZE_WORDS = 260
CHUNK_OVERLAP_WORDS = 40
INDEX_CACHE_VERSION = 3      # v3: heading-aware splits + table-header/section carry-forward

# Retrieval settings
TOP_K = 4
CANDIDATE_POOL = 20          # Pool fetched from each retriever before RRF fusion
RRF_K = 60                   # Standard Reciprocal Rank Fusion constant
DENSE_WEIGHT = 0.65          # Semantic-first RRF sweet spot (avoids noisy rare-token overrides)
BM25_WEIGHT = 0.35

# Abstention / Anti-Hallucination Gate
# If the best dense cosine similarity falls below this threshold, refuse to guess.
MIN_DENSE_SCORE_THRESHOLD = 0.30
# In hybrid mode, also allow exact lexical/course-code hits if dense is borderline
MIN_BM25_OVERRIDE_SCORE = 8.0
MIN_DENSE_WITH_BM25 = 0.22

# LLM inference settings (tuned for 8 GB RAM CPU-only laptops)
LLM_CTX_SIZE = 3072
LLM_MAX_TOKENS = 200
LLM_TEMPERATURE = 0.0        # Deterministic for reproducible evaluation
LLM_THREADS = 6              # Tuned for Intel hybrid laptop CPUs (avoids E-core stall)

# Default retrieval mode ("dense" or "hybrid")
DEFAULT_RETRIEVAL_MODE = "hybrid"
