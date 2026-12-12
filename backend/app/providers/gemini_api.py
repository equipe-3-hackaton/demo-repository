from app import config as cfg


async def run(prompt, schema, model, images):
    from google import genai
    from google.genai import types

    if not cfg.GEMINI or not model:
        raise ValueError("Gemini non configuré")
    if not schema and len(images) > int(cfg.env("IMAGE_MAX_REFERENCES") or 0):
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
