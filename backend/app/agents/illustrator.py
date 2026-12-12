import asyncio
from app.services import images
from app import config as cfg


async def illustrate(task, ctx, previous):
    story = ctx["story"]
    refs = {c["id"]: c for c in story["characters"] + story["world_elements"]}
    assets = []
    for i, scene in enumerate(ctx["plan"]["scenes"], 1):
        repairs = [
            item
            for item in ctx["issues"]
            if item["target"] == "illustrator" and item["scene"] in (None, i)
        ]
        if previous and not repairs and previous[i - 1]["scene"] == scene:
            assets.append(previous[i - 1])
            continue
        selected = [refs[k] for k in scene["character_ids"] + scene["element_ids"]]
        names = [ref["ref"] for ref in selected]
        inputs = [await asyncio.to_thread(images.read, name) for name in names]
        prompt = dict(scene=scene, refs=selected, index=i, corrections=repairs)
        simulated = cfg.PROVIDERS["image"] == "demo"
        result = await task.call(
            "illustrator",
            None,
            dict(prompt, story=story, choice=ctx["choice"]) if simulated else prompt,
            "image",
            inputs,
        )
        name = (
            result
            if simulated
            else await asyncio.to_thread(images.save, images.clean(result))
        )
        assets.append(
            dict(
                name=name,
                scene=scene,
                refs=names,
                fixture=simulated,
                prompt=prompt,
                version=1,
                model=cfg.MODELS["image"],
            )
        )
    return assets
