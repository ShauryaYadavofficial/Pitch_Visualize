"""
Calls Stable Diffusion XL via HuggingFace router (free tier),
saves the image locally under app/static/generated/,
and returns a browser-accessible URL path.
"""
from __future__ import annotations

import uuid
from pathlib import Path

import httpx

from app.config import get_hf_token

HF_IMAGE_URL = (
    "https://router.huggingface.co/hf-inference/models/"
    "stabilityai/stable-diffusion-xl-base-1.0"
)

GENERATED_DIR = Path("app/static/generated")
GENERATED_DIR.mkdir(parents=True, exist_ok=True)


def generate_image(prompt: str) -> str:
    """
    Generate one image via HF router SDXL and persist locally.
    Returns static URL path e.g. '/static/generated/abc123.png'.
    """
    headers = {
        "Authorization": f"Bearer {get_hf_token()}",
        "Accept": "image/png",
    }
    payload = {
        "inputs": prompt,
        "parameters": {
            "num_inference_steps": 30,
            "guidance_scale": 7.5,
            "width": 1024,
            "height": 1024,
        },
    }

    with httpx.Client(timeout=120) as client:
        response = client.post(HF_IMAGE_URL, json=payload, headers=headers)

        if response.status_code == 503:
            try:
                wait = response.json().get("estimated_time", 20)
            except Exception:
                wait = 20
            raise RuntimeError(
                f"Model is loading (~{int(wait)}s). "
                "Please wait and try again."
            )

        if response.status_code == 410:
            raise RuntimeError(
                "Hugging Face endpoint moved. "
                "Make sure you are using router.huggingface.co."
            )

        response.raise_for_status()

        filename = f"{uuid.uuid4().hex}.png"
        filepath = GENERATED_DIR / filename
        filepath.write_bytes(response.content)

    return f"/static/generated/{filename}"