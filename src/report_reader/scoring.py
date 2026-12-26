"""Compare a reading with the answer key.

Scoring is kept apart from the checks, so a bug in a check can't hide itself in the score.
"""

import re

SCORED_KINDS = ("rating", "number", "test")


def _words(label: str, test_name: str | None) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", f"{label} {test_name or ''}".lower()))


def _similarity(a: set[str], b: set[str]) -> float:
    """How alike two labels are: 1 means the same words, 0 means none in common."""
    return len(a & b) / len(a | b) if a | b else 0.0


def expected_value(answer: dict):
    """The right value for one answer-key row. None means the reader should leave it blank."""
    value = answer.get("value")
    if answer["kind"] == "test":
        score, out_of = value["score"], value["out_of"]
        if score is None or out_of is None or out_of <= 0 or score > out_of:
            return None
        return (score, out_of)
    if value is None or answer.get("issue", "none") != "none":
        return None
    if answer["kind"] == "number":
        scale_max = answer.get("scale_max")
        return None if scale_max and value > scale_max else value
    return value.strip().lower()


def read_value(item):
    """The value read for one item, in the same form as expected_value."""
    if item.kind == "test":
        if item.test is None or item.test.score is None or item.test.out_of is None:
            return None
        return (item.test.score, item.test.out_of)
    if item.kind == "number":
        return item.value_number
    return item.value_text.strip().lower() if item.value_text else None


def pair_up(answers: list[dict], items: list) -> list[tuple[dict, object | None]]:
    """Match each answer to one item of the same kind, the most alike labels first.

    Forms word their labels differently from the answer key ("Cells: effort" and
    "Cells - Effort (1-4)"), and Claude sometimes reads an extra row, such as the year group.
    Order on the form only decides between labels that are equally alike.
    """
    pairs = []
    for kind in SCORED_KINDS:
        wanted = [a for a in answers if a["kind"] == kind]
        found = [i for i in items if i.kind == kind]

        options = []
        for w, answer in enumerate(wanted):
            name = answer["value"].get("name") if kind == "test" else None
            answer_words = _words(answer["label"], name)
            for f, item in enumerate(found):
                item_words = _words(item.label, item.test.name if item.test else None)
                options.append((-_similarity(answer_words, item_words), abs(w - f), w, f))

        matched, used = {}, set()
        for _, _, w, f in sorted(options):
            if w not in matched and f not in used:
                matched[w] = found[f]
                used.add(f)
        pairs += [(answer, matched.get(w)) for w, answer in enumerate(wanted)]
    return pairs


def _show(value) -> str:
    if value is None:
        return "blank"
    if isinstance(value, tuple):
        return f"{value[0]:g}/{value[1]:g}"
    return value if isinstance(value, str) else f"{value:g}"


def wrong_values(answers: list[dict], items: list) -> tuple[list[str], int]:
    """Return a description of each wrong value, and how many values were scored."""
    pairs = pair_up(answers, items)
    wrong = []
    for answer, item in pairs:
        want = expected_value(answer)
        got = read_value(item) if item is not None else "missing"
        if got != want:
            wrong.append(f"{answer['label']}: wanted {_show(want)}, got {_show(got)}")
    return wrong, len(pairs)
