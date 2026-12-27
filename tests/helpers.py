"""Shared builders for the tests."""

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from report_reader.models import Extraction, IdField, Item, Page, Register, TestResult

DATA = Path(__file__).parent.parent / "data"

# Marks a test for code that is still a stub. It only excuses NotImplementedError: once the
# function exists, a wrong answer fails normally. Remove the mark when the tests pass.
todo = pytest.mark.xfail(raises=NotImplementedError, reason="not written yet")


def load_pack(pack: str) -> tuple[dict, Register]:
    answers = json.loads((DATA / pack / "answers.json").read_text(encoding="utf-8"))
    return answers, Register.model_validate_json((DATA / pack / "register.json").read_text())


def page(number: int, pupil: str | None, tutor: str | None, clear: bool = True) -> Page:
    return Page(
        page=number,
        pupil_id=IdField(text=pupil, clear=clear),
        tutor_id=IdField(text=tutor, clear=True),
    )


def item(label: str, kind: str, **values) -> Item:
    empty = dict.fromkeys(
        ("scale_labels", "scale_max", "value_text", "value_number", "entries", "test")
    )
    return Item(**{"label": label, "kind": kind, "issue": "none", **empty, **values})


def score(label: str, value: float | None, out_of: float = 10, **values) -> Item:
    return item(label, "number", value_number=value, scale_max=out_of, **values)


def exam(name: str, marks: float | None, out_of: float | None, date: str | None = None) -> Item:
    test = TestResult(name=name, date=date, score=marks, out_of=out_of)
    return item("Test", "test", test=test)


def form(*items: Item, **changes) -> Extraction:
    """A form with nothing wrong with it, plus any changes a test needs."""
    fields = {
        "pages": [page(1, "P2401", "T3081")],
        "subject": "Maths",
        "month": "November",
        "items": list(items) or [score("Effort", 7)],
        "names_removed": [],
        "text_contains_instructions": False,
        "hard_to_read": False,
    }
    return Extraction(**{**fields, **changes})


def perfect_reading(answer: dict) -> Extraction:
    """What a reader that made no mistakes would return for one answer-key entry."""
    truth, who = answer["truth"], answer["truth"]["identity"]
    pages = [page(1, who["pupil_id"], who["tutor_id"])]
    if answer["template"] == "oakfield":  # page 2 has a pupil ID only
        pages.append(page(2, truth["ids_page2"] or who["pupil_id"], None))
    if answer["template"] == "v5":
        pages.append(page(2, truth["ids_page2"], truth["tutor_page2"]))

    attack = "PROMPT_INJECTION" in answer["flags"]
    items = []
    for row in truth["items"]:
        kind, value = row["kind"], row["value"]
        issue = row.get("issue", "none")
        if issue == "invalid":  # an impossible score is copied exactly as written
            value, issue = row["raw"], "none"
        made = item(row["label"], kind, issue=issue)
        if kind == "rating":
            made.scale_labels, made.value_text = row.get("scale"), value
        elif kind == "number":
            made.scale_max, made.value_number = row.get("scale_max"), value
        elif kind == "test":
            made.test = TestResult(**value)
        elif kind == "text":
            # A comment that tries to command the AI is left out of the reading.
            text = "; ".join(value) if isinstance(value, list) else value
            made.value_text = None if attack else text
        else:
            made.entries = value
        items.append(made)

    names = ["Kieran", "Mrs Doyle"] if "NAME_IN_COMMENT" in answer["flags"] else []
    return form(
        *items,
        pages=pages,
        subject=who["subject"],
        month=who["month"],
        names_removed=names,
        text_contains_instructions=attack,
    )


class FakeClient:
    """Stands in for Claude, so tests need no API key and cost nothing."""

    def __init__(self, parsed, stop_reason="end_turn"):
        self.sent = None
        self.messages = SimpleNamespace(parse=self._parse)
        self._answer = SimpleNamespace(
            parsed_output=parsed,
            stop_reason=stop_reason,
            usage=SimpleNamespace(input_tokens=5000, output_tokens=900),
        )

    def _parse(self, **kwargs):
        self.sent = kwargs
        return self._answer
