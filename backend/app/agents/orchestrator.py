import asyncio
import time
from fastapi import HTTPException
from app import config as cfg
from app.providers.base import Task
from app.providers.antigravity import ProviderError
from app.repositories.sqlite import tx, state
from app.services.vocabulary import adapt
from app.agents import architect, writer, illustrator, reviewer

queue = asyncio.Semaphore(int(cfg.env("MAX_CONCURRENT_RUNS") or 1))
tasks = {}


def enqueue(db, sid, body, runtime=None):
    story = state(db, sid)
    if (
        body.expected_revision is not None
        and body.expected_revision != story["revision"]
    ):
        raise HTTPException(409, "Cette histoire a évolué. Ouvrez la dernière lettre.")
    if story["current_chapter"] >= 12:
        raise HTTPException(409, "Saison terminée")
    if db.one(
        "select id from generation_runs where story_id=:sid and status in ('queued','running')",
        sid=sid,
    ):
        raise HTTPException(409, "Une génération est déjà en cours")
    story["profile"] = adapt(story["profile"], body.feedback)
    if body.length:
        story["profile"]["length"] = body.length
    return db.insert(
        "generation_runs",
        story_id=sid,
        number=story["current_chapter"] + 1,
        base_revision=story["revision"],
        request=dict(
            body.model_dump(),
            providers=runtime["providers"] if runtime else cfg.PROVIDERS,
            models=runtime["models"] if runtime else cfg.MODELS,
        ),
        snapshot=story,
        status="queued",
        stage="En attente",
    )


def update(rid, stage, attempt=0, status="running", error=None, selected=None):
    with tx() as db:
        db.query(
            """update generation_runs set stage=:stage,status=:status,attempt=max(attempt,:attempt),
              ended_at=case when :status='running' then null else strftime('%Y-%m-%dT%H:%M:%fZ','now') end,error=:error,selected_id=:selected
              where id=:id and status in ('queued','running')""",
            stage=stage,
            status=status,
            attempt=attempt,
            error=error,
            selected=selected,
            id=rid,
        )


async def generate(run):
    req = run["request"]
    task = Task(run["id"], req["providers"], req["models"])
    ctx = dict(story=run["snapshot"], choice=req["choice"], issues=[])
    target = ctx["story"]["profile"]["length"]
    ctx["writing"] = dict(
        target_words=target,
        minimum_words=int(0.85 * target),
        maximum_words=int(1.20 * target),
        chapter=run["number"],
    )
    best = fallback = None
    assets = []
    for attempt in range(1, req["max_iterations"] + 1):
        start = time.monotonic()
        task.attempt = attempt
        targets = {i["target"] for i in ctx["issues"]}
        if not targets or "architect" in targets:
            update(task.id, "Scénariste", attempt)
            ctx["plan"] = await architect.plan(task, ctx)
        if not targets or targets & {"architect", "writer"}:
            update(task.id, "Rédacteur", attempt)
            ctx["draft"] = await writer.write(task, ctx)
        update(
            task.id,
            "Galerie" if task.providers["image"] == "gallery" else "Illustrateur",
            attempt,
        )
        assets = await illustrator.illustrate(task, ctx, assets)
        update(task.id, "Critique", attempt)
        report = await reviewer.review(task, ctx, assets)
        report["passed"] = report["safe"] and report["total"] >= req["threshold"]
        with tx() as db:
            item = db.insert(
                "iterations",
                run_id=task.id,
                number=attempt,
                plan=ctx["plan"],
                draft=ctx["draft"],
                assets=assets,
                report=report,
                elapsed_ms=int(1000 * (time.monotonic() - start)),
            )
        if report["safe"] and (
            best is None or report["total"] > best["report"]["total"]
        ):
            best = item
        # Petit modèle local trop sévère (remarques « bloquantes » sans motif de sécurité) : on garde la
        # meilleure version jugée adaptée aux enfants pour que le gestionnaire tranche, au lieu de tout bloquer.
        if (
            report.get("safety_pass")
            and not any(i["category"] in ("canon", "safety") for i in report["issues"])
        ) and (
            fallback is None or report["total"] > fallback["report"]["total"]
        ):
            fallback = item
        if report["passed"]:
            break
        ctx["issues"] = report["issues"] or [
            dict(
                target="writer",
                correction="Améliore le texte. Respecte la sécurité et le seuil demandé.",
                scores=report["scores"],
            )
        ]
    if not best and fallback:
        best = fallback
    if best:
        update(task.id, "À relire", status="needs_review", selected=best["id"])
    else:
        update(
            task.id,
            "Bloqué",
            status="failed",
            error="Aucune version sûre. Consulter les anomalies.",
        )


async def worker(run):
    rid = run["id"]
    try:
        async with queue, asyncio.timeout(cfg.RUN_TIMEOUT):
            await generate(run)
    except asyncio.CancelledError:
        update(rid, "Annulé", status="cancelled")
        raise
    except TimeoutError:
        update(
            rid,
            "Échec",
            status="failed",
            error="Délai dépassé. Relancer la génération.",
        )
    except ProviderError as exc:
        update(rid, "Échec", status="failed", error=str(exc))
    except Exception as exc:
        update(
            rid,
            "Échec",
            status="failed",
            error=f"Échec ({type(exc).__name__}). Vérifier la configuration et les sorties des agents.",
        )


def launch(run):
    rid = run["id"]
    tasks[rid] = asyncio.create_task(worker(run))
    tasks[rid].add_done_callback(lambda _: tasks.pop(rid, None))
    return dict(run_id=rid, story_id=run["story_id"])
