"""
FastAPI routes.

GET  /              → Serves the single-page UI.
POST /api/generate  → Server-Sent Events stream, one JSON event per panel.
GET  /api/styles    → Returns available visual styles.
"""
from __future__ import annotations

import json

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, field_validator

from app.services.image_generator import generate_image
from app.services.prompt_engineer import STYLE_DESCRIPTORS, engineer_prompt
from app.services.segmenter import segment_text

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


class GenerateRequest(BaseModel):
    text: str
    style: str = "digital_art"

    @field_validator("text")
    @classmethod
    def text_not_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("text must not be empty")
        return v

    @field_validator("style")
    @classmethod
    def style_must_be_valid(cls, v: str) -> str:
        if v not in STYLE_DESCRIPTORS:
            return "digital_art"
        return v


def _sse(payload: dict) -> str:
    return f"data: {json.dumps(payload)}\n\n"


def _safe_error(raw: str) -> str:
    msg = raw.lower()
    if "401" in msg or "unauthorized" in msg:
        return (
            "Hugging Face token is invalid. "
            "Check HF_API_TOKEN in your .env file."
        )
    if "503" in msg or "loading" in msg:
        return (
            "Model is still loading on Hugging Face. "
            "Wait 20–30 seconds and try again."
        )
    if "429" in msg or "rate" in msg:
        return "Rate limit hit. Please wait a moment and try again."
    if "content" in msg or "safety" in msg:
        return "Image blocked by safety filter. Try rephrasing."
    return f"Generation failed: {raw[:120]}"


@router.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@router.get("/api/styles")
async def get_styles():
    style_labels = {
        "digital_art": "Digital Art",
        "photorealistic": "Photorealistic",
        "cinematic": "Cinematic",
        "watercolor": "Watercolor",
        "comic": "Comic Book",
        "corporate": "Corporate Illustration",
    }
    return JSONResponse(
        [{"value": k, "label": style_labels[k]} for k in STYLE_DESCRIPTORS]
    )


@router.post("/api/generate")
async def generate_storyboard(body: GenerateRequest):
    async def event_stream():
        segments = segment_text(body.text)
        total = len(segments)

        yield _sse({"type": "start", "total": total})

        for i, segment in enumerate(segments):
            try:
                enhanced_prompt = engineer_prompt(segment, body.style)
                yield _sse({"type": "loading", "index": i, "segment": segment})

                image_url = generate_image(enhanced_prompt)
                yield _sse(
                    {
                        "type": "panel",
                        "index": i,
                        "segment": segment,
                        "prompt": enhanced_prompt,
                        "image_url": image_url,
                    }
                )

            except Exception as exc:
                yield _sse(
                    {
                        "type": "error",
                        "index": i,
                        "message": _safe_error(str(exc)),
                        "raw": str(exc),
                    }
                )

        yield _sse({"type": "complete", "total": total})

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )