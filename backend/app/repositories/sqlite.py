import json
import sqlite3
from contextlib import contextmanager, closing
from uuid import UUID, uuid4
from pathlib import Path
from fastapi.encoders import jsonable_encoder
from app import config as cfg

SCHEMA = Path(__file__).with_name("schema.sql")
SEEDS = cfg.ROOT / "backend/fixtures/stories.json"
JSON_FIELDS = {
    "profile",
    "request",
    "snapshot",
    "plan",
    "draft",
    "assets",
    "report",
    "usage",
}
BOOL_FIELDS = {"active", "closed", "confirmed"}


def decode(row):
    return {
        k: json.loads(v) if k in JSON_FIELDS else bool(v) if k in BOOL_FIELDS else v
        for k, v in dict(row).items()
    }


def dump(obj):
    return json.dumps(jsonable_encoder(obj), ensure_ascii=False)


def uid():
    return str(uuid4())


class Repo:
    def __init__(self, conn):
        self.conn = conn

    def query(self, sql, **params):
        bound = {k: str(v) if isinstance(v, UUID) else v for k, v in params.items()}
        return [decode(row) for row in self.conn.execute(sql, bound)]

    def one(self, sql, **params):
        return next(iter(self.query(sql, **params)), None)

    def insert(self, table, **values):
        # Only internal column and table names. Bind all values.
        if table not in ("relationships", "vocab_seen"):
            values.setdefault("id", uid())
        args = [":" + k for k in values]
        params = {
            k: dump(v) if isinstance(v, (dict, list)) else v for k, v in values.items()
        }
        return self.one(
            f"insert into {table} ({','.join(values)}) values ({','.join(args)}) returning *",
            **params,
        )


def connect():
    cfg.DATA.mkdir(exist_ok=True, parents=True)
    conn = sqlite3.connect(cfg.DATA / "plume.sqlite3", timeout=8)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def tx():
    # Keep transactions short. BEGIN IMMEDIATE serializes validation and revision checks.
    with closing(connect()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        yield Repo(conn)


def migrate():
    with closing(connect()) as conn:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.executescript(SCHEMA.read_text())


def create_story(
    db, hero, universe, theme, number, level, summary, a, b, traits, answers=None
):
    profile = dict(
        level=level,
        feedback="hard" if theme == "castle" else "perfect",
        line=8 if level == "CP" else 10,
        new=4 if level == "CP" else 6,
        font=17,
        length=500,
    )
    if answers:
        profile.update(answers, feedback="perfect")
        profile["line"], profile["new"], profile["font"] = {
            "starting": (7, 4, 20),
            "steady": (10, 6, 18),
            "fluent": (15, 9, 16),
        }[answers["reading"]]
    story = db.insert(
        "stories",
        hero=hero,
        universe=universe,
        theme=theme,
        profile=profile,
        current_chapter=number,
    )
    sid = story["id"]
    db.insert(
        "characters",
        story_id=sid,
        name=hero,
        role="hero",
        traits=traits,
        ref=theme + ".png",
    )
    if theme == "castle":
        db.insert(
            "characters",
            story_id=sid,
            name="Moustache",
            role="ami",
            traits="Petit chat noir",
            ref="cat.png",
        )
    if number == 0:
        return story
    for n in sorted({1, number}):
        chapter = db.insert(
            "chapters",
            story_id=sid,
            number=n,
            draft=dict(
                title=universe,
                summary=summary if n == number else "Léo rencontre Moustache.",
                choices=[a, b],
            ),
            assets=[],
        )
        if n == 1 and theme == "castle":
            db.insert(
                "facts",
                story_id=sid,
                subject="Moustache",
                statement="Moustache est un chat noir.",
                source_chapter_id=chapter["id"],
            )
    db.insert(
        "facts",
        story_id=sid,
        subject=hero,
        statement=summary,
        source_chapter_id=chapter["id"],
    )
    db.insert("threads", story_id=sid, description=summary, due=min(number + 3, 12))
    return story


def seed():
    with tx() as db:
        for row in json.loads(SEEDS.read_text()):
            if not db.one(
                "select id from stories where hero=:hero and parent_id is null",
                hero=row[0],
            ):
                create_story(db, *row)


def state(db, sid):
    story = db.one("select * from stories where id=:sid", sid=sid)
    if not story:
        from fastapi import HTTPException

        raise HTTPException(404, "Histoire introuvable")
    for table, extra in dict(
        chapters="order by number",
        facts="and active",
        characters="order by role desc",
        relationships="",
        threads="and not closed order by due",
        world_elements="and confirmed",
        vocab_seen="order by word",
    ).items():
        story[table] = db.query(
            f"select * from {table} where story_id=:sid " + extra, sid=sid
        )
    return story


def fork(db, story):
    clone = db.insert(
        "stories",
        **{
            k: story[k]
            for k in (
                "hero",
                "universe",
                "theme",
                "profile",
                "current_chapter",
                "revision",
            )
        },
        parent_id=story["id"],
        base_revision=story["revision"],
    )
    tables = (
        "chapters",
        "characters",
        "facts",
        "threads",
        "world_elements",
        "vocab_seen",
        "relationships",
    )
    mapping = {row["id"]: uid() for key in tables for row in story[key] if "id" in row}
    mapping[story["id"]] = clone["id"]

    def rewrite(obj):
        if isinstance(obj, dict):
            return {k: rewrite(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [rewrite(v) for v in obj]
        return mapping.get(obj, obj)

    for table in tables:
        for row in story[table]:
            data = rewrite(row)
            if table == "chapters":
                data.update(run_id=None, iteration_id=None)
            db.insert(table, **data)
    return clone
