import asyncio
from io import BytesIO
import time
import pytest
from PIL import Image
from fastapi.testclient import TestClient
from app import config as cfg
from app.main import app
from app.repositories import sqlite as repo
from app.agents import archivist
from app.providers import mock
from app.services import canon, vocabulary, costs, images


@pytest.fixture(scope="module")
def db_setup(tmp_path_factory):
    previous = cfg.DATA
    cfg.DATA = tmp_path_factory.mktemp("db")
    repo.migrate()
    repo.seed()
    with TestClient(app) as client:
        yield client
    cfg.DATA = previous


@pytest.fixture
def client(db_setup):
    return db_setup


def post(client, path, body=None, status=200):
    response = client.post("/api/" + path, json=body)
    assert response.status_code == status, response.text
    return response.json()


def get(client, path):
    response = client.get("/api/" + path)
    assert response.status_code == 200, response.text
    return response.json()


def wait(client, rid):
    for _ in range(160):
        run = get(client, "runs/" + rid)
        if run["status"] not in ("queued", "running"):
            return run
        time.sleep(0.04)
    pytest.fail("Délai dépassé")


def launch(client, sid, **options):
    return post(
        client,
        f"stories/{sid}/runs",
        dict(choice="Descendre par la trappe", feedback="hard", **options),
        202,
    )["run_id"]


def leo(client):
    return get(client, "stories")[0]["id"]


def branch(client):
    return post(client, "stories/" + leo(client) + "/fork")["id"]


def approval(run):
    return dict(iteration_id=run["selected_id"], expected_revision=run["base_revision"])


def test_two_branches(client):
    assert len(get(client, "stories")) == 4
    path = "stories/" + leo(client)
    before = get(client, path)
    assert before["current_chapter"] == 4
    pair = post(client, path + "/compare", dict(choice="a", feedback="hard"), 202)
    a, b = [wait(client, r["run_id"]) for r in pair]
    assert a["status"] == b["status"] == "needs_review", a
    first, second = a["iterations"]
    assert first["report"]["total"] < second["report"]["total"]
    issue = first["report"]["issues"][0]
    assert issue["quote"] == "Moustache aboie."
    assert issue["source_chapter_id"] == a["snapshot"]["chapters"][0]["id"]
    assert first["assets"] == second["assets"] and len(second["assets"]) == 2
    assert a["cost"] == 0 and a["duration"] > 0
    assert second["draft"]["choices"] != b["iterations"][-1]["draft"]["choices"]
    assert post(client, "demo/verify-sabotage")["safe"] is False
    assert get(client, path) == before
    post(
        client,
        "runs/" + a["id"] + "/approve",
        dict(approval(a), iteration_id=first["id"]),
        409,
    )
    chapter = post(client, "runs/" + a["id"] + "/approve", approval(a))
    assert post(client, "runs/" + a["id"] + "/approve", approval(a)) == chapter
    after = get(client, "stories/" + a["story_id"])
    assert after["revision"] == 1 and after["current_chapter"] == 5
    assert after["relationships"] and after["vocab_seen"] and len(after["facts"]) == 3
    assert get(client, path) == before
    post(client, "runs/" + b["id"] + "/reject", {"comment": "À revoir"})
    assert get(client, "runs/" + b["id"])["status"] == "rejected"


def test_atomic(client, monkeypatch):
    sid = branch(client)
    path = "stories/" + sid
    before = get(client, path)
    a = wait(client, launch(client, sid))
    b = wait(client, launch(client, sid))
    original = archivist.apply

    def fail(*args):
        original(*args)
        raise RuntimeError()

    monkeypatch.setattr(archivist, "apply", fail)
    post(client, "runs/" + a["id"] + "/approve", approval(a), 409)
    assert get(client, path)["facts"] == before["facts"]
    assert get(client, path)["current_chapter"] == 4
    monkeypatch.setattr(archivist, "apply", original)
    post(client, "runs/" + a["id"] + "/approve", approval(a))
    post(client, "runs/" + b["id"] + "/approve", approval(b), 409)


def test_failures(client, monkeypatch):
    sid = branch(client)

    async def pending(*args):
        await asyncio.Event().wait()

    with monkeypatch.context() as m:
        m.setattr(mock, "run", pending)
        rid = launch(client, sid)
        post(client, "stories/" + sid + "/runs", dict(choice="bis"), 409)
        assert post(client, "runs/" + rid + "/cancel")["status"] == "cancelled"
    assert wait(client, launch(client, sid, max_iterations=1))["status"] == "failed"
    for error in (TimeoutError(), PermissionError(), None):

        async def broken(*args):
            if error:
                raise error
            return "invalid"

        monkeypatch.setattr(mock, "run", broken)
        r = wait(client, launch(client, sid))
        assert r["status"] == "failed" and r["calls"][0]["status"] != "ok"
    assert get(client, "stories/" + sid)["revision"] == 0


