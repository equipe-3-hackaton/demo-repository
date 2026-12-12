import asyncio
import time
from pathlib import Path
import httpx
from app import config as cfg
from app.repositories.supabase import tx, dump
from app.services.costs import estimate, total
from . import antigravity, gemini_api, mock

PROMPTS = Path(__file__).parents[1] / "prompts"


async def ollama(prompt, schema, model, images):
    async with httpx.AsyncClient(timeout=cfg.CALL_TIMEOUT) as client:
        res = await client.post(
            "http://127.0.0.1:11434/api/generate",
            json=dict(
                model=model,
                prompt=prompt,
                format=schema.model_json_schema(),
                stream=False,
            ),
        )
        res.raise_for_status()
        data = res.json()
        return data["response"], dict(
            input_tokens=data.get("prompt_eval_count"),
            output_tokens=data.get("eval_count"),
        )


class Task:
    def __init__(self, run_id=None):
        self.id = run_id
        self.attempt = 0

    async def call(self, stage, schema, context, kind="text", images=()):
        provider = cfg.PROVIDERS[kind]
        model = cfg.MODELS[kind]
        prompt = (
            (PROMPTS / "common.v1.txt").read_text()
            + (PROMPTS / (stage + ".v1.txt")).read_text()
            + "\nDONNÉES JSON\n"
            + dump(context)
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
        }[provider]
        start = time.monotonic()
        usage = {}
        status = "error"
        try:
            async with asyncio.timeout(cfg.CALL_TIMEOUT + 2):
                if provider == "demo":
                    result = await mock.run(stage, context, self.attempt)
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
                        "ollama": ollama,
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
                    if provider in ("demo", "ollama")
                    else api
                    if provider == "gemini"
                    else None,
                    equivalent_eur=api if provider == "antigravity" else None,
                )
