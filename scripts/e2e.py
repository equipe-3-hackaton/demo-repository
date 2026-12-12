"""Parcours navigateur sur un fichier SQLite temporaire, sans appel externe."""

from pathlib import Path
import tempfile
import os

for kind in ("TEXT", "VISION", "IMAGE"):
    os.environ[kind + "_PROVIDER"] = "demo"
os.environ.update(
    PLUME_TEST_FIXTURES="1",
    MAX_ITERATIONS="3",
    SCORE_THRESHOLD="85",
    ALLOW_PAID_FALLBACK="false",
    GEMINI_API_KEY="",
)
from app import config
from app.main import app
from app.repositories.sqlite import migrate, seed
import uvicorn

if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        config.DATA = Path(folder)
        migrate()
        seed()
        uvicorn.run(app, host="127.0.0.1", port=8132)
