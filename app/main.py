from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.routes.storyboard import router

Path("app/static/generated").mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Pitch Visualizer", version="1.0.0")

app.mount("/static", StaticFiles(directory="app/static"), name="static")
app.include_router(router)


@app.on_event("startup")
async def startup_checks():
    try:
        from app.config import get_hf_token
        token = get_hf_token()
        print(f"✓ HF_API_TOKEN loaded: {token[:12]}... ({len(token)} chars)")
    except ValueError as e:
        print(f"✗ Configuration error: {e}")