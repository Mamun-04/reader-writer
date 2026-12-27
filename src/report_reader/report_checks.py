"""Check a written report against the facts. No AI is used here."""

import re


def numbers_in(text: str) -> list[str]:
    """Every number or score in some text, such as "4" or "33/40"."""
    return re.findall(r"\d+/\d+|\d+", text.replace(" out of ", "/"))


def unknown_numbers(report: str, facts: list[str]) -> list[str]:
    """Numbers in the report that are not in the facts."""
    allowed = numbers_in("\n".join(facts))
    unknown = []
    for number in numbers_in(report):
        if number not in allowed:
            unknown.append(number)
    return unknown
