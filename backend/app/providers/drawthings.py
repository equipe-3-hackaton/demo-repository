"""Illustrations locales avec Draw Things (API compatible A1111, http://127.0.0.1:7860).

Cohérence du héros sans image de référence : description visuelle figée (traduite une fois en anglais par le
modèle Ollama local puis mise en cache), placée en tête de chaque prompt, même style et même seed."""

import base64
import hashlib
import json

import httpx

from app import config as cfg

URL = cfg.env("DRAWTHINGS_URL") or "http://127.0.0.1:7860"
SEED = int(cfg.env("DT_SEED") or 424242)
STYLE = ("children's picture book illustration, bright gouache, clean ink outlines, soft shading, friendly, "
         "wide shot, no text")
NEGATIVE = ("text, letters, words, caption, watermark, signature, speech bubble, blurry, deformed, extra limbs, "
            "photo, realistic, scary, violence")
TRANSLATE = ("Translate the French description into a short English image prompt: comma-separated visual keywords, "
             "concrete colors and clothes. Max 40 words. No names, no sentences. Output only the prompt.")


def _cache():
    path = cfg.DATA / "assets" / "drawthings-prompts.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path, (json.loads(path.read_text()) if path.exists() else {})


async def _en(client, text, keep):
    """Traduction locale ; les descriptions de personnages sont figées sur disque pour rester identiques."""
    if cfg.env("DT_TRANSLATE") != "true":
        return text  # Flux (encodeur T5) comprend le français ; évite d'occuper Ollama
    path, cache = _cache()
    key = hashlib.sha1(text.encode()).hexdigest()
    if keep and key in cache:
        return cache[key]
    try:
        r = await client.post(
            "http://127.0.0.1:11434/api/chat",
            json=dict(model=cfg.LOCAL_MODEL, stream=False, think=False, options=dict(temperature=0),
                      messages=[dict(role="system", content=TRANSLATE), dict(role="user", content=text)]),
            timeout=120,
        )
        en = " ".join(r.json()["message"]["content"].split()).strip(' "')
    except Exception:
        en = text  # Flux comprend un peu le français
    if keep:
        cache[key] = en
        path.write_text(json.dumps(cache, ensure_ascii=False, indent=1))
    return en


async def run(context):
    refs = (context.get("refs") or [])[:2]  # le héros d'abord ; au-delà de 2, Flux mélange les personnages
    async with httpx.AsyncClient() as client:
        people = [await _en(client, f"{r.get('name', '')} : {r.get('traits') or r.get('description') or ''}", True)
                  for r in refs]
        scene = await _en(client, context.get("scene", ""), False)
        fixes = " ".join(context.get("corrections") or [])
        prompt = ", ".join([*people, scene, await _en(client, fixes, False) if fixes else "", STYLE]).replace(", ,", ",")
        r = await client.post(
            f"{URL}/sdapi/v1/txt2img",
            json=dict(prompt=prompt, negative_prompt=NEGATIVE, seed=SEED, steps=int(cfg.env("DT_STEPS") or 20),
                      guidance_scale=float(cfg.env("DT_CFG") or 3.5), width=int(cfg.env("DT_WIDTH") or 768),
                      height=int(cfg.env("DT_HEIGHT") or 512), sampler=cfg.env("DT_SAMPLER") or "Euler A Trailing"),
            timeout=cfg.CALL_TIMEOUT,
        )
        r.raise_for_status()
        img = r.json()["images"][0]
    return base64.b64decode(img.split(",", 1)[-1]), dict(images=1, prompt=prompt)
