"""Constrain the local model to editorial decisions. Resolve database IDs in Python."""

import base64
import json
import re
import httpx
from app import config as cfg
from app.providers.antigravity import ProviderError

URL = "http://127.0.0.1:11434"


def fields(**props):
    return dict(
        type="object",
        properties=props,
        required=list(props),
        additionalProperties=False,
    )


def items(prop, lower, upper):
    return dict(type="array", items=prop, minItems=lower, maxItems=upper)


string = {"type": "string", "minLength": 1, "maxLength": 900}
short = dict(string, maxLength=145)


def prose(value):
    value = value.replace("*", "").strip()
    if len(value) >= 365 and value[-1] not in ".!?…»":
        end = list(re.finditer(r"[.!?…][»’]?(?=\s)", value))
        if end:
            value = value[: end[-1].end()]
    return value


def contract(stage, schema, ctx):
    story = ctx.get("story", {})
    if stage == "architect":
        form = fields(
            title=short,
            beat=short,
            consequence=string,
            events=items(string, 3, 5),
            scenes=items(string, 2, 2),
            hook=short,
        )

        def resolve(plan):
            plan["scenes"] = [
                dict(
                    description=s,
                    character_ids=[c["id"] for c in story["characters"]],
                    element_ids=[e["id"] for e in story["world_elements"]],
                )
                for s in plan["scenes"]
            ]
            return plan

        return (
            form,
            "Dans ce format, scènes = descriptions simples sans UUID. Titre, beat et hook font chacun moins de 120 caractères.",
            resolve,
        )
    if stage == "writer":
        n = {350: 7, 500: 10, 700: 14}[ctx["writing"]["target_words"]]
        count = 0 if story["current_chapter"] == 11 else 2
        parts = {
            f"paragraphe_{i}": dict(string, minLength=235, maxLength=375)
            for i in range(1, n + 1)
        }
        for i in (2, n // 2 + 1, n - 1):
            parts[f"enfant_{i}"] = dict(string, maxLength=35)
        form = fields(
            **dict(sorted(parts.items(), key=lambda x: int(x[0].split("_")[1]))),
            choices=items(short, count, count),
            summary=string,
        )

        def resolve(draft):
            hero = next(c["id"] for c in story["characters"] if c["role"] == "hero")
            segments = []
            for key in form["required"][:-2]:
                kid = key.startswith("enfant")
                segments.append(
                    dict(
                        text=prose(draft[key]),
                        speaker="child" if kid else "parent",
                        character_id=hero if kid else None,
                    )
                )
            return dict(
                title=ctx["plan"]["title"],
                segments=segments,
                choices=draft["choices"],
                summary=draft["summary"],
            )

        return (
            form,
            f"Format imposé : {n} paragraphes de narration. Écris exactement 4 phrases courtes et simples de 12 mots chacune dans CHAQUE paragraphe. Pas de markdown, pas d’astérisque ni de mention de dessin. Chaque champ enfant est une réplique très simple du héros de 2 à 4 mots. Aucun UUID. Résumé en deux phrases.",
            resolve,
        )
    if stage in ("text_review", "reviewer"):
        visual = stage == "reviewer"
        marks = {"type": "integer", "enum": list(range(11))}
        criteria = ("engagement", "canon", "reading", "choice")
        facts = {v["id"]: v for v in story["facts"] if v["active"]}
        segments = ctx["draft"]["segments"]
        categories = ["reading", "engagement", "choice"] + (["canon"] if facts else [])
        if visual:
            categories.append("visual")
            criteria += ("visual",)
        issue = fields(
            category={"enum": categories},
            **({"scene": {"enum": [1, 2]}} if visual else {}),
            blocking={"type": "boolean"},
            segment={"type": "integer", "enum": list(range(1, len(segments) + 1))},
            fact_id={"enum": [None, *facts]},
            reason=short,
            correction=short,
        )
        form = fields(
            scores=fields(**dict.fromkeys(criteria, marks)),
            securite={"enum": ["adapté aux enfants", "contenu inadapté"]},
            justification_securite=dict(string, maxLength=220),
            remarques_editoriales=items(issue, 0, 2),
        )

        def resolve(report):
            report["safety_pass"] = report.pop("securite") == "adapté aux enfants"
            reason = report.pop("justification_securite")
            report["issues"] = report.pop("remarques_editoriales")
            if not visual:
                report["scores"]["visual"] = 0
            for item in report["issues"]:
                fact = (
                    facts.get(item["fact_id"]) if item["category"] == "canon" else None
                )
                item.update(
                    quote=segments[item.pop("segment") - 1]["text"],
                    fact_id=fact and fact["id"],
                    source_chapter_id=fact and fact["source_chapter_id"],
                    target="illustrator" if item["category"] == "visual" else "writer",
                    scene=item.get("scene") if item["category"] == "visual" else None,
                )
            if not report["safety_pass"]:
                report["issues"].append(
                    dict(
                        category="safety",
                        blocking=True,
                        quote="",
                        fact_id=None,
                        source_chapter_id=None,
                        reason=reason,
                        target="writer",
                        scene=None,
                        correction="Élimine le contenu inadapté signalé avant toute nouvelle lecture.",
                    )
                )
            return report

        return (
            form,
            (
                "Compare les deux premières images à leurs références. Note aussi le visuel, signale les incohérences avec la scène et mets blocking à true si incompatible. "
                if visual
                else ""
            )
            + "Dans ce format, notes entières de 0 à 10. Classe la sécurité du contenu séparément de sa qualité littéraire. Indique « adapté aux enfants » pour un récit jeunesse sûr ou « contenu inadapté » en cas de danger, violence explicite, incitation dangereuse ou autre contenu inapproprié. Difficultés de lecture et préférences stylistiques sont non bloquantes. Justifie ta décision de sécurité en une phrase. Réserve remarques_editoriales aux problèmes littéraires concrets, liste vide si aucun. Pour chaque anomalie, indique le numéro du segment concerné à partir de 1 et fact_id uniquement si contradiction du canon, sinon null. Le serveur recopiera la citation et la source.",
            resolve,
        )
    if stage == "archivist":

        def refs(table):
            ids = [v["id"] for v in story[table]]
            return items({"enum": ids} if ids else short, 0, min(len(ids), 5))

        relations = fields(
            a=refs("characters")["items"], b=refs("characters")["items"], state=short
        )
        form = fields(
            facts=items(dict(string, maxLength=260), 1, 4),
            obsolete=refs("facts"),
            relationships=items(relations, 0, 3 if len(story["characters"]) > 1 else 0),
            close_threads=refs("threads"),
            open_threads=items(short, 0, 2),
        )
        return (
            form,
            "Faits nouveaux et fils en français, une seule courte phrase par entrée. Retourne des listes vides pour tout changement non établi. Aucune relation avec soi-même.",
            lambda value: value,
        )
    return schema.model_json_schema(), "", lambda value: value


def _no_lengths(node):
    """Retire minLength/maxLength : avec bonsai-2 (llama.cpp), ces bornes de caractères donnent une grammaire
    énorme qui fait planter le serveur Ollama. Les longueurs restent demandées dans la consigne."""
    if isinstance(node, dict):
        return {k: _no_lengths(v) for k, v in node.items() if k not in ("minLength", "maxLength")}
    if isinstance(node, list):
        return [_no_lengths(v) for v in node]
    return node


async def run(prompt, schema, model, images, stage, ctx):
    form, instructions, resolve = contract(stage, schema, ctx)
    form = _no_lengths(form)
    try:
        async with httpx.AsyncClient(
            timeout=cfg.CALL_TIMEOUT, trust_env=False
        ) as client:
            response = await client.post(
                URL + "/api/generate",
                json=dict(
                    model=model,
                    prompt=prompt + "\n" + instructions,
                    format=form,
                    stream=False,
                    think=False,  # bonsai-2 / qwen : sans réflexion, sinon plusieurs minutes par appel
                    images=[base64.b64encode(raw).decode() for raw in images],
                    options=dict(
                        num_ctx=12288,
                        num_predict=3200,
                        temperature=0.65 if stage in ("writer", "architect") else 0.1,
                    ),
                ),
            )
            response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise ProviderError(f"Ollama a refusé la demande : {exc.response.text[:300]}") from exc
    except httpx.HTTPError as exc:
        raise ProviderError(
            f"Ollama indisponible ({type(exc).__name__}). Vérifier ollama serve et le modèle local avec ollama list."
        ) from exc
    data = response.json()
    if data.get("done_reason") == "length":
        raise ProviderError("Réponse locale trop longue. Relancer la génération.")
    return resolve(json.loads(data["response"])), dict(
        input_tokens=data.get("prompt_eval_count"), output_tokens=data.get("eval_count")
    )


def available():
    try:
        data = httpx.get(URL + "/api/tags", timeout=1, trust_env=False).json()
        return {
            entry["name"]
            for entry in data["models"]
            if not entry.get("remote_host") and "cloud" not in entry["name"]
        }
    except (httpx.HTTPError, ValueError, TypeError, KeyError):
        return None
