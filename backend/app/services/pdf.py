"""Les deux feuillets sont rendus par React et le navigateur en A4."""


def pages(draft):
    lines = draft["segments"]
    cut = min(
        range(1, len(lines)),
        key=lambda i: abs(
            sum(len(s["text"]) + 60 for s in lines[:i])
            - sum(len(s["text"]) + 60 for s in lines[i:])
        ),
    )
    return [lines[:cut], lines[cut:]]
