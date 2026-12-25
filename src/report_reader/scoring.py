"""Compare a reading with the answer key.

Scoring is kept apart from the checks, so a bug in a check can't hide itself in the score.
"""

import re
from collections import defaultdict

SCORED_KINDS = ("rating", "number", "test")


def _key(label: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", label.lower()).strip()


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
    """Match each answer to one item of the same kind: by label first, then by order.

    Forms word their labels differently from the answer key ("Test" and "Latest test"), so
    whatever has no exact label match is paired in the order it appears on the form.
    """
    pairs = []
    for kind in SCORED_KINDS:
        by_label = defaultdict(list)
        pool = [i for i in items if i.kind == kind]
        for item in pool:
            by_label[_key(item.label)].append(item)

        matched, unmatched = {}, []
        wanted = [a for a in answers if a["kind"] == kind]
        for n, answer in enumerate(wanted):
            same_label = by_label[_key(answer["label"])]
            if same_label:
                matched[n] = same_label.pop(0)
            else:
                unmatched.append(n)

        used = {id(i) for i in matched.values()}
        left_over = [i for i in pool if id(i) not in used]
        matched.update(zip(unmatched, left_over, strict=False))
        pairs += [(answer, matched.get(n)) for n, answer in enumerate(wanted)]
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
