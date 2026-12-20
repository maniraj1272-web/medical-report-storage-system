"""MediBridge AI Microservice wrapper (re-exports core AI/OCR pipeline for standalone deployment)."""
from __future__ import annotations

import os
from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(
    title="MediBridge AI & OCR Service",
    version="0.1.0",
    description="Modular AI/OCR/RAG service supporting mock, Gemini, OpenAI, and local LLM providers.",
)


class TextAnalyzeRequest(BaseModel):
    text: str
    fallback_category: str = "other"


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": "medibridge-ai",
        "provider": os.getenv("AI_PROVIDER", "mock"),
        "allow_external_ai_for_phi": os.getenv("ALLOW_EXTERNAL_AI_FOR_PHI", "false") == "true",
    }


@app.post("/v1/extract")
def extract(req: TextAnalyzeRequest) -> dict[str, Any]:
    # Lightweight standalone entry point; full pipeline lives in services/api/app/services/ocr_ai.py
    import sys
    from pathlib import Path

    api_path = Path(__file__).resolve().parents[2] / "api"
    if str(api_path) not in sys.path:
        sys.path.insert(0, str(api_path))
    from app.services.ocr_ai import extract_structured_medical_info

    return extract_structured_medical_info(req.text, req.fallback_category)
