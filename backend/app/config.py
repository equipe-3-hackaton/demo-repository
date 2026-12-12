import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env", interpolate=False)
env = os.getenv
DATA = ROOT / "data"
LOCAL_ONLY = env("PLUME_LOCAL_DB") == "true"
DATABASE = None if LOCAL_ONLY else (env("DATABASE_URL") or env("SUPABASE_DB_URL"))
URL = (env("SUPABASE_URL") or env("NEXT_PUBLIC_SUPABASE_URL") or "").rstrip("/")
KEY = env("SUPABASE_SERVICE_ROLE_KEY")
BUCKET = env("SUPABASE_BUCKET", "story-assets")
AGY = env("AGY_BINARY") or "agy"
CONCURRENT_AGENTS = max(1, min(4, int(env("MAX_CONCURRENT_AGENTS") or 1)))


def provider(kind, default):
    if env("DEMO_MODE") == "true":
        return "demo"
    name = env(kind.upper() + "_PROVIDER") or default
    return {
        "gemini_api": "gemini",
        "mock": "demo",
        "antigravity_cli": "antigravity",
    }.get(name, name)


PROVIDERS = {
    "text": provider("text", env("AGENT_PROVIDER") or "demo"),
    "image": provider("image", "demo"),
    "vision": provider("vision", "demo"),
}
MODELS = {k: env(k.upper() + "_MODEL") or "" for k in PROVIDERS}
GEMINI = env("GEMINI_API_KEY")
FALLBACK = env("ALLOW_PAID_FALLBACK") == "true"
CALL_TIMEOUT = int(env("CALL_TIMEOUT_SECONDS") or env("AGENT_TIMEOUT_SECONDS") or 120)
RUN_TIMEOUT = int(env("RUN_TIMEOUT_SECONDS") or 600)
