import asyncio
from collections import defaultdict
from fastapi import HTTPException
from app import config as cfg
from app.services import images
from app.schemas import Patch
from app.providers.base import Task
from app.repositories.supabase import tx, dump
from app.services.vocabulary import assess

locks = defaultdict(asyncio.Lock)


def validate(story, patch):
    for table, key in (("facts", "obsolete"), ("threads", "close_threads")):
        if not set(patch[key]) <= {r["id"] for r in story[table]}:
            raise ValueError("ID hors histoire")
    chars = {c["id"] for c in story["characters"]}
    for rel in patch["relationships"]:
        if rel["a"] == rel["b"] or not {rel["a"], rel["b"]} <= chars:
            raise ValueError("Relation invalide")


def apply(db, run, it, patch):
    sid = run["story_id"]
    n = run["number"]
    story = run["snapshot"]
    validate(story, patch)
    chapter = db.insert(
        "chapters",
        story_id=sid,
        number=n,
        run_id=run["id"],
        iteration_id=it["id"],
        draft=dict(it["draft"], choice=run["request"]["choice"], plan=it["plan"]),
        assets=it["assets"],
        score=it["report"]["total"],
    )
    for statement in patch["facts"]:
        db.insert(
            "facts",
            story_id=sid,
            subject=story["hero"],
            statement=statement,
            source_chapter_id=chapter["id"],
        )
    for fid in patch["obsolete"]:
        db.query(
            "update facts set active=false where story_id=:sid and id=:id",
            sid=sid,
            id=fid,
        )
    for tid in patch["close_threads"]:
        db.query(
            "update threads set closed=true where story_id=:sid and id=:id",
            sid=sid,
            id=tid,
        )
    for desc in patch["open_threads"]:
        db.insert("threads", story_id=sid, description=desc, due=min(n + 3, 12))
    for rel in patch["relationships"]:
        db.query(
            """insert into relationships(story_id,a,b,state,chapter) values (:sid,:a,:b,:state,:n)
                 on conflict(story_id,a,b) do update set state=excluded.state,chapter=excluded.chapter""",
            sid=sid,
            n=n,
            **rel,
        )
    for word, count in assess(story, it["draft"])["counts"].items():
        db.query(
            """insert into vocab_seen values(:sid,:word,:n,:count)
              on conflict(story_id,word) do update set times_seen=vocab_seen.times_seen+excluded.times_seen""",
            sid=sid,
            word=word,
            n=n,
            count=count,
        )
    for element in story["world_elements"]:
        if not element["introduced"]:
            db.query(
                "update world_elements set introduced=:n where story_id=:sid and id=:id",
                sid=sid,
                n=n,
                id=element["id"],
            )
            db.insert(
                "facts",
                story_id=sid,
                subject=element["name"],
                statement=element["description"],
                source_chapter_id=chapter["id"],
            )
    db.query(
        "update stories set current_chapter=:n,revision=revision+1,profile=cast(:profile as jsonb) where id=:sid",
        n=n,
        profile=dump(story["profile"]),
        sid=sid,
    )
    db.query(
        "update generation_runs set status='approved',stage='Archivé',selected_id=:it where id=:id",
        it=it["id"],
        id=run["id"],
    )
    return chapter


def prepare(db, rid, body):
    run = db.one("select * from generation_runs where id=:id for update", id=rid)
    if not run:
        raise HTTPException(404, "Génération introuvable")
    it = db.one(
        "select * from iterations where run_id=:run and id=:id",
        run=rid,
        id=body.iteration_id,
    )
    if run["status"] == "approved" and run["selected_id"] == str(body.iteration_id):
        return run, it, db.one("select * from chapters where run_id=:id", id=rid)
    story = db.one(
        "select revision from stories where id=:id for update", id=run["story_id"]
    )
    if (
        run["status"] != "needs_review"
        or story["revision"] != body.expected_revision
        or run["base_revision"] != body.expected_revision
    ):
        raise HTTPException(409, "Génération obsolète ou déjà traitée")
    if not it or not it["report"]["safe"] or len(it["assets"]) != 2:
        raise HTTPException(409, "Version non validable")
    return run, it, None


async def approve(rid, body):
    async with locks[rid]:
        with tx() as db:
            run, it, done = prepare(db, rid, body)
        if done:
            return done
        if run["request"]["providers"]["text"] != cfg.PROVIDERS["text"]:
            raise HTTPException(
                409, "Rétablir le fournisseur texte du brouillon avant de valider."
            )
        for asset in it["assets"]:
            await asyncio.to_thread(images.read, asset["name"])
        task = Task(rid)
        task.attempt = it["number"]
        patch = await task.call(
            "archivist", Patch, dict(story=run["snapshot"], draft=it["draft"])
        )
        with tx() as db:
            run, it, done = prepare(db, rid, body)
            return done or apply(db, run, it, patch)
