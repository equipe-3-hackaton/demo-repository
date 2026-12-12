import asyncio
import json
import os
import tempfile
from pathlib import Path
from app import config as cfg

gate = asyncio.Semaphore(cfg.CONCURRENT_AGENTS)


class ProviderError(Exception):
    pass


async def run(prompt, schema, model, images):
    async with gate:
        with tempfile.TemporaryDirectory(prefix="plume-") as cwd:
            deny = [
                "command(*)",
                "write_file(*)",
                "read_url(*)",
                "execute_url(*)",
                "mcp(*)",
            ]
            if not images:
                deny.append("read_file(*)")
            else:
                for index, raw in enumerate(images):
                    Path(cwd, f"image{index + 1}.png").write_bytes(raw)
                prompt = (
                    f"Examine obligatoirement les {len(images)} fichiers image1.png à image{len(images)}.png du dossier courant avec ton outil de lecture. "
                    + prompt
                )
            settings = dict(
                agentMode="plan",
                allowNonWorkspaceAccess=False,
                permissions=dict(deny=deny),
            )
            args = [
                cfg.AGY,
                "-p",
                prompt,
                "--effort",
                "low",
                "--output-format",
                "json",
                "--json-schema",
                json.dumps(schema.model_json_schema()),
                "--sandbox",
                "--disable-slash-commands",
                "--settings",
                json.dumps(settings),
                "--print-timeout",
                str(cfg.CALL_TIMEOUT) + "s",
            ]
            if model:
                args.extend(["--model", model])
            proc = await asyncio.create_subprocess_exec(
                *args,
                cwd=cwd,
                env=cli_env(),
                stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            try:
                out, err = await asyncio.wait_for(proc.communicate(), cfg.CALL_TIMEOUT)
            except BaseException:
                if proc.returncode is None:
                    proc.kill()
                    await proc.wait()
                raise
            try:
                result = json.loads(out)
            except ValueError:
                result = {}
            if proc.returncode or result.get("status") != "SUCCESS":
                message = (err + out).lower()
                if any(
                    s in message
                    for s in (b"quota", b"rate limit", b"resource_exhausted")
                ):
                    raise ProviderError("Quota Antigravity atteint.")
                if any(s in message for s in (b"auth", b"login", b"sign in")):
                    raise ProviderError("Connexion requise. Exécuter agy login.")
                raise ProviderError("Échec du CLI. Vérifier agy et ses permissions.")
            usage = {
                k: v
                for k, v in (result.get("usage") or {}).items()
                if isinstance(v, int)
            }
            usage.update(
                turns=result.get("num_turns"),
                duration_seconds=result.get("duration_seconds"),
            )
            return result.get("structured_output"), usage


def cli_env():
    return {
        k: os.environ[k]
        for k in ("PATH", "HOME", "USER", "LANG", "SYSTEMROOT")
        if k in os.environ
    }


def quota():
    """Only keep quota counters. Never expose the CLI account or its raw output."""
    import subprocess

    try:
        with tempfile.TemporaryDirectory(prefix="plume-usage-") as cwd:
            usage = subprocess.run(
                [cfg.AGY, "usage", "--json"],
                env=cli_env(),
                cwd=cwd,
                capture_output=True,
                timeout=8,
                check=True,
            )
        groups = json.loads(usage.stdout)["command"]["data"]["groups"]
        buckets = [
            b
            for g in groups
            if g["name"] == "Gemini Models"
            for b in g["buckets"]
            if isinstance(b.get("remaining_fraction"), (int, float))
        ]
        if buckets:
            b = min(buckets, key=lambda x: x["remaining_fraction"])
            return dict(
                remaining=b["remaining_fraction"],
                reset=b.get("reset_time"),
                window=b.get("window"),
            )
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError):
        return None
