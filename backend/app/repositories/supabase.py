import json
from contextlib import contextmanager
from uuid import uuid4
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL, make_url
from fastapi.encoders import jsonable_encoder
from app.config import DATABASE, ROOT
from app.local import SOCKET


def connect(url):
    address = (
        make_url(url).set(drivername="postgresql+psycopg")
        if url
        else URL.create(
            "postgresql+psycopg",
            username="plume",
            database="postgres",
            query={"host": str(SOCKET), "port": "55439"},
        )
    )
    return create_engine(
        address,
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args={"connect_timeout": 5, "prepare_threshold": None},
    )


engine = connect(DATABASE)
schema = "plume"


def dump(obj):
    return json.dumps(jsonable_encoder(obj), ensure_ascii=False)


def uid():
    return str(uuid4())


class Repo:
    def __init__(self, conn):
        self.conn = conn

    def query(self, sql, **params):
        result = self.conn.execute(text(sql), params)
        return (
            jsonable_encoder([dict(row) for row in result.mappings()])
            if result.returns_rows
            else []
        )

    def one(self, sql, **params):
        return next(iter(self.query(sql, **params)), None)

    def insert(self, table, **values):
        # Only internal column and table names. Bind all values.
        args = [
            f"cast(:{k} as jsonb)" if isinstance(v, (dict, list)) else f":{k}"
            for k, v in values.items()
        ]
        params = {
            k: dump(v) if isinstance(v, (dict, list)) else v for k, v in values.items()
        }
        return self.one(
            f"insert into {table} ({','.join(values)}) values ({','.join(args)}) returning *",
            **params,
        )


@contextmanager
def tx():
    with engine.begin() as conn:
        conn.exec_driver_sql(f"set local search_path = {schema}, pg_catalog")
        yield Repo(conn)


def migrate():
    with tx() as db:
        existing = db.query(
            "select table_name from information_schema.tables where table_schema=:schema",
            schema=schema,
        )
        print(f"Schéma {schema} · {len(existing)} tables avant migration")
        for path in sorted((ROOT / "supabase/migrations").glob("*.sql")):
            db.conn.exec_driver_sql(path.read_text().replace("plume", schema))


def create_story(db, hero, universe, theme, number, level, summary, a, b, traits):
    profile = dict(
        level=level,
        feedback="hard" if theme == "castle" else "perfect",
        line=8 if level == "CP" else 10,
        new=4 if level == "CP" else 6,
        font=17,
    )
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
        for row in json.loads((ROOT / "supabase/seeds/stories.json").read_text()):
            if not db.one(
                "select id from stories where hero=:hero and parent_id is null",
                hero=row[0],
            ):
                create_story(db, *row)


def state(db, sid, lock=False):
    story = db.one(
        "select * from stories where id=:sid" + (" for update" if lock else ""), sid=sid
    )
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
