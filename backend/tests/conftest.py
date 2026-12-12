import os

for key in (
    "GEMINI_API_KEY",
    "GEMINI_FALLBACK_MODEL",
    "MAX_COST_EUR_PER_RUN",
):
    os.environ[key] = ""
for kind in ("TEXT", "VISION", "IMAGE"):
    os.environ[kind + "_PROVIDER"] = "demo"
os.environ.update(
    PLUME_TEST_FIXTURES="1",
    ALLOW_PAID_FALLBACK="false",
    MAX_ITERATIONS="3",
    SCORE_THRESHOLD="85",
    MAX_CONCURRENT_RUNS="1",
    RUN_TIMEOUT_SECONDS="30",
    CALL_TIMEOUT_SECONDS="10",
)
