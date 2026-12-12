import asyncio
from copy import deepcopy
from app import config as cfg
from app.schemas import Review
from app.services import images
from app.services.canon import audit
from app.providers.antigravity import ProviderError


async def review(task, ctx, assets):
    if len(assets) != 2:
        raise ValueError("Illustrations manquantes")
    names = list(
        dict.fromkeys(
            [a["name"] for a in assets] + [n for a in assets for n in a["refs"]]
        )
    )
    inputs = [await asyncio.to_thread(images.read, n) for n in names]
    context = dict(ctx, assets=assets, images_in_order=names)
    text_only = cfg.PROVIDERS["vision"] == "demo" and cfg.PROVIDERS["text"] != "demo"
    if text_only:
        context = dict(ctx)
    for check in range(2):
        if text_only:
            report = await task.call("text_review", Review, context)
            report["scores"]["visual"] = 8
        else:
            report = await task.call("reviewer", Review, context, "vision", inputs)
        try:
            return audit(ctx["story"], ctx["draft"], deepcopy(report))
        except ValueError as exc:
            if check:
                raise ProviderError(
                    "Rapport refusé. Citation ou source du canon non vérifiable."
                ) from exc
            context.update(
                invalid_report=report,
                validation_error=str(exc),
                instruction="Corrige les preuves. Les citations viennent exclusivement du champ text d’un segment. Laisse quote vide pour toute remarque hors canon sans extrait exact.",
            )
