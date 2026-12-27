"""Turn the facts from one checked form into a short report for a parent."""

import anthropic
from pydantic import ValidationError

from .config import FAST_MODEL, MAX_TOKENS
from .models import Draft, Report
from .prompts import REPORT_PROMPT


class WriteError(Exception):
    """Claude did not return a usable report."""


def write_report(
    facts: list[str], model: str = FAST_MODEL, client: anthropic.Anthropic | None = None
) -> Draft:
    """Ask Claude for a report. It only ever sees the facts, never the scan."""
    if client is None:
        client = anthropic.Anthropic()

    message = "Facts:\n" + "\n".join(facts)

    try:
        response = client.messages.parse(
            model=model,
            max_tokens=MAX_TOKENS,
            system=REPORT_PROMPT,
            messages=[{"role": "user", "content": message}],
            output_format=Report,
        )
    except ValidationError as error:
        raise WriteError(f"The answer did not match the model: {error}") from error

    if response.stop_reason != "end_turn" or response.parsed_output is None:
        raise WriteError(f"No usable answer (stop reason: {response.stop_reason})")

    return Draft(
        report=response.parsed_output,
        model=model,
        input_tokens=response.usage.input_tokens,
        output_tokens=response.usage.output_tokens,
    )


def report_text(report: Report) -> str:
    """Lay the report out as plain text."""
    lines = [report.headline, "", report.summary]
    if report.strengths:
        lines += ["", "What went well"] + [f"- {strength}" for strength in report.strengths]
    if report.next_steps:
        lines += ["", "Next steps"] + [f"- {step}" for step in report.next_steps]
    return "\n".join(lines)
