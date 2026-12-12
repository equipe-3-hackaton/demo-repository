"""Lecture seule de la description OpenAPI, aucune ligne métier."""

import re
from functools import lru_cache
import httpx
from app import config as cfg


@lru_cache(maxsize=1)
def inspect():
    key = cfg.env("NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY") or cfg.env(
        "SUPABASE_ANON_KEY"
    )
    if not key or not re.fullmatch(r"https://[a-z0-9-]+\.supabase\.co", cfg.URL):
        return None
    try:
        r = httpx.get(
            cfg.URL + "/rest/v1/",
            headers={"apikey": key, "Accept": "application/openapi+json"},
            timeout=8,
        )
        if r.is_success:
            return dict(
                status=r.status_code,
                public_tables=sorted(r.json().get("definitions", {})),
            )
        # Certains projets réservent la description globale au rôle de service.
        tables = {}
        for name in ("stories", "chapters", "characters", "generation_runs"):
            head = httpx.head(
                cfg.URL + "/rest/v1/" + name + "?select=*&limit=0",
                headers={"apikey": key},
                timeout=4,
            )
            tables[name] = head.status_code
        return dict(status=r.status_code, probes=tables)
    except Exception as e:
        return dict(status=type(e).__name__)


if __name__ == "__main__":
    print(inspect())
