import subprocess
from app import config as cfg
from app.repositories.supabase import tx


from app.services.supabase_probe import inspect


def health():
    result = diagnostic()
    if not cfg.DATABASE and not cfg.LOCAL_ONLY:
        probe = inspect()
        if probe:
            result["supabase_rest_status"] = probe["status"]
            result["supabase_expected_tables"] = probe.get("probes", {})
    return result


def diagnostic():
    try:
        cli = (
            subprocess.run(
                [cfg.AGY, "--version"], capture_output=True, timeout=4
            ).returncode
            == 0
        )
    except (OSError, subprocess.TimeoutExpired):
        cli = False
    connected = ready = False
    try:
        with tx() as db:
            connected = bool(db.one("select 1"))
            ready = bool(
                db.one("select to_regclass('stories') is not null as ok")["ok"]
            )
    except Exception:
        pass
    errors = []
    for kind, p in cfg.PROVIDERS.items():
        valid = {
            "text": ["demo", "gemini", "ollama", "antigravity"],
            "vision": ["demo", "gemini", "antigravity"],
            "image": ["demo", "gemini"],
        }
        if (
            p not in valid[kind]
            or (p == "antigravity" and not cli)
            or (p in ("gemini", "ollama") and not cfg.MODELS[kind])
        ):
            errors.append("Fournisseur ou modèle invalide • " + kind)
        if p == "gemini" and not cfg.GEMINI:
            errors.append("Clé Gemini absente")
    if cfg.PROVIDERS["image"] == "gemini":
        if (
            not (cfg.env("IMAGE_MAX_REFERENCES") or "").isdigit()
            or int(cfg.env("IMAGE_MAX_REFERENCES")) < 1
        ):
            errors.append("Définir IMAGE_MAX_REFERENCES")
        if cfg.PROVIDERS["vision"] != "gemini":
            errors.append("Configurer Gemini Vision pour contrôler les images générées")
    if cfg.DATABASE and not (cfg.URL and cfg.KEY):
        errors.append("Supabase Storage non configuré")
    return dict(
        database=connected,
        storage_mode="supabase" if cfg.DATABASE else "postgres_local",
        seed_ready=ready,
        supabase=connected if cfg.DATABASE else None,
        agy=cli,
        providers=cfg.PROVIDERS,
        gemini_key=bool(cfg.GEMINI),
        paid_fallback=cfg.FALLBACK,
        errors=sorted(set(errors)),
    )