def test_upload(client, monkeypatch, tmp_path):
    sid = branch(client)
    url = "/api/stories/" + sid + "/creations"
    assert (
        client.post(
            url, files={"file": ("a.png", b"bad", "image/png")}, data={"name": "Flamme"}
        ).status_code
        == 422
    )
    buf = BytesIO()
    Image.new("RGB", (80, 80), "orange").save(buf, "PNG")
    r = client.post(
        url,
        files={"file": ("a.png", buf.getvalue(), "image/png")},
        data={"name": "Flamme"},
    )
    assert r.status_code == 200, r.text
    element = r.json()
    assert not get(client, "stories/" + sid)["world_elements"]
    post(
        client,
        url[5:] + "/" + element["id"] + "/confirm",
        {"description": "Petit soleil orange"},
    )
    result = wait(client, launch(client, sid))
    item = result["iterations"][-1]
    assert (
        "Flamme" in str(item["draft"]) and element["ref"] in item["assets"][0]["refs"]
    )
    assert client.get("/api/assets/" + element["ref"]).status_code == 200
    with pytest.raises(ValueError):
        images.read("../.env")


def test_checks():
    assert vocabulary.words("L’Étoile, arc-en-ciel !") == [
        "l",
        "étoile",
        "arc",
        "en",
        "ciel",
    ]
    assert costs.total([dict(estimated_eur=None)]) is None
    story = dict(
        facts=[],
        vocab_seen=[],
        characters=[],
        profile=dict(line=6, new=4),
        world_elements=[],
    )
    draft = dict(segments=[dict(speaker="child", text="Bonjour !")])
    report = dict(
        safety_pass=False,
        issues=[],
        scores=dict.fromkeys(
            ["engagement", "canon", "reading", "choice", "visual"], 10
        ),
    )
    assert not canon.audit(story, draft, report)["safe"]
    with pytest.raises(ValueError):
        canon.audit(
            story,
            draft,
            dict(
                report, issues=[dict(category="canon", quote="Bonjour", fact_id="bad")]
            ),
        )


def test_agent_contract(monkeypatch):
    import json
    from app.providers import antigravity
    from app.schemas import Drawing

    monkeypatch.setenv("GEMINI_API_KEY", "sensitive")

    class Proc:
        returncode = 0

        async def communicate(self):
            return json.dumps(
                {
                    "status": "SUCCESS",
                    "structured_output": {"description": "Lune"},
                    "usage": {"input_tokens": 8},
                }
            ).encode(), b""

    async def spawn(*args, **kwargs):
        assert args[0:2] == ("agy", "-p") and "--json-schema" in args
        assert "--sandbox" in args and "GEMINI_API_KEY" not in kwargs["env"]
        assert "--dangerously-skip-permissions" not in args
        assert "command(*)" in args[args.index("--settings") + 1]
        assert not kwargs.get("shell")
        return Proc()

    monkeypatch.setattr(asyncio, "create_subprocess_exec", spawn)
    result, usage = asyncio.run(antigravity.run("test", Drawing, "", []))
    assert usage["input_tokens"] == 8 and result["description"] == "Lune"

    async def quota(self):
        return b"", b"quota"

    monkeypatch.setattr(Proc, "communicate", quota)
    with pytest.raises(antigravity.ProviderError, match="Quota"):
        asyncio.run(antigravity.run("test", Drawing, "", []))


def test_fallback_requires_opt_in(client, monkeypatch):
    from app.providers import antigravity, gemini_api
    from app.providers.base import Task
    from app.schemas import Drawing

    async def broken(*args):
        raise antigravity.ProviderError("Quota")

    async def fake(*args):
        assert args[2] == "fallback-test"
        return dict(description="ok"), {}

    monkeypatch.setattr(antigravity, "run", broken)
    monkeypatch.setattr(gemini_api, "run", fake)
    monkeypatch.setitem(cfg.PROVIDERS, "text", "antigravity")
    monkeypatch.setattr(cfg, "GEMINI", "fake")
    monkeypatch.setenv("GEMINI_FALLBACK_MODEL", "fallback-test")
    with pytest.raises(antigravity.ProviderError):
        asyncio.run(Task().call("drawing", Drawing, {}))
    monkeypatch.setattr(cfg, "FALLBACK", True)
    assert asyncio.run(Task().call("drawing", Drawing, {}))["description"] == "ok"


