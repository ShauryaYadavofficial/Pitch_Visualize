"""
Splits narrative text into scene segments.

Strategy:
  1. NLTK sentence tokenization (primary).
  2. Clause splitting on ; — and capital-letter commas (fallback).
  3. Returns whatever sentences exist if still below min_segments.
"""

from __future__ import annotations

import re

import nltk

nltk.download("punkt", quiet=True)
nltk.download("punkt_tab", quiet=True)


def segment_text(text: str, min_segments: int = 3) -> list[str]:
    text = text.strip()
    if not text:
        return []

    sentences: list[str] = nltk.sent_tokenize(text)
    sentences = [s.strip() for s in sentences if s.strip()]

    if len(sentences) >= min_segments:
        return sentences

    # Clause-level fallback
    expanded: list[str] = []
    for sentence in sentences:
        parts = re.split(r"[;—]|,\s+(?=[A-Z])", sentence)
        parts = [p.strip() for p in parts if p.strip()]
        expanded.extend(parts if len(parts) > 1 else [sentence])

    return expanded if len(expanded) >= min_segments else sentences