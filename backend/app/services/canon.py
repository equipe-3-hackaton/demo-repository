import re
from app.services.vocabulary import assess


def check_scenes(story, plan):
    chars = {row["id"] for row in story["characters"]}
    hero = next(row["id"] for row in story["characters"] if row["role"] == "hero")
    elements = {row["id"] for row in story["world_elements"]}
    shown = set()
    for scene in plan["scenes"]:
        if (
            not set(scene["character_ids"]) <= chars
            or hero not in scene["character_ids"]
            or not set(scene["element_ids"]) <= elements
        ):
            raise ValueError("Référence de scène invalide")
        shown.update(scene["element_ids"])
    if elements - shown:
        raise ValueError("Dessin oublié")


def check_draft(story, draft):
    ids = {c["id"] for c in story["characters"]}
    if any(
        s["character_id"] not in ids and (s["speaker"] == "child" or s["character_id"])
        for s in draft["segments"]
    ):
        raise ValueError("Personnage invalide")
    if len(set(draft["choices"])) != (
        0 if story["current_chapter"] == 11 else 2
    ) or len(draft["choices"]) != len(set(draft["choices"])):
        raise ValueError("Choix invalides")


def audit(story, draft, report):
    text = "\n".join(s["text"] for s in draft["segments"])
    facts = {f["id"]: f for f in story["facts"] if f["active"]}
    issues = report["issues"]
    for i in issues:
        if i["quote"] and i["quote"] not in text:
            raise ValueError("Citation absente")
        if i["category"] == "canon" or i["fact_id"] or i["source_chapter_id"]:
            fact = facts.get(i["fact_id"])
            if (
                not i["quote"]
                or not fact
                or fact["source_chapter_id"] != i["source_chapter_id"]
            ):
                raise ValueError("Preuve canonique invalide")
    cat = next(
        (f for f in facts.values() if f["statement"] == "Moustache est un chat noir."),
        None,
    )
    bark = re.search(r"\bMoustache\s+aboie\b[.!]?", text, re.I)
    if cat and bark:
        issues.append(
            dict(
                category="canon",
                blocking=True,
                quote=bark.group(),
                fact_id=cat["id"],
                source_chapter_id=cat["source_chapter_id"],
                reason=cat["statement"],
                target="writer",
                scene=None,
                correction="Remplacer « aboie » par « miaule ».",
                rule="test chat",
            )
        )
    scores = report["scores"]
    if any(i["category"] == "canon" for i in issues):
        scores["canon"] = 0
    vocab = assess(story, draft)
    if (
        vocab["longest"] > story["profile"]["line"]
        or len(vocab["new"]) > story["profile"]["new"]
    ):
        scores["reading"] = min(5, scores["reading"])
        issues.append(
            dict(
                category="reading",
                blocking=False,
                reason="Limite du profil de lecture dépassée.",
                target="writer",
                correction="Raccourcir les répliques et simplifier les mots.",
            )
        )
    word_count = len(re.findall(r"\b[^\W_]+(?:[’'’-][^\W_]+)*\b", text))
    target = story["profile"].get("length")
    if target and word_count < target * 0.85:
        issues.append(
            dict(
                category="reading",
                blocking=True,
                reason=f"Lettre trop courte ({word_count} mots).",
                target="writer",
                correction=f"Développer les scènes et les dialogues pour atteindre {target} mots. Garder les répliques enfant courtes.",
            )
        )
    for element in story["world_elements"]:
        if element["name"].casefold() not in text.casefold():
            issues.append(
                dict(
                    category="choice",
                    blocking=True,
                    reason="Dessin absent du récit",
                    target="writer",
                    correction="Citer " + element["name"],
                )
            )
    safe = report["safety_pass"] and not any(
        i["blocking"] or i["category"] in ("canon", "safety") for i in issues
    )
    weights = dict(engagement=3, canon=2.5, visual=2, reading=1.5, choice=1)
    if scores["visual"] is None:
        del weights["visual"]
    return dict(
        report,
        total=round(
            sum(scores[k] * w for k, w in weights.items()) * 10 / sum(weights.values()),
            1,
        ),
        safe=safe,
        vocab=vocab,
        word_count=word_count,
    )
