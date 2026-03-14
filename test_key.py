"""
Run this to verify your Hugging Face token and find working models.
Usage: python test_key.py
"""
import os
import httpx
from dotenv import load_dotenv

load_dotenv()

token = os.getenv("HF_API_TOKEN", "").strip()

print("=" * 60)
print("  Pitch Visualizer — HF Token Diagnostic")
print("=" * 60)

if not token:
    print("✗ HF_API_TOKEN is not set in .env")
    exit(1)

if not token.startswith("hf_"):
    print(f"✗ Token invalid. Got: {token[:10]}")
    exit(1)

print(f"✓ Token found  : {token[:16]}...")
print(f"✓ Token length : {len(token)} chars")

headers = {
    "Authorization": f"Bearer {token}",
    "Content-Type": "application/json",
}

# ── 1. Check which providers are enabled for your token ──────────────────────
print("\n── Checking enabled providers ──────────────────────────────")
try:
    r = httpx.get(
        "https://router.huggingface.co/v1/models",
        headers=headers,
        timeout=15,
    )
    if r.status_code == 200:
        data = r.json()
        models = data.get("data", [])
        print(f"✓ Router accessible — {len(models)} models listed")
        if models:
            print("  First 10 available models:")
            for m in models[:10]:
                mid = m.get("id", "unknown")
                print(f"    • {mid}")
    else:
        print(f"✗ Router check failed: {r.status_code} — {r.text[:200]}")
except Exception as e:
    print(f"✗ Router error: {e}")

# ── 2. Try chat models across multiple providers ──────────────────────────────
print("\n── Testing chat models ─────────────────────────────────────")

CHAT_MODELS = [
    # Nebius provider
    "meta-llama/Llama-3.1-8B-Instruct",
    "meta-llama/Meta-Llama-3-8B-Instruct",
    # Novita provider
    "meta-llama/Llama-3.2-3B-Instruct",
    # Together provider
    "meta-llama/Llama-3.2-11B-Vision-Instruct",
    # Sambanova provider
    "Meta-Llama-3.1-8B-Instruct",
    # Fireworks provider
    "accounts/fireworks/models/llama-v3p1-8b-instruct",
    # HF native
    "google/gemma-2-2b-it",
    "Qwen/Qwen2.5-7B-Instruct",
    "Qwen/Qwen2.5-3B-Instruct",
    "TinyLlama/TinyLlama-1.1B-Chat-v1.0",
]

working_chat_model = None

for model in CHAT_MODELS:
    try:
        payload = {
            "model": model,
            "messages": [
                {"role": "user", "content": "Say only: OK"}
            ],
            "max_tokens": 5,
        }
        r = httpx.post(
            "https://router.huggingface.co/v1/chat/completions",
            json=payload,
            headers=headers,
            timeout=20,
        )
        if r.status_code == 200:
            reply = r.json()["choices"][0]["message"]["content"].strip()
            print(f"✓ WORKS: {model}  (replied: '{reply}')")
            if not working_chat_model:
                working_chat_model = model
        else:
            err = r.json().get("error", {}).get("message", r.text)[:80]
            print(f"✗ {model[:50]}: {err}")
    except Exception as e:
        print(f"✗ {model[:50]}: {e}")

# ── 3. Image model ────────────────────────────────────────────────────────────
print("\n── Testing image model ─────────────────────────────────────")
try:
    r = httpx.post(
        "https://router.huggingface.co/hf-inference/models/"
        "stabilityai/stable-diffusion-xl-base-1.0",
        json={"inputs": "a red apple on a white table"},
        headers={**headers, "Accept": "image/png"},
        timeout=120,
    )
    if r.status_code == 200:
        print(f"✓ SDXL: OK ({len(r.content) // 1024} KB)")
    else:
        print(f"✗ SDXL: {r.status_code} — {r.text[:200]}")
except Exception as e:
    print(f"✗ SDXL error: {e}")

# ── Summary ───────────────────────────────────────────────────────────────────
print("\n" + "=" * 60)
if working_chat_model:
    print(f"✓ Best chat model: {working_chat_model}")
    print(f"  Set CHAT_MODEL={working_chat_model} in your .env")
else:
    print("✗ No chat model worked.")
    print("  The app will use rule-based prompt enhancement instead.")
    print("  This still works — images will still be generated!")
print("=" * 60)
print("\nRun the app:  uvicorn app.main:app --reload")