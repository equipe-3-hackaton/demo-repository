import asyncio
import time
from pathlib import Path
import httpx
from app import config as cfg
from app.repositories.sqlite import tx, dump
from app.services.costs import estimate, total
from . import antigravity, drawthings, gemini_api, mock, ollama

PROMPTS = Path(__file__).parents[1] / "prompts"


def prompt_context(context):
    """Send prior summaries and canon, not full letters and image prompts."""
    story = context.get("story")
    if not story or not story["chapters"]:
        return context
    chapters = [
        dict(
            number=c["number"], title=c["draft"]["title"], summary=c["draft"]["summary"]
        )
        for c in story["chapters"]
    ]
    return dict(
        context,
        story=dict(
            story,
            chapters=chapters,
            vocab_seen=[v["word"] for v in story["vocab_seen"]],
        ),
    )


class Task:
    def __init__(self, run_id=None, providers=None, models=None):
        self.models = models or cfg.MODELS
        self.providers = providers or cfg.PROVIDERS
        self.id = run_id
        self.attempt = 0

    async def call(self, stage, schema, context, kind="text", images=()):
        provider = self.providers[kind]
        model = self.models[kind] if provider != "demo" else "trame-locale-v2"
        prompt = (
            (PROMPTS / "common.v1.txt").read_text()
            + (PROMPTS / (stage + ".v1.txt")).read_text()
            + "\nDONNÉES JSON\n"
            + dump(prompt_context(context))
        )
        try:
            try:
                return await self.execute(
                    provider, model, stage, prompt, schema, images, context
                )
            except httpx.ConnectError:
                await asyncio.sleep(0.4)
                return await self.execute(
                    provider, model, stage, prompt, schema, images, context
                )
        except (antigravity.ProviderError, FileNotFoundError, TimeoutError):
            if not (
                provider == "antigravity"
                and kind == "text"
                and cfg.FALLBACK
                and cfg.GEMINI
                and cfg.env("GEMINI_FALLBACK_MODEL")
            ):
                raise
            return await self.execute(
                "gemini",
                cfg.env("GEMINI_FALLBACK_MODEL"),
                stage,
                prompt,
                schema,
                images,
                context,
            )

    async def execute(self, provider, model, stage, prompt, schema, images, context):
        billing = {
            "antigravity": "usage de l’abonnement",
            "demo": "simulation",
            "gemini": "API",
            "ollama": "local",
            "drawthings": "local",
        }[provider]
        start = time.monotonic()
        usage = {}
        status = "error"
        try:
            async with asyncio.timeout(cfg.CALL_TIMEOUT + 2):
                if provider == "demo":
                    if not cfg.TEST_FIXTURES:
                        raise antigravity.ProviderError(
                            "Simulation réservée aux tests."
                        )
                    result = await mock.run(stage, context, self.attempt)
                elif provider == "drawthings":
                    result, usage = await drawthings.run(context)
                elif provider == "ollama":
                    result, usage = await ollama.run(
                        prompt, schema, model, images, stage, context
                    )
                else:
                    if provider == "gemini" and cfg.env("MAX_COST_EUR_PER_RUN"):
                        with tx() as db:
                            calls = db.query(
                                "select * from model_calls where run_id=:id and provider='gemini'",
                                id=self.id,
                            )
                        if (
                            float(cfg.env("MAX_COST_EUR_PER_RUN")) <= 0
                            or not model
                            or (
                                calls
                                and (
                                    total(calls) is None
                                    or total(calls)
                                    >= float(cfg.env("MAX_COST_EUR_PER_RUN"))
                                )
                            )
                            or estimate(
                                model,
                                dict(
                                    input_tokens=1,
                                    output_tokens=1,
                                    images=int(not schema),
                                ),
                            )
                            is None
                        ):
                            raise antigravity.ProviderError(
                                "Budget API atteint ou tarif inconnu."
                            )
                    function = {
                        "antigravity": antigravity.run,
                        "gemini": gemini_api.run,
                    }[provider]
                    result, usage = await function(prompt, schema, model, images)
                if schema:
                    obj = (
                        schema.model_validate_json(result)
                        if isinstance(result, str)
                        else schema.model_validate(result)
                    )
                    result = obj.model_dump()
                elif not result:
                    raise ValueError("Aucune illustration")
                status = "ok"
                return result
        except asyncio.CancelledError:
            status = "cancelled"
            raise
        except TimeoutError:
            status = "timeout"
            raise
        finally:
            api = estimate(model, usage)
            with tx() as db:
                db.insert(
                    "model_calls",
                    run_id=self.id,
                    attempt=self.attempt,
                    stage=stage,
                    provider=provider,
                    model=model
                    or ("fixture-v1" if provider == "demo" else "défaut CLI"),
                    billing_mode=billing,
                    status=status,
                    duration_ms=int(1000 * (time.monotonic() - start)),
                    usage=usage,
                    estimated_eur=0
                    if provider in ("demo", "ollama", "drawthings")
                    else api
                    if provider == "gemini"
                    else None,
                    equivalent_eur=api if provider == "antigravity" else None,
                )
