"""Serveur UI de test, exclusivement sur le cluster privé, dans un schéma neuf."""

import uuid
import os

for key in (
    "SUPABASE_DB_URL",
    "DATABASE_URL",
    "SUPABASE_URL",
    "NEXT_PUBLIC_SUPABASE_URL",
    "NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY",
    "SUPABASE_SERVICE_ROLE_KEY",
    "GEMINI_API_KEY",
):
    os.environ[key] = ""
for kind in ("TEXT", "VISION", "IMAGE"):
    os.environ[kind + "_PROVIDER"] = "demo"
os.environ.update(MAX_ITERATIONS="3", SCORE_THRESHOLD="85")
from app.repositories import supabase as repo
from app.local import manage
from app.main import app
import uvicorn

if __name__ == "__main__":
    assert not repo.DATABASE
    repo.schema = "test_" + uuid.uuid4().hex
    manage()
    repo.migrate()
    repo.seed()
    uvicorn.run(app, host="127.0.0.1", port=8132)
