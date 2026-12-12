import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env", interpolate=False)
env = os.getenv
DATA = ROOT / "data"
AGY = env("AGY_BINARY") or "agy"
CONCURRENT_AGENTS = max(1, min(4, int(env("MAX_CONCURRENT_AGENTS") or 1)))


def provider(kind, default):
    name = env(kind.upper() + "_PROVIDER") or default
    return {
        "gemini_api": "gemini",
        "mock": "demo",
        "antigravity_cli": "antigravity",
    }.get(name, name)


PROVIDERS = {
    "text": provider("text", env("AGENT_PROVIDER") or "antigravity"),
    "image": provider("image", "demo"),
    "vision": provider("vision", "demo"),
}
MODELS = {k: env(k.upper() + "_MODEL") or "" for k in PROVIDERS}
GEMINI = env("GEMINI_API_KEY")
IMAGE_REQUESTED = PROVIDERS["image"] == "gemini"
if IMAGE_REQUESTED and GEMINI:
    MODELS["image"] = MODELS["image"] or "gemini-nano-banana-3"
elif PROVIDERS["image"] == "drawthings":
    MODELS["image"] = MODELS["image"] or "flux-drawthings"
elif env("PLUME_TEST_FIXTURES") != "1":
    PROVIDERS["image"] = "gallery"
FALLBACK = env("ALLOW_PAID_FALLBACK") == "true"
CALL_TIMEOUT = int(env("CALL_TIMEOUT_SECONDS") or env("AGENT_TIMEOUT_SECONDS") or 120)
RUN_TIMEOUT = int(env("RUN_TIMEOUT_SECONDS") or 600)
TEST_FIXTURES = env("PLUME_TEST_FIXTURES") == "1"
LOCAL_MODEL = env("OLLAMA_MODEL", "ministral-3:8b")
if not TEST_FIXTURES and PROVIDERS["vision"] == "demo":
    PROVIDERS["vision"] = "antigravity"
