import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from app import config as cfg
from app.agents.orchestrator import tasks
from app.services.doctor import start_local
from app.api.routes import api, health
from app.repositories.sqlite import tx, migrate


@asynccontextmanager
async def lifespan(app):
    migrate()
    with tx() as db:
        db.query("""update generation_runs set status='interrupted',stage='Interrompu',
                  ended_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') where status in ('queued','running')""")
    local = await asyncio.to_thread(start_local)
    yield
    pending = list(tasks.values())
    for task in pending:
        task.cancel()
    await asyncio.gather(*pending, return_exceptions=True)
    if local and local.poll() is None:
        local.terminate()
        await asyncio.to_thread(local.wait)


app = FastAPI(lifespan=lifespan)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
)
app.include_router(api)
app.get("/health")(health)


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse(
        {"detail": "Données invalides ou incomplètes."}, status_code=422
    )


@app.middleware("http")
async def protect(request: Request, call_next):
    if request.method != "GET" and request.headers.get("origin") not in (
        None,
        str(request.base_url).rstrip("/"),
        "http://127.0.0.1:8000",
        "http://localhost:8000",
        "http://127.0.0.1:5173",
        "http://localhost:5173",
    ):
        return JSONResponse({"detail": "Origine refusée"}, 403)
    if int(request.headers.get("content-length", "0")) > 8_100_000:
        return JSONResponse({"detail": "Fichier trop volumineux"}, 413)
    try:
        return await call_next(request)
    except Exception:
        return JSONResponse(
            {"detail": "Opération impossible. Vérifier make doctor, la configuration."},
            503,
        )


@app.get("/{path:path}")
def spa(path: str):
    root = cfg.ROOT / "frontend/dist"
    item = (root / path).resolve()
    if not item.is_relative_to(root) or path.split("/")[0] in ("api", "health"):
        raise HTTPException(404)
    if item.is_file():
        return FileResponse(item)
    if (root / "index.html").is_file() and "." not in path:
        return FileResponse(root / "index.html")
    raise HTTPException(404, "Exécuter make build")