def test_gemini_images(monkeypatch):
    from google import genai
    from google.genai import types
    from types import SimpleNamespace
    from app.providers import gemini_api

    monkeypatch.setattr(cfg, "GEMINI", "fake")
    monkeypatch.setenv("IMAGE_MAX_REFERENCES", "2")
    refs = [images.read("castle.png"), images.read("cat.png")]

    class Fake:
        async def __aenter__(self):
            return SimpleNamespace(models=self)

        async def __aexit__(self, *args):
            pass

        async def generate_content(self, model, contents, config):
            assert [p.inline_data.data for p in contents[1:]] == refs
            assert "IMAGE" in config.response_modalities
            return SimpleNamespace(
                usage_metadata=None,
                parts=[types.Part.from_bytes(data=refs[0], mime_type="image/png")],
            )

    monkeypatch.setattr(genai, "Client", lambda **kw: SimpleNamespace(aio=Fake()))
    data, usage = asyncio.run(gemini_api.run("test", None, "test", refs))
    assert data == refs[0] and usage["images"] == 1
    with pytest.raises(ValueError):
        asyncio.run(gemini_api.run("test", None, "test", refs * 2))


def test_fk_and_closed_season(client):
    from sqlite3 import IntegrityError

    sid = branch(client)
    source = get(client, "stories/" + leo(client))["chapters"][0]["id"]
    with pytest.raises(IntegrityError):
        with repo.tx() as db:
            db.insert(
                "facts",
                story_id=sid,
                subject="test",
                statement="test",
                source_chapter_id=source,
            )
    with repo.tx() as db:
        db.query("update stories set current_chapter=11 where id=:sid", sid=sid)
    run = wait(client, launch(client, sid))
    assert run["iterations"][-1]["draft"]["choices"] == []
    post(client, "runs/" + run["id"] + "/approve", approval(run))
    post(client, "stories/" + sid + "/runs", dict(choice="encore"), 409)


def test_other_worlds(client):
    for story in get(client, "stories")[1:4]:
        run = wait(client, launch(client, story["id"]))
        assert run["status"] == "needs_review"
        refs = run["iterations"][0]["assets"]
        assert refs[0]["name"] != refs[1]["name"]


@pytest.mark.parametrize("length", [350, 500, 700])
def test_questionnaire_to_last_letter(client, length):
    import json

    answers = dict(
        hero="Ari",
        theme="forest",
        level="CE2",
        age=9,
        reading="steady",
        interests="les papillons",
        quest="Réveiller le hibou",
        length=length,
    )
    result = client.post("/api/stories/start", data={"profile": json.dumps(answers)})
    assert result.status_code == 202
    sid = result.json()["story_id"]
    rid = result.json()["run_id"]
    for chapter in range(1, 13):
        run = wait(client, rid)
        assert run["number"] == chapter and run["status"] == "needs_review", (
            chapter,
            run["error"],
            [
                (it["report"]["word_count"], it["report"]["issues"])
                for it in run["iterations"]
            ],
        )
        it = run["iterations"][-1]
        assert it["report"]["word_count"] >= length * 0.85
        body = " ".join(s["text"] for s in it["draft"]["segments"])
        if chapter == 1:
            assert answers["interests"] in body and answers["quest"] in body
            assert not run["snapshot"]["chapters"]
        else:
            assert run["request"]["choice"] in body
        post(client, f"runs/{rid}/approve", approval(run))
        if chapter == 12:
            assert not it["draft"]["choices"]
        else:
            rid = post(
                client,
                "stories/" + sid + "/runs",
                dict(choice=it["draft"]["choices"][chapter % 2]),
                202,
            )["run_id"]
    assert get(client, "stories/" + sid)["current_chapter"] == 12


def test_first_call_uses_selected_provider_on_quota_error(client, monkeypatch):
    from app.providers import antigravity

    sid = branch(client)
    monkeypatch.setitem(cfg.PROVIDERS, "text", "antigravity")
    monkeypatch.setattr("app.services.doctor.shutil.which", lambda _: "agy")

    async def quota(*args):
        raise antigravity.ProviderError("Quota Antigravity atteint.")

    monkeypatch.setattr(antigravity, "run", quota)
    run = wait(client, launch(client, sid))
    assert run["status"] == "failed" and "Quota" in run["error"]
    assert run["iterations"] == []
    assert [c["provider"] for c in run["calls"]] == ["antigravity"]
    assert get(client, "stories/" + sid)["revision"] == 0


