"""
Dual-mode local retriever supporting controlled A/B comparison:
  1. "dense"  : Pure FAISS cosine similarity over all-MiniLM-L6-v2 embeddings (Baseline)
  2. "hybrid" : Reciprocal Rank Fusion (RRF) combining FAISS dense + BM25 lexical (Improved)

Why Hybrid RRF? Academic curricula rely heavily on exact course codes (e.g., PC208, EEC402),
acronyms (MOOC, SIP, HSMC), and credit tables where pure embeddings often under-rank exact hits.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import List

import faiss
import numpy as np
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

import config
from src.ingest import Chunk, extract_chunks_from_pdf, load_chunks_cache, save_chunks_cache


STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "in", "on", "at", "to", "for", "of", "with", "by", "from", "as", "into",
    "about", "what", "which", "who", "whom", "whose", "where", "when", "why",
    "how", "does", "do", "did", "can", "could", "will", "would", "should",
    "many", "much", "this", "that", "these", "those", "it", "its", "or", "and",
    "under", "per", "there", "their", "has", "have", "had",
}


def tokenize_for_bm25(text: str) -> List[str]:
    """
    Preserve alphanumeric course codes like 'pc208', 'bs101', 'eec402', 'h-102'
    while lowercasing and dropping common English stopwords.
    """
    tokens = re.findall(r"[a-zA-Z0-9]+(?:-[a-zA-Z0-9]+)?", text.lower())
    return [t for t in tokens if len(t) > 1 and t not in STOPWORDS]


@dataclass
class RetrievedPassage:
    chunk: Chunk
    rank: int
    dense_score: float
    bm25_score: float
    combined_score: float
    mode: str


class LocalRetriever:
    def __init__(
        self,
        pdf_path: Path = config.PDF_PATH,
        cache_dir: Path = config.INDEX_DIR,
        embedding_model_name: str = config.EMBEDDING_MODEL_NAME,
    ) -> None:
        self.pdf_path = pdf_path
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.embedding_model_name = embedding_model_name

        print(f"[Retriever] Loading local embedding model: {embedding_model_name}")
        try:
            # Prefer strictly offline local cache first so startup is instant with zero network retries
            self.embedder = SentenceTransformer(embedding_model_name, local_files_only=True)
        except Exception:
            self.embedder = SentenceTransformer(embedding_model_name)

        cached = load_chunks_cache(cache_dir)
        faiss_path = cache_dir / "dense.faiss"

        if cached is not None and faiss_path.exists():
            self.chunks, self.total_pages = cached
            self.index = faiss.read_index(str(faiss_path))
            print(f"[Retriever] Loaded cached index: {len(self.chunks)} chunks across {self.total_pages} PDF pages")
        else:
            print(f"[Retriever] Indexing PDF: {pdf_path.name} ...")
            self.chunks, self.total_pages = extract_chunks_from_pdf(pdf_path)
            save_chunks_cache(self.chunks, self.total_pages, cache_dir)

            texts = [c.text for c in self.chunks]
            embeddings = self.embedder.encode(
                texts,
                batch_size=32,
                show_progress_bar=False,
                normalize_embeddings=True,
                convert_to_numpy=True,
            ).astype("float32")

            dim = embeddings.shape[1]
            self.index = faiss.IndexFlatIP(dim)  # Inner product == cosine similarity on normalized vectors
            self.index.add(embeddings)
            faiss.write_index(self.index, str(faiss_path))
            print(f"[Retriever] Built & cached FAISS index: {len(self.chunks)} chunks ({dim} dims)")

        # Build fast in-memory BM25 index
        tokenized_corpus = [tokenize_for_bm25(c.text) for c in self.chunks]
        self.bm25 = BM25Okapi(tokenized_corpus)

    def retrieve(
        self,
        query: str,
        top_k: int = config.TOP_K,
        mode: str = config.DEFAULT_RETRIEVAL_MODE,
    ) -> List[RetrievedPassage]:
        if mode not in ("dense", "hybrid"):
            raise ValueError(f"Unsupported retrieval mode: {mode}")

        q_emb = self.embedder.encode(
            [query],
            normalize_embeddings=True,
            convert_to_numpy=True,
        ).astype("float32")

        pool = min(config.CANDIDATE_POOL, len(self.chunks))
        dense_scores_arr, dense_idxs_arr = self.index.search(q_emb, pool)
        dense_score_map = {
            int(idx): float(score)
            for idx, score in zip(dense_idxs_arr[0], dense_scores_arr[0])
            if idx >= 0
        }

        # Compute BM25 scores for full corpus (fast for ~200-500 chunks)
        q_tokens = tokenize_for_bm25(query)
        bm25_all = self.bm25.get_scores(q_tokens) if q_tokens else np.zeros(len(self.chunks))

        if mode == "dense":
            ranked = sorted(dense_score_map.items(), key=lambda x: x[1], reverse=True)[:top_k]
            return [
                RetrievedPassage(
                    chunk=self.chunks[idx],
                    rank=rank + 1,
                    dense_score=round(score, 4),
                    bm25_score=round(float(bm25_all[idx]), 4),
                    combined_score=round(score, 4),
                    mode="dense",
                )
                for rank, (idx, score) in enumerate(ranked)
            ]

        # Hybrid Reciprocal Rank Fusion (RRF)
        dense_ranked_idxs = [int(i) for i in dense_idxs_arr[0] if i >= 0]
        bm25_ranked_idxs = [int(i) for i in np.argsort(bm25_all)[::-1][:pool] if bm25_all[i] > 0]

        dense_ranks = {idx: r + 1 for r, idx in enumerate(dense_ranked_idxs)}
        bm25_ranks = {idx: r + 1 for r, idx in enumerate(bm25_ranked_idxs)}

        candidate_set = set(dense_ranked_idxs) | set(bm25_ranked_idxs)
        rrf_scores = {}
        for idx in candidate_set:
            d_part = config.DENSE_WEIGHT / (config.RRF_K + dense_ranks[idx]) if idx in dense_ranks else 0.0
            b_part = config.BM25_WEIGHT / (config.RRF_K + bm25_ranks[idx]) if idx in bm25_ranks else 0.0
            rrf_scores[idx] = d_part + b_part

        top_indices = sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)[:top_k]

        results: List[RetrievedPassage] = []
        for rank, (idx, rrf_val) in enumerate(top_indices):
            d_score = dense_score_map.get(idx)
            if d_score is None:
                # Reconstruct exact cosine score from FAISS vector if candidate came purely from BM25
                vec = self.index.reconstruct(idx)
                d_score = float(np.dot(q_emb[0], vec))
            results.append(
                RetrievedPassage(
                    chunk=self.chunks[idx],
                    rank=rank + 1,
                    dense_score=round(d_score, 4),
                    bm25_score=round(float(bm25_all[idx]), 4),
                    combined_score=round(rrf_val, 5),
                    mode="hybrid",
                )
            )
        return results
