import asyncio
from app.services import images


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
        prompt = dict(
            scene=scene["description"],
            refs=[
                {
                    k: v
                    for k, v in ref.items()
                    if k in ("name", "traits", "role", "description")
                }
                for ref in selected
            ],
            index=i,
            corrections=[r["correction"] for r in repairs],
        )
        gallery = task.providers["image"] in ("demo", "gallery")
        if gallery:
            theme = story["theme"]
            name = (
                (
                    ("queen.png" if "reine" in ctx["choice"].lower() else "trap.png")
                    if i == 1
                    else "castle.png"
                )
                if theme == "castle"
                else theme + ("a.png" if i == 1 else "b.png")
            )
        else:
            inputs = [await asyncio.to_thread(images.read, name) for name in names]
            result = await task.call("illustrator", None, prompt, "image", inputs)
            name = await asyncio.to_thread(images.save, images.clean(result))
        assets.append(
            dict(
                name=name,
                scene=scene,
                refs=names,
                fixture=gallery,
                prompt=prompt,
                version=1,
                model=task.models["image"],
            )
        )
    return assets
