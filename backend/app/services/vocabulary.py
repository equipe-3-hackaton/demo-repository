from collections import Counter
import unicodedata
import re

COMMON = set(
    "le la les un une des de du je tu il elle on nous vous ils elles dans sur et avec sous pour ma mon ta ton son sa ce cette à ici là voir viens vite regarde écoute oui non est c ça ne pas ai a y qui que tout en au moi toi j l d".split()
)


def words(text):
    return re.findall(r"[^\W\d_]+", unicodedata.normalize("NFC", text).casefold())


def adapt(profile, feedback):
    delta = {"easy": 1, "hard": -1, "perfect": 0}[feedback]
    return dict(
        profile,
        feedback=feedback,
        line=max(6, min(18, profile["line"] + delta * 2)),
        new=max(2, min(10, profile["new"] + delta)),
        font=min(22, max(15, profile["font"] - delta)),
    )


def assess(story, draft):
    lines = [words(s["text"]) for s in draft["segments"] if s["speaker"] == "child"]
    counts = Counter(word for line in lines for word in line)
    known = (
        COMMON
        | {v["word"] for v in story["vocab_seen"]}
        | {c["name"].casefold() for c in story["characters"]}
    )
    return dict(
        counts=dict(counts),
        new=sorted(set(counts) - known),
        longest=max(map(len, lines)),
    )
