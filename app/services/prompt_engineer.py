"""
Prompt engineering for Pitch Visualizer.

Strategy (in order):
  1. LLM via HF router chat completions  — if CHAT_MODEL is configured
  2. Rule-based enhancement              — always works, no LLM needed

Style keywords are appended to every prompt for visual consistency.
"""
from __future__ import annotations

import re
import httpx

from app.config import get_hf_token, get_chat_model

HF_TEXT_URL = "https://router.huggingface.co/v1/chat/completions"

STYLE_DESCRIPTORS: dict[str, str] = {
    "digital_art": (
        "digital art, vibrant colors, detailed illustration, "
        "concept art, trending on ArtStation, 4k"
    ),
    "photorealistic": (
        "photorealistic, 8k UHD, professional photography, "
        "dramatic lighting, shallow depth of field, sharp focus"
    ),
    "watercolor": (
        "watercolor painting, soft brushstrokes, pastel tones, "
        "artistic, loose washes, dreamy atmosphere"
    ),
    "cinematic": (
        "cinematic movie still, anamorphic lens flare, "
        "dramatic chiaroscuro lighting, 35mm film grain, widescreen"
    ),
    "comic": (
        "comic book style, bold ink outlines, dynamic composition, "
        "flat cel-shading, graphic novel panel"
    ),
    "corporate": (
        "clean corporate flat illustration, modern minimal design, "
        "professional, vector style, soft pastel palette"
    ),
}

_SYSTEM = (
    "You are a creative visual director who converts narrative text into "
    "detailed image generation prompts for Stable Diffusion.\n"
    "Rules:\n"
    "- Describe the scene with concrete visual details: setting, lighting, "
    "mood, characters, body language, environment, color palette.\n"
    "- Convert metaphors and abstractions into tangible visual elements.\n"
    "- Write 50-80 words. Return the prompt ONLY — no explanations, "
    "no quotes, no bullet points.\n"
    "- Do NOT include art style or medium words."
)

# ── keyword maps for rule-based enhancement ───────────────────────────────────
_MOOD_MAP = {
    r"\bstruggl|challeng|hard|difficult|fail|crisis\b": (
        "tense atmosphere, dim lighting, frustrated expressions, "
        "cluttered environment"
    ),
    r"\bsuccess|achiev|win|celebrat|happy|joy\b": (
        "bright warm lighting, smiling faces, triumphant mood, "
        "vibrant colors"
    ),
    r"\bteam|collaborat|together|partner|group\b": (
        "people working together around a table, collaborative energy, "
        "diverse team"
    ),
    r"\bdata|dashboard|software|platform|digital|tech\b": (
        "glowing computer screens, data visualizations, modern office, "
        "clean interfaces"
    ),
    r"\bgrowth|increase|rise|expand|scale\b": (
        "upward trend visuals, expanding scene, dynamic movement, "
        "energetic composition"
    ),
    r"\bsave|cost|money|revenue|profit\b": (
        "financial charts rising, coins, professional setting, "
        "confident business people"
    ),
    r"\bfactory|manufactur|machine|equipment|plant\b": (
        "industrial facility, heavy machinery, factory floor, "
        "workers in safety gear"
    ),
    r"\bhospital|doctor|patient|medical|health\b": (
        "clean medical environment, healthcare professionals, "
        "caring atmosphere, hospital setting"
    ),
}


def _rule_based_enhance(segment: str) -> str:
    """
    Build a visual prompt using keyword matching.
    No API call required.
    """
    segment_lower = segment.lower()
    mood_additions: list[str] = []

    for pattern, description in _MOOD_MAP.items():
        if re.search(pattern, segment_lower):
            mood_additions.append(description)

    # Extract key nouns/phrases from the segment (simple heuristic)
    # Remove filler words and keep meaningful content
    cleaned = re.sub(
        r"\b(the|a|an|and|or|but|in|on|at|to|for|of|with|by|from|"
        r"they|their|our|we|it|its|was|were|had|have|has|been|"
        r"within|after|before|during|when|that|this|these|those)\b",
        " ",
        segment_lower,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    base = f"A scene showing {cleaned}"

    if mood_additions:
        base += ", " + ", ".join(mood_additions[:2])
    else:
        base += (
            ", dramatic lighting, rich colors, "
            "detailed environment, cinematic composition"
        )

    return base


def engineer_prompt(segment: str, style: str = "digital_art") -> str:
    """Return an enhanced image-generation prompt for one scene segment."""
    style_suffix = STYLE_DESCRIPTORS.get(
        style, STYLE_DESCRIPTORS["digital_art"]
    )
    chat_model = get_chat_model()

    # ── Strategy 1: LLM via HF router ────────────────────────────────────────
    if chat_model:
        try:
            headers = {
                "Authorization": f"Bearer {get_hf_token()}",
                "Content-Type": "application/json",
            }
            payload = {
                "model": chat_model,
                "messages": [
                    {"role": "system", "content": _SYSTEM},
                    {
                        "role": "user",
                        "content": (
                            "Convert this narrative into a visual image prompt:\n\n"
                            f'"{segment}"'
                        ),
                    },
                ],
                "max_tokens": 120,
                "temperature": 0.75,
            }
            with httpx.Client(timeout=30) as client:
                response = client.post(
                    HF_TEXT_URL, json=payload, headers=headers
                )
                response.raise_for_status()

            base_prompt = (
                response.json()["choices"][0]["message"]["content"]
                .strip()
                .strip('"')
                .strip("'")
            )
            print(f"  [LLM] Prompt engineered via {chat_model}")
            return f"{base_prompt}, {style_suffix}"

        except Exception as e:
            print(f"  [LLM] Failed ({e}), falling back to rule-based.")

    # ── Strategy 2: Rule-based enhancement ───────────────────────────────────
    print("  [Rule-based] Enhancing prompt without LLM.")
    base_prompt = _rule_based_enhance(segment)
    return f"{base_prompt}, {style_suffix}"