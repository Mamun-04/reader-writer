"""Run the reader on every mock form and score it against the answer keys.

Each reading is saved in results/readings/, so scoring again after changing a check is free.
"""

import json
from dataclasses import dataclass, field
from pathlib import Path

from .checks import check_form
from .config import FAST_MODEL, cost_usd
from .gate import gated_read
from .models import CheckResult, Extraction, Outcome, Reading, Register
from .reader import read_form
from .scoring import wrong_values

PACKS = ("centres", "weekly", "months", "attacks", "messy", "autumn")


class NoSavedReading(Exception):
    """Offline mode needed a reading that has not been saved yet."""


@dataclass
class FormResult:
    name: str
    wanted: str
    outcome: str | None  # None until check_form is written
    missing_flags: list[str]
    wrong: list[str]
    values: int
    reads: list[Reading] = field(default_factory=list)

    @property
    def cost(self) -> float:
        return sum(cost_usd(r.model, r.input_tokens, r.output_tokens) for r in self.reads)

    @property
    def as_expected(self) -> bool:
        return self.outcome == self.wanted and not self.missing_flags


class SavedReads:
    """Gives out read 1, read 2 and so on for one form, calling the API only when needed."""

    def __init__(self, pdf: Path, folder: Path, offline: bool, fresh: bool):
        self.pdf, self.folder, self.offline, self.fresh = pdf, folder, offline, fresh
        self.made: list[Reading] = []

    def __call__(self, model: str) -> Extraction:
        path = self.folder / f"{self.pdf.stem}.read{len(self.made) + 1}.{model}.json"
        if path.exists() and not self.fresh:
            reading = Reading.model_validate_json(path.read_text(encoding="utf-8"))
        elif self.offline:
            raise NoSavedReading(path.name)
        else:
            reading = read_form(self.pdf, model=model)
            self.folder.mkdir(parents=True, exist_ok=True)
            path.write_text(reading.model_dump_json(indent=1), encoding="utf-8")
        self.made.append(reading)
        return reading.extraction


def read_and_check(
    reads: SavedReads, register: Register, single: bool, first: str, second: str
) -> tuple[Extraction, CheckResult | None]:
    """Use the gate if it is written, then the checks alone, then the raw reading."""
    if not single:
        try:
            result = gated_read(reads, register, first, second)
            return result.cleaned, result
        except NotImplementedError as error:
            if error.args != ("gated_read",) and error.args != ("merge_readings",):
                raise
            # Not written yet. Start again from read 1, reusing anything just saved.
            reads.made, reads.fresh = [], False
    extraction = reads(first)
    try:
        result = check_form(extraction, register)
    except NotImplementedError:
        return extraction, None
    return result.cleaned, result


def checked_form(root: Path, name: str) -> tuple[str, CheckResult]:
    """Read and check the first mock form whose name starts with `name`, reusing saved readings."""
    for pack in PACKS:
        folder = root / "data" / pack
        for pdf in sorted((folder / "scans").glob(f"{name}*.pdf")):
            register = Register.model_validate_json((folder / "register.json").read_text())
            reads = SavedReads(pdf, root / "results" / "readings", offline=False, fresh=False)
            return pdf.stem, gated_read(reads, register)
    raise FileNotFoundError(f"No mock form starts with {name}")


def evaluate(
    root: Path,
    only: list[str],
    offline: bool = False,
    fresh: bool = False,
    single: bool = False,
    first: str = FAST_MODEL,
    second: str = FAST_MODEL,
) -> tuple[list[FormResult], list[str]]:
    """Return the scored forms and the names of forms skipped because nothing was saved."""
    results, skipped = [], []
    for pack in PACKS:
        folder = root / "data" / pack
        answers = json.loads((folder / "answers.json").read_text(encoding="utf-8"))
        register = Register.model_validate_json((folder / "register.json").read_text())
        for name, answer in sorted(answers.items()):
            if only and not any(name.startswith(prefix) for prefix in only):
                continue
            pdf = folder / "scans" / f"{name}.pdf"
            reads = SavedReads(pdf, root / "results" / "readings", offline, fresh)
            try:
                extraction, result = read_and_check(reads, register, single, first, second)
            except NoSavedReading:
                skipped.append(name)
                continue
            raised = {f.code for f in result.flags} if result else set()
            wrong, values = wrong_values(answer["truth"]["items"], extraction.items)
            results.append(
                FormResult(
                    name=name,
                    wanted=answer["disposition"],
                    outcome=result.outcome if result else None,
                    missing_flags=[f for f in answer["flags"] if f not in raised] if result else [],
                    wrong=wrong,
                    values=values,
                    reads=reads.made,
                )
            )
            print(".", end="", flush=True)
    print()
    return results, skipped


def summary(results: list[FormResult]) -> str:
    """A Markdown report, failures included."""
    forms = len(results)
    values = sum(r.values for r in results)
    right = values - sum(len(r.wrong) for r in results)
    cost = sum(r.cost for r in results)
    checked = all(r.outcome is not None for r in results)
    lines = [
        "# Results",
        "",
        f"- Forms: {forms}",
        f"- Values read correctly: {right}/{values} ({right / values:.1%})",
        f"- Cost: ${cost:.3f} in total, ${cost / forms:.4f} a form",
    ]
    if checked:
        slipped = [r for r in results if r.wrong and r.outcome != Outcome.HOLD_FOR_REVIEW]
        lines += [
            f"- Outcome as expected: {sum(r.as_expected for r in results)}/{forms}",
            f"- Wrong values on forms not held for a person: {sum(len(r.wrong) for r in slipped)} "
            f"(on {len(slipped)} forms)",
        ]
    else:
        lines.append("- Outcomes: not scored, because check_form is not written yet")
    lines += [
        "",
        "| Form | Wanted | Got | Values right | Reads | Cost |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in results:
        lines.append(
            f"| {r.name} | {r.wanted} | {r.outcome or '-'} | {r.values - len(r.wrong)}/{r.values} "
            f"| {len(r.reads)} | ${r.cost:.4f} |"
        )
    problems = [r for r in results if r.wrong or (r.outcome and not r.as_expected)]
    if problems:
        lines += ["", "## What went wrong", ""]
    for r in problems:
        lines.append(f"**{r.name}**")
        if r.outcome and r.outcome != r.wanted:
            lines.append(f"- outcome {r.outcome}, wanted {r.wanted}")
        lines += [f"- missing flag {code}" for code in r.missing_flags]
        lines += [f"- {text}" for text in r.wrong]
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
