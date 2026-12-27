"""
CampusDoc AI — Local On-Device RAG Assistant Web Server.
Run with: python app.py  ->  open http://localhost:8000
"""

from __future__ import annotations

import json
import os
from contextlib import asynccontextmanager
from typing import Optional

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import config
from src.pipeline import CampusRAGPipeline, get_process_ram_mb

pipeline: Optional[CampusRAGPipeline] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global pipeline
    print("=" * 64)
    print("  CampusDoc AI — Starting 100% Local On-Device RAG Assistant")
    print(f"  Document : {config.DOC_TITLE}")
    print(f"  Model    : {config.MODEL_DISPLAY_NAME}")
    print("  Privacy  : 0 cloud API calls | 0 bytes sent externally")
    print("=" * 64)
    pipeline = CampusRAGPipeline(load_llm=True)
    print(f"[Server] Ready at http://127.0.0.1:8000  (RAM: {get_process_ram_mb()} MB)")
    yield


app = FastAPI(
    title="CampusDoc AI (Local On-Device RAG)",
    version="1.0.0",
    lifespan=lifespan,
)


class AskRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=600)
    mode: str = Field(default=config.DEFAULT_RETRIEVAL_MODE)
    top_k: int = Field(default=config.TOP_K, ge=1, le=8)
    use_abstention_gate: bool = Field(default=True)


@app.get("/")
def serve_home():
    return FileResponse(config.STATIC_DIR / "index.html")


@app.get("/api/status")
def api_status():
    return {
        "status": "ready" if pipeline is not None else "initializing",
        "doc_title": config.DOC_TITLE,
        "doc_filename": config.PDF_PATH.name,
        "doc_url": config.DOC_SOURCE_URL,
        "total_pdf_pages": pipeline.retriever.total_pages if pipeline else 0,
        "total_chunks": len(pipeline.retriever.chunks) if pipeline else 0,
        "model": config.MODEL_DISPLAY_NAME,
        "embedding_model": config.EMBEDDING_MODEL_NAME,
        "default_mode": config.DEFAULT_RETRIEVAL_MODE,
        "chunk_size_words": config.CHUNK_SIZE_WORDS,
        "chunk_overlap_words": config.CHUNK_OVERLAP_WORDS,
        "top_k": config.TOP_K,
        "ram_mb": get_process_ram_mb(),
        "cloud_bytes_sent": 0,
        "offline_mode": True,
    }


@app.post("/api/ask")
def api_ask(req: AskRequest):
    if pipeline is None:
        raise HTTPException(status_code=503, detail="Pipeline still initializing.")
    if req.mode not in ("dense", "hybrid"):
        raise HTTPException(status_code=400, detail="mode must be 'dense' or 'hybrid'.")
    try:
        result = pipeline.ask(
            question=req.question.strip(),
            mode=req.mode,
            top_k=req.top_k,
            use_abstention_gate=req.use_abstention_gate,
        )
        return result
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/api/eval")
def api_eval():
    summary_path = config.EVAL_DIR / "summary.json"
    if not summary_path.exists():
        return JSONResponse({"available": False, "message": "Run eval/run_eval.py to populate benchmark results."})
    return {"available": True, **json.loads(summary_path.read_text(encoding="utf-8"))}


@app.get("/api/universities")
def api_universities():
    uni_path = config.DELIVERABLES_DIR / "universities.json"
    if not uni_path.exists():
        return JSONResponse({"available": False, "message": "Run build_universities.py to generate Part C data."})
    return {"available": True, **json.loads(uni_path.read_text(encoding="utf-8"))}


app.mount("/static", StaticFiles(directory=str(config.STATIC_DIR)), name="static")


if __name__ == "__main__":
    # Allow completely offline HuggingFace Hub checks once models are cached locally
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")
