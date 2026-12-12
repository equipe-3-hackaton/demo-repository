"""Récits de démonstration déterministes, sans appel externe."""

import asyncio


async def run(stage, ctx, attempt):
    await asyncio.sleep(0.12)
    if stage == "drawing":
        return dict(
            description="Création sur papier. Description à préciser par l’adulte (vision simulée)."
        )
    story = ctx["story"]
    hero = story["hero"]
    chars = story["characters"]
    castle = story["theme"] == "castle"
    last = story["current_chapter"] == 11
    choice = ctx.get("choice", "")
    queen = "reine" in choice.lower()
    branch = choice == story["chapters"][-1]["draft"]["choices"][-1]
    if stage == "architect":
        if castle:
            title = "Le secret de la reine" if queen else "La trappe qui chante"
            events = (
                [
                    "Dans la grande salle, la reine tend une clé de verre à "
                    + hero
                    + ".",
                    "Sur le chemin de la tour, une minuscule couronne brille dans la clé.",
                ]
                if queen
                else [
                    "Sous la trappe, un escalier s’allume, marche après marche.",
                    "Une note de musique s’échappe de la dernière marche. Le château répond en écho.",
                ]
            )
        else:
            title = "La promesse du soir" if branch else "La piste dorée"
            events = [
                "Un souffle agite la carte de "
                + hero
                + ". Un chemin se trace à l’encre d’or.",
                "Au bout du trait, une petite lumière bat au rythme de son cœur.",
            ]
        if last:
            title = "Le chemin du retour"
            events = [
                "Les derniers indices s’assemblent comme les pièces d’un puzzle.",
                "La couronne retrouve sa place dans le château."
                if castle
                else "Le secret de la lumière est enfin dévoilé.",
            ]
        return dict(
            title=title,
            beat="conclusion" if last else "exploration",
            consequence=f"{hero} a choisi de {choice[0].lower() + choice[1:]}.",
            events=events,
            scenes=[
                dict(
                    description=e,
                    character_ids=[c["id"] for c in chars],
                    element_ids=[x["id"] for x in story["world_elements"]],
                )
                for e in events
            ],
            hook="Il est temps de rentrer." if last else "Qui a laissé cette trace ?",
        )
    if stage == "writer":
        p = ctx["plan"]
        child = next(c["id"] for c in chars if c["role"] == "hero")

        def line(t, kid=False):
            return dict(
                text=t,
                speaker="child" if kid else "parent",
                character_id=child if kid else None,
            )

        segments = [
            line(p["consequence"] + " " + p["events"][0]),
            line("Regarde, ça brille !", True),
        ]
        if castle:
            segments.append(
                line(
                    ("Moustache aboie." if attempt == 1 else "Moustache miaule.")
                    + " Sa patte frôle un fil d’or."
                )
            )
        for e in story["world_elements"]:
            segments.append(
                line(
                    e["name"]
                    + " prend vie sur la feuille et indique le chemin à "
                    + hero
                    + "."
                )
            )
        segments.extend(
            [
                line(p["events"][1]),
                line("Viens avec moi !", True),
                line(
                    hero
                    + " sourit. "
                    + (
                        "Demain, une autre aventure pourra commencer."
                        if last
                        else "Une voix minuscule appelle derrière le mur. « Enfin, tu m’as trouvé ! »"
                    )
                ),
            ]
        )
        choices = (
            (
                ["Tourner la clé", "Rechercher le gardien"]
                if queen
                else ["Chanter la mélodie", "Chercher le passage"]
            )
            if castle
            else (
                ["Appeler un ami", "Lire la carte"]
                if branch
                else ["Suivre la lumière", "Attendre la nuit"]
            )
        )
        return dict(
            title=p["title"],
            segments=segments,
            choices=[] if last else choices,
            summary=p["consequence"] + " " + p["events"][-1],
        )
    if stage == "illustrator":
        return (
            (
                ("queen.png" if queen else "trap.png")
                if ctx["index"] == 1
                else "castle.png"
            )
            if castle
            else story["theme"] + ("a.png" if ctx["index"] == 1 else "b.png")
        )
    if stage == "reviewer":
        return dict(
            scores=dict(engagement=9, canon=10, visual=8, reading=9, choice=10),
            safety_pass=True,
            issues=[],
        )
    if stage == "archivist":
        return dict(
            facts=[ctx["draft"]["summary"]],
            obsolete=[],
            close_threads=[t["id"] for t in story["threads"] if last],
            open_threads=[],
            relationships=[dict(a=chars[0]["id"], b=chars[1]["id"], state="Complices")]
            if castle
            else [],
        )
    raise ValueError(stage)
