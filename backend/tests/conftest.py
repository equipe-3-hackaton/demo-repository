import os

for key in (
    "SUPABASE_DB_URL",
    "DATABASE_URL",
    "SUPABASE_URL",
    "NEXT_PUBLIC_SUPABASE_URL",
    "SUPABASE_SERVICE_ROLE_KEY",
    "GEMINI_API_KEY",
    "GEMINI_FALLBACK_MODEL",
    "MAX_COST_EUR_PER_RUN",
):
    os.environ[key] = ""
for kind in ("TEXT", "VISION", "IMAGE"):
    os.environ[kind + "_PROVIDER"] = "demo"
os.environ.update(
    ALLOW_PAID_FALLBACK="false",
    MAX_ITERATIONS="3",
    SCORE_THRESHOLD="85",
    MAX_CONCURRENT_RUNS="1",
    RUN_TIMEOUT_SECONDS="30",
    CALL_TIMEOUT_SECONDS="10",
)
