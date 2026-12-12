import json
from app import config as cfg


def estimate(model, usage):
    path = cfg.ROOT / (cfg.env("PRICE_CONFIG_PATH") or "config/prices.json")
    try:
        price = json.loads(path.read_text())[model]
        if (
            not price["date"]
            or usage.get("cache_read_tokens")
            or usage.get("images", 0) > 1
        ):
            return None
        if usage.get("images"):
            return (
                usage["images"] * float(price["per_image_eur"])
                + usage["input_tokens"] * float(price["input_eur"]) / 1e6
            )
        return (
            usage["input_tokens"] * float(price["input_eur"])
            + (usage["output_tokens"] + (usage.get("thinking_tokens") or 0))
            * float(price["output_eur"])
        ) / 1e6
    except (OSError, ValueError, TypeError, KeyError):
        return None


def total(calls):
    values = [c["estimated_eur"] for c in calls]
    return round(sum(values), 8) if values and None not in values else None
