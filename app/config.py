import os
from dotenv import load_dotenv

load_dotenv()


def get_hf_token() -> str:
    key = os.getenv("HF_API_TOKEN", "").strip()
    if not key:
        raise ValueError(
            "HF_API_TOKEN is not set. "
            "Please add it to your .env file."
        )
    if key == "hf_your_token_here":
        raise ValueError(
            "HF_API_TOKEN is still the placeholder. "
            "Replace it with your real Hugging Face token."
        )
    if not key.startswith("hf_"):
        raise ValueError(
            f"HF_API_TOKEN looks invalid (should start with 'hf_'). "
            f"Got: {key[:10]}..."
        )
    return key


def get_chat_model() -> str:
    """
    Returns the configured chat model name.
    Empty string means use rule-based fallback (no LLM).
    """
    return os.getenv("CHAT_MODEL", "").strip()