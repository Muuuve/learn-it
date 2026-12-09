from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.routes import api_router
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(title="Learn It API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(api_router, prefix="/api")

media_root = Path(settings.media_root)
media_root.mkdir(parents=True, exist_ok=True)
(Path(settings.certificates_root)).mkdir(parents=True, exist_ok=True)
for sub in ("courses", "teachers", "materials"):
    (media_root / sub).mkdir(parents=True, exist_ok=True)

app.mount("/media", StaticFiles(directory=str(media_root)), name="media")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
