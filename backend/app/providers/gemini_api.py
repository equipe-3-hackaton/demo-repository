import base64
from app import config as cfg
from app.providers.antigravity import ProviderError


async def generate_scene(client, prompt, model, images):
    content = [dict(type="text", text=prompt)]
    content.extend(
        dict(
            type="image",
            mime_type="image/png",
            data=base64.b64encode(raw).decode("ascii"),
        )
        for raw in images
    )
    try:
        result = await client.interactions.create(
            model=model,
            input=content,
            store=False,
            automatic_continuation=False,
            response_format=dict(type="image", aspect_ratio="3:2", image_size="1K"),
        )
    except Exception as exc:
        code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
        if code == 429:
            raise ProviderError(
                "Quota Gemini Images atteint. Vérifier le projet dans AI Studio."
            ) from exc
        raise ProviderError(
            "Génération d’image refusée. Vérifier la clé, la facturation et le modèle dans AI Studio."
        ) from exc
    if not result.output_image or not result.output_image.data:
        raise ProviderError("Gemini n’a renvoyé aucune illustration pour cette scène.")
    usage = dict(images=1)
    if result.usage:
        usage.update(
            input_tokens=result.usage.total_input_tokens,
            output_tokens=result.usage.total_output_tokens,
            thinking_tokens=result.usage.total_thought_tokens,
            total_tokens=result.usage.total_tokens,
        )
    return base64.b64decode(result.output_image.data), usage


async def run(prompt, schema, model, images):
    from google import genai
    from google.genai import types

    if not cfg.GEMINI or not model:
        raise ValueError("Gemini non configuré")
    if not schema and len(images) > int(cfg.env("IMAGE_MAX_REFERENCES") or 8):
        raise ValueError("Limite de références")
    parts = [prompt] + [
        types.Part.from_bytes(data=img, mime_type="image/png") for img in images
    ]
    options = (
        dict(
            response_mime_type="application/json",
            response_json_schema=schema.model_json_schema(),
        )
        if schema
        else dict(response_modalities=["IMAGE", "TEXT"])
    )
    http = types.HttpOptions(
        timeout=cfg.CALL_TIMEOUT * 1000,
        retry_options=types.HttpRetryOptions(attempts=1),
    )
    async with genai.Client(api_key=cfg.GEMINI, http_options=http).aio as client:
        if not schema and model.startswith("gemini-nano-banana"):
            return await generate_scene(client, prompt, model, images)
        res = await client.models.generate_content(
            model=model, contents=parts, config=types.GenerateContentConfig(**options)
        )
    meta = res.usage_metadata
    usage = (
        dict(
            input_tokens=meta.prompt_token_count,
            output_tokens=meta.candidates_token_count,
            thinking_tokens=meta.thoughts_token_count,
            total_tokens=meta.total_token_count,
        )
        if meta
        else {}
    )
    if schema:
        return res.text, usage
    parts = [
        p.inline_data.data
        for p in (res.parts or [])
        if p.inline_data and p.inline_data.mime_type.startswith("image/")
    ]
    return (parts[0] if parts else None), dict(usage, images=len(parts))
