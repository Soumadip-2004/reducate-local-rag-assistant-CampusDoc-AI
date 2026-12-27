"""
End-to-end local RAG pipeline with:
  - Retrieval mode toggle ("dense" vs "hybrid")
  - Similarity-based abstention gate (anti-hallucination shield)
  - Full telemetry: latency breakdown, process RAM (MB), confidence tier, exact page citations
"""

from __future__ import annotations

import os
import time
from typing import Any, Dict, List

import psutil

import config
from src.generator import LocalGenerator, REFUSAL_TEXT
from src.retriever import LocalRetriever, RetrievedPassage


def get_process_ram_mb() -> float:
    return round(psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024), 1)


class CampusRAGPipeline:
    def __init__(self, load_llm: bool = True) -> None:
        self.retriever = LocalRetriever()
        self.generator = LocalGenerator() if load_llm else None
        self.baseline_ram_mb = get_process_ram_mb()

    def _confidence_and_gate(self, passages: List[RetrievedPassage], mode: str) -> tuple[str, bool]:
        if not passages:
            return "LOW", True
        best_dense = max(p.dense_score for p in passages)
        best_bm25 = max(p.bm25_score for p in passages)

        # In hybrid mode, strong lexical hits (e.g. exact course codes) can rescue borderline dense matches
        if mode == "hybrid" and best_bm25 >= config.MIN_BM25_OVERRIDE_SCORE and best_dense >= config.MIN_DENSE_WITH_BM25:
            abstain = False
        else:
            abstain = best_dense < config.MIN_DENSE_SCORE_THRESHOLD

        if abstain:
            confidence = "LOW"
        elif best_dense >= 0.50 or (mode == "hybrid" and best_bm25 >= 14.0):
            confidence = "HIGH"
        else:
            confidence = "MEDIUM"
        return confidence, abstain

    def ask(
        self,
        question: str,
        mode: str = config.DEFAULT_RETRIEVAL_MODE,
        top_k: int = config.TOP_K,
        use_abstention_gate: bool = True,
    ) -> Dict[str, Any]:
        t0 = time.perf_counter()
        passages = self.retriever.retrieve(question, top_k=top_k, mode=mode)
        t_retrieval = time.perf_counter() - t0

        confidence, should_abstain = self._confidence_and_gate(passages, mode)
        abstained = False

        t1 = time.perf_counter()
        if use_abstention_gate and should_abstain:
            answer = REFUSAL_TEXT
            abstained = True
        else:
            if self.generator is None:
                raise RuntimeError("Generator LLM is not loaded.")
            answer = self.generator.generate(question, passages)
            if "cannot find this information" in answer.lower():
                abstained = True
        t_generation = time.perf_counter() - t1

        total_time = round(t_retrieval + t_generation, 2)
        ram_mb = get_process_ram_mb()

        citations = [
            {
                "rank": p.rank,
                "chunk_id": p.chunk.chunk_id,
                "pdf_page": p.chunk.pdf_page,
                "printed_page": p.chunk.printed_page,
                "dense_score": p.dense_score,
                "bm25_score": p.bm25_score,
                "combined_score": p.combined_score,
                "text": p.chunk.text,
            }
            for p in passages
        ]

        return {
            "question": question,
            "answer": answer,
            "mode": mode,
            "confidence": confidence,
            "abstained": abstained,
            "pages_cited": sorted({p.chunk.pdf_page for p in passages}),
            "citations": citations,
            "telemetry": {
                "retrieval_ms": round(t_retrieval * 1000, 1),
                "generation_s": round(t_generation, 2),
                "total_s": total_time,
                "ram_mb": ram_mb,
                "cloud_bytes_sent": 0,
                "model": config.MODEL_DISPLAY_NAME,
            },
        }