def test_quota_route(client, monkeypatch):
    from app.services import doctor

    monkeypatch.setitem(cfg.PROVIDERS, "text", "antigravity")
    monkeypatch.setitem(cfg.PROVIDERS, "vision", "antigravity")
    monkeypatch.setitem(cfg.PROVIDERS, "image", "gallery")
    monkeypatch.setattr(doctor, "current_quota", lambda: dict(remaining=0))
    monkeypatch.setattr(doctor.ollama, "available", lambda: {cfg.LOCAL_MODEL})
    monkeypatch.delenv("VISION_PROVIDER", raising=False)
    h = get(client, "health")
    assert h["providers"] == dict(text="ollama", image="gallery", vision="ollama")
    assert h["models"]["text"] == cfg.LOCAL_MODEL and not h["errors"]
    monkeypatch.setattr(
        doctor, "current_quota", lambda: dict(remaining=0.0035, window="weekly")
    )
    assert get(client, "health")["providers"]["text"] == "ollama"
    monkeypatch.setattr(doctor.ollama, "available", lambda: set())
    post(client, "stories/" + branch(client) + "/runs", dict(choice="Ouvrir"), 409)
    monkeypatch.setattr(doctor, "current_quota", lambda: dict(remaining=0.1))
    assert get(client, "health")["providers"]["text"] == "antigravity"


def test_empty_startup(tmp_path, monkeypatch):
    monkeypatch.setattr(cfg, "DATA", tmp_path)
    with TestClient(app) as c:
        assert get(c, "stories") == []


def test_nano_banana_sdk(monkeypatch):
    import base64, json, httpx
    from app.providers import gemini_api

    monkeypatch.setattr(cfg, "GEMINI", "fake")
    refs = [images.read("castle.png"), images.read("cat.png")]

    async def transport(self, request, *args, **kwargs):
        body = json.loads(request.content)
        assert request.url.path.endswith("/interactions") and body["store"] is False
        assert body["response_format"] == dict(
            type="image", aspect_ratio="3:2", image_size="1K"
        )
        content = body["input"][0]["content"]
        assert [base64.b64decode(v["data"]) for v in content[1:]] == refs
        return httpx.Response(
            200,
            request=request,
            json={
                "id": "local",
                "status": "completed",
                "output_image": {
                    "type": "image",
                    "mime_type": "image/png",
                    "data": base64.b64encode(refs[0]).decode(),
                },
                "usage": {
                    "total_input_tokens": 11,
                    "total_output_tokens": 29,
                    "total_tokens": 40,
                },
            },
        )

    monkeypatch.setattr(httpx.AsyncClient, "send", transport)
    data, usage = asyncio.run(
        gemini_api.run("test", None, "gemini-nano-banana-3", refs)
    )
    assert data == refs[0] and usage["images"] == 1 and usage["total_tokens"] == 40


def test_local_review_preserves_safety_decision():
    from app.providers.ollama import contract
    from app.schemas import Review

    story = {"facts": []}
    _, _, resolve = contract(
        "text_review",
        Review,
        dict(story=story, draft={"segments": [{"text": "Une aventure."}]}),
    )
    for decision, safe in [("adapté aux enfants", True), ("contenu inadapté", False)]:
        result = Review.model_validate(
            resolve(
                dict(
                    scores=dict(engagement=9, reading=7, canon=10, choice=9),
                    securite=decision,
                    justification_securite="Justification",
                    remarques_editoriales=[],
                )
            )
        )
        assert result.safety_pass is safe
        assert (
            any(
                issue.blocking and issue.category == "safety" for issue in result.issues
            )
            is not safe
        )


def test_gallery_no_fake_calls_or_visual_grade(client, monkeypatch):
    monkeypatch.setitem(cfg.PROVIDERS, "image", "gallery")
    original = mock.run

    async def simulated(stage, context, attempt):
        assert stage != "illustrator"
        return await original(
            "reviewer" if stage == "text_review" else stage, context, attempt
        )

    monkeypatch.setattr(mock, "run", simulated)
    run = wait(client, launch(client, branch(client)))
    assert run["status"] == "needs_review"
    assert {c["stage"] for c in run["calls"]} == {"architect", "writer", "text_review"}
    assert run["iterations"][-1]["report"]["scores"]["visual"] is None
