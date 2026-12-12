import os
import shutil
import subprocess
import threading
import time
from datetime import datetime
from app import config as cfg
from app.providers import antigravity, ollama
from app.repositories.sqlite import tx

_lock = threading.Lock()
_checked = 0
_quota = None


def current_quota():
    global _checked, _quota
    if cfg.PROVIDERS["text"] != "antigravity" or cfg.TEST_FIXTURES:
        return None
    with _lock:
        if time.time() >= _checked:
            _quota = antigravity.quota()
            _checked = time.time() + (120 if _quota else 15)
            if _quota and _quota.get("reset"):
                try:
                    _checked = min(
                        _checked, datetime.fromisoformat(_quota["reset"]).timestamp()
                    )
                except ValueError:
                    pass
        return _quota


def use_local(quota):
    return cfg.PROVIDERS["text"] == "ollama" or bool(
        quota
        and cfg.LOCAL_MODEL
        and (
            quota["remaining"] <= 0
            or (quota.get("window") == "weekly" and quota["remaining"] < 0.05)
        )
    )


def start_local():
    """Start an owned loopback server only if needed. No model downloads."""
    if (
        not use_local(current_quota())
        or ollama.available() is not None
        or not shutil.which("ollama")
    ):
        return None
    env = dict(
        antigravity.cli_env(), OLLAMA_HOST="127.0.0.1:11434", OLLAMA_NO_CLOUD="1"
    )
    if os.getenv("OLLAMA_MODELS"):
        env["OLLAMA_MODELS"] = os.environ["OLLAMA_MODELS"]
    try:
        proc = subprocess.Popen(
            ["ollama", "serve"],
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except OSError:
        return None
    for _ in range(25):
        if proc.poll() is not None or ollama.available() is not None:
            break
        time.sleep(0.2)
    return proc


def health():
    return diagnostic()


def diagnostic():
    cli = bool(shutil.which(cfg.AGY))
    quota = current_quota()
    providers = cfg.PROVIDERS.copy()
    models = cfg.MODELS.copy()
    errors = []
    if use_local(quota):
        model = cfg.LOCAL_MODEL if quota else models["text"] or cfg.LOCAL_MODEL
        providers["text"] = "ollama"
        models["text"] = model
        if providers["vision"] == "antigravity" and not cfg.env("VISION_PROVIDER"):
            providers["vision"] = "ollama"
            models["vision"] = model
    elif quota and quota["remaining"] <= 0:
        errors.append("Quota Antigravity épuisé.")
    if "ollama" in providers.values():
        installed = ollama.available()
        if installed is None:
            errors.append("Ollama indisponible. Lancer ollama serve.")
        elif any(
            models[k] not in installed for k, p in providers.items() if p == "ollama"
        ):
            errors.append("Modèle absent sur ce Mac. Vérifier ollama list.")
    connected = ready = False
    try:
        with tx() as db:
            connected = bool(db.one("select 1"))
            ready = bool(
                db.one(
                    "select exists(select 1 from sqlite_master where type='table' and name='stories') as ok"
                )["ok"]
            )
    except Exception:
        pass
    for kind, p in providers.items():
        valid = (
            ["gallery", "gemini", "drawthings"]
            if kind == "image"
            else ["gemini", "ollama", "antigravity"]
        )
        if cfg.TEST_FIXTURES:
            valid.append("demo")
        if (
            p not in valid
            or (p == "antigravity" and not cli)
            or (p in ("gemini", "ollama") and not models[kind])
        ):
            errors.append("Fournisseur ou modèle invalide • " + kind)
        if p == "gemini" and not cfg.GEMINI:
            errors.append("Clé Gemini absente")
    return dict(
        database=connected,
        storage_mode="sqlite",
        seed_ready=ready,
        agy=cli,
        quota=quota,
        models=models,
        providers=providers,
        gemini_key=bool(cfg.GEMINI),
        image_requested=cfg.IMAGE_REQUESTED,
        paid_fallback=cfg.FALLBACK,
        errors=sorted(set(errors)),
    )
