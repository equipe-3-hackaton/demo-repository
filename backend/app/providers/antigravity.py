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
            env = {
                k: os.environ[k]
                for k in ("PATH", "HOME", "USER", "LANG", "SYSTEMROOT")
                if k in os.environ
            }
            proc = await asyncio.create_subprocess_exec(
                *args,
                cwd=cwd,
                env=env,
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
