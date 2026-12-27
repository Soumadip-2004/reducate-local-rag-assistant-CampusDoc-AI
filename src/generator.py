"""
Fully local LLM generator using Qwen2.5-1.5B-Instruct (Q4_K_M GGUF) via llama-cpp-python.
Zero cloud calls, zero API keys, runs comfortably on 8 GB RAM CPU-only laptops.
"""

from __future__ import annotations

from pathlib import Path
from typing import List

from llama_cpp import Llama

import config
from src.retriever import RetrievedPassage


SYSTEM_PROMPT = (
    "You are an accurate academic assistant answering questions about the AICTE B.Tech CSE "
    "(Artificial Intelligence & Data Science) Model Curriculum using the provided document excerpts. "
    "Tables use '|' to separate columns (e.g. Course Code | Title | Hours | L | T | P | C).\n"
    "Rules:\n"
    "1. Answer directly and completely in 1-4 concise sentences using ONLY facts from the excerpts. "
    "If a question asks about two items or parts (e.g., count AND credits, or two listed electives/courses), "
    "check every excerpt and explicitly report BOTH parts separately (never confuse a value of 0 in one column with another).\n"
    "2. Read pipe-separated table rows carefully, matching each column header (like L, T, P, Credits, or Grade).\n"
    "3. Always cite the PDF page number inline like [PDF p.15].\n"
    "4. Only if NONE of the excerpts contain the answer, respond: "
    "\"I cannot find this information in the provided document.\""
)

REFUSAL_TEXT = (
    "I cannot find this information in the provided document. "
    "To prevent hallucination, this on-device assistant only answers questions directly supported by the AICTE AI & DS curriculum PDF."
)


class LocalGenerator:
    def __init__(self, model_path: Path = config.MODEL_PATH) -> None:
        if not model_path.exists():
            raise FileNotFoundError(
                f"Local model not found at {model_path}. Run `python download_model.py` first."
            )
        print(f"[Generator] Loading local LLM: {model_path.name} (CPU threads={config.LLM_THREADS})")
        self.llm = Llama(
            model_path=str(model_path),
            n_ctx=config.LLM_CTX_SIZE,
            n_threads=config.LLM_THREADS,
            n_batch=512,
            verbose=False,
        )
        print("[Generator] Local LLM ready (100% offline).")

    def build_context(self, passages: List[RetrievedPassage]) -> str:
        blocks = []
        for i, p in enumerate(passages, start=1):
            snippet = p.chunk.text[:2400]
            blocks.append(
                f"[Excerpt {i} | PDF p.{p.chunk.pdf_page}]\n{snippet}"
            )
        return "\n\n---\n\n".join(blocks)

    def generate(self, query: str, passages: List[RetrievedPassage]) -> str:
        context = self.build_context(passages)
        user_msg = (
            f"Excerpts:\n{context}\n\n"
            f"Question: {query}\n\n"
            "Provide the exact answer from the excerpts above with [PDF p.X] citation:"
        )

        response = self.llm.create_chat_completion(
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_msg},
            ],
            temperature=config.LLM_TEMPERATURE,
            max_tokens=config.LLM_MAX_TOKENS,
            stop=["<|im_end|>", "<|endoftext|>"],
        )
        return response["choices"][0]["message"]["content"].strip()
