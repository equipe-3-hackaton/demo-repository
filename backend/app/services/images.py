from io import BytesIO
import re
import httpx
from PIL import Image, ImageOps
from app import config as cfg
from app.repositories.supabase import uid

FIXTURES = cfg.ROOT / "backend/fixtures"


def clean(raw, mime=None):
    if len(raw) > 8_000_000:
        raise ValueError("Taille")
    with Image.open(BytesIO(raw), formats=["JPEG", "PNG", "WEBP"]) as img:
        if (
            img.width * img.height > 12_000_000
            or min(img.size) < 32
            or getattr(img, "is_animated", False)
        ):
            raise ValueError("Dimensions")
        if mime and Image.MIME[img.format] != mime:
            raise ValueError("Type")
        rgb = ImageOps.exif_transpose(img).convert("RGB")
        rgb.thumbnail((1800, 1800))
        rgb.info.clear()
        buf = BytesIO()
        rgb.save(buf, format="PNG")
        return buf.getvalue()


def storage(method, name, raw=None):
    if (
        not cfg.URL.startswith("https://")
        or not cfg.KEY
        or not re.fullmatch(r"[a-zA-Z0-9_-]+", cfg.BUCKET)
    ):
        raise RuntimeError("Storage privé non configuré")
    url = f"{cfg.URL}/storage/v1/object/{cfg.BUCKET}/{name}"
    resp = httpx.request(
        method,
        url,
        headers={
            "Authorization": "Bearer " + cfg.KEY,
            "apikey": cfg.KEY,
            "Content-Type": "image/png",
            "x-upsert": "false",
        },
        content=raw,
        timeout=25,
    )
    resp.raise_for_status()
    return resp.content


def save(raw):
    name = uid() + ".png"
    if cfg.DATABASE:
        storage("POST", name, raw)
    else:
        folder = cfg.DATA / "assets"
        folder.mkdir(exist_ok=True, parents=True)
        with (folder / name).open("xb") as file:
            file.write(raw)
    return name


def read(name):
    if not re.fullmatch(r"(?:[a-z]+|[0-9a-f-]{36})\.png", name):
        raise ValueError("Nom")
    if (FIXTURES / name).is_file():
        return (FIXTURES / name).read_bytes()
    return (
        storage("GET", name)
        if cfg.DATABASE
        else (cfg.DATA / "assets" / name).read_bytes()
    )
