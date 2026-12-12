"""Répartir les paragraphes entre feuillets en tenant compte des deux images."""

from math import ceil


def pages(draft):
    lines = draft["segments"]
    # Hauteur approximative exprimée en lignes de texte, titres et répliques compris.
    heights = [
        ceil(len(s["text"]) / 82) + 0.6 if s["speaker"] == "parent" else 3.8
        for s in lines
    ]
    count = min(len(lines), max(2, ceil((sum(heights) + 38) / 39)))
    result = []
    start = 0
    extras = [0] * count
    extras[0] = 14
    extras[1] = 10
    extras[-1] += 14
    for i in range(count - 1):
        target = (sum(heights[start:]) + sum(extras[i:])) / (count - i) - extras[i]
        end = min(
            range(start + 1, len(lines) - (count - i) + 2),
            key=lambda j: abs(sum(heights[start:j]) - target),
        )
        result.append(lines[start:end])
        start = end
    return result + [lines[start:]]
