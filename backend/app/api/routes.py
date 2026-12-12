import asyncio
import json
from uuid import UUID
from fastapi import APIRouter, HTTPException, Response, UploadFile, Form
from app import config as cfg
from app.agents import orchestrator as jobs, archivist
from app.services.doctor import health, diagnostic
from app.services import images, costs, pdf, canon
from app.schemas import Request, Approval, Rejection, NewStory, Drawing
from app.repositories.supabase import tx, state, create_story, fork
from app.providers.base import Task

api = APIRouter(prefix="/api")
api.get("/health")(health)


@api.get("/stories")
def stories():
    with tx() as db:
        return db.query("""select s.*,r.status,r.started_at,r.id as latest,
                (select case when count(*)=count(estimated_eur) then sum(estimated_eur) end from model_calls where run_id=r.id) as cost
                from stories s left join lateral (select * from generation_runs where story_id=s.id
                order by started_at desc limit 1) r on true order by s.created_at""")


@api.post("/stories", status_code=201)
def create(body: NewStory):
    rows = json.loads((cfg.ROOT / "supabase/seeds/stories.json").read_text())
    row = next(r for r in rows if r[2] == body.theme)
    with tx() as db:
        return create_story(db, body.hero, row[1], row[2], 1, body.level, *row[5:])


@api.get("/stories/{sid}")
@api.get("/stories/{sid}/canon")
def detail(sid: UUID):
    with tx() as db:
        story = state(db, sid)
        story["runs"] = db.query(
            "select id,number,status,started_at,request from generation_runs where story_id=:sid order by started_at desc",
            sid=sid,
        )
        return story


@api.post("/stories/{sid}/fork")
def clone(sid: UUID):
    with tx() as db:
        return fork(db, state(db, sid, True))


@api.get("/assets/{name}")
def asset(name: str):
    try:
        return Response(
            images.read(name),
            media_type="image/png",
            headers={
                "Cache-Control": "private, max-age=86400",
                "X-Content-Type-Options": "nosniff",
            },
        )
    except Exception:
        raise HTTPException(404, "Image indisponible")


@api.post("/stories/{sid}/creations")
async def upload(
    sid: UUID, file: UploadFile, name: str = Form(min_length=1, max_length=60)
):
    with tx() as db:
        state(db, sid)
    try:
        raw = images.clean(await file.read(8_000_001), file.content_type or "absent")
    except Exception:
        raise HTTPException(
            422, "Image PNG, JPEG ou WebP requise (8 Mo et 12 Mpx maximum)"
        )
    result = await Task().call("drawing", Drawing, dict(name=name), "vision", [raw])
    ref = await asyncio.to_thread(images.save, raw)
    with tx() as db:
        return db.insert(
            "world_elements",
            story_id=sid,
            name=name,
            description=result["description"],
            ref=ref,
        )


@api.post("/stories/{sid}/creations/{eid}/confirm")
def confirm(sid: UUID, eid: UUID, body: Drawing):
    with tx() as db:
        state(db, sid, True)
        item = db.one(
            """update world_elements set confirmed=true,description=:desc
                    where story_id=:sid and id=:eid and not confirmed returning *""",
            sid=sid,
            eid=eid,
            desc=body.description,
        )
        if not item:
            raise HTTPException(409, "Dessin absent ou déjà confirmé")
        db.query("update stories set revision=revision+1 where id=:sid", sid=sid)
        return item


def configured():
    errors = diagnostic()["errors"]
    if errors:
        raise HTTPException(409, " · ".join(errors))


@api.post("/stories/{sid}/runs", status_code=202)
async def start(sid: UUID, body: Request):
    configured()
    with tx() as db:
        run = jobs.enqueue(db, sid, body)
    return jobs.launch(run)


@api.post("/stories/{sid}/compare", status_code=202)
async def compare(sid: UUID, body: Request):
    configured()
    with tx() as db:
        story = state(db, sid, True)
        runs = [
            jobs.enqueue(
                db, fork(db, story)["id"], body.model_copy(update={"choice": choice})
            )
            for choice in story["chapters"][-1]["draft"]["choices"]
        ]
    return [jobs.launch(r) for r in runs]


@api.get("/runs/{rid}")
def run_detail(rid: UUID):
    with tx() as db:
        run = db.one(
            """select *,extract(epoch from coalesce(ended_at,clock_timestamp())-started_at)::float as duration
                    from generation_runs where id=:rid""",
            rid=rid,
        )
        if not run:
            raise HTTPException(404, "Génération introuvable")
        run["iterations"] = db.query(
            "select * from iterations where run_id=:rid order by number", rid=rid
        )
        for it in run["iterations"]:
            it["pages"] = pdf.pages(it["draft"])
        run["calls"] = db.query(
            "select * from model_calls where run_id=:rid order by created_at", rid=rid
        )
        run["cost"] = costs.total(run["calls"])
        return run


@api.get("/runs/{rid}/iterations")
def iterations(rid: UUID):
    return run_detail(rid)["iterations"]


@api.post("/runs/{rid}/cancel")
async def cancel(rid: UUID):
    task = jobs.tasks.get(str(rid))
    if not task or task.done():
        raise HTTPException(409, "Génération terminée")
    task.cancel()
    await asyncio.gather(task, return_exceptions=True)
    jobs.update(rid, "Annulé", status="cancelled")
    return run_detail(rid)


@api.post("/runs/{rid}/approve")
async def approve(rid: UUID, body: Approval):
    try:
        return await archivist.approve(rid, body)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            409, "Archivage impossible. Vérifier les appels et la révision."
        )


@api.post("/runs/{rid}/reject")
def reject(rid: UUID, body: Rejection):
    with tx() as db:
        result = db.one(
            """update generation_runs set status='rejected',stage='Rejeté',error=:reason
                      where id=:rid and status='needs_review' returning id""",
            rid=rid,
            reason=body.comment,
        )
        if not result:
            raise HTTPException(409, "Ce brouillon ne peut plus être rejeté")
        return result


@api.post("/demo/verify-sabotage")
def sabotage():
    if cfg.PROVIDERS["text"] != "demo":
        raise HTTPException(404)
    with tx() as db:
        story = state(
            db,
            db.one("select id from stories where hero='Léo' and parent_id is null")[
                "id"
            ],
        )
    return canon.audit(
        story,
        dict(segments=[dict(speaker="child", text="Moustache aboie.")]),
        dict(
            issues=[],
            scores=dict(canon=10, engagement=9, reading=9, choice=10, visual=8),
            safety_pass=True,
        ),
    )


@api.get("/runs")
def history():
    with tx() as db:
        return db.query("""select r.id,r.status,r.started_at,r.number,r.request,s.hero,
           (select case when count(*)=count(estimated_eur) then sum(estimated_eur) end from model_calls where run_id=r.id) as cost
           from generation_runs r join stories s on s.id=r.story_id order by r.started_at desc""")
