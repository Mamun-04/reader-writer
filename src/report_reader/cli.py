"""Command line: `report-reader read form.pdf`, `write V01` and `evaluate`."""

import argparse
import sys
from pathlib import Path

import anthropic

from .config import FAST_MODEL, cost_usd
from .evaluate import checked_form, evaluate, summary
from .facts import collect_facts
from .models import Outcome, Severity
from .reader import ReadError, read_form
from .report_checks import unknown_numbers
from .writer import WriteError, report_text, write_report


def write(root: Path, name: str) -> int:
    """Print a report for one mock form. A held form gets no report."""
    form, result = checked_form(root, name)
    print(f"{form}: {result.outcome}\n")
    if result.outcome == Outcome.HOLD_FOR_REVIEW:
        print("Held for a person, so no report was written:")
        for flag in result.flags:
            if flag.severity == Severity.HOLD:
                print(f"- {flag.detail}")
        return 0
    facts = collect_facts(result)
    draft = write_report(facts)
    text = report_text(draft.report)
    print(text)
    unknown = unknown_numbers(text, facts)
    if unknown:
        print(f"\nHELD: not on the form: {', '.join(unknown)}. A person must check this report.")
    else:
        print("\nChecked: every number in the report is on the form.")
    cost = cost_usd(draft.model, draft.input_tokens, draft.output_tokens)
    print(f"\n{draft.model}, ${cost:.4f}", file=sys.stderr)
    return 0


def report_name(single: bool, first: str, second: str) -> str:
    """The usual models write the main reports. Any others go in results/compare/."""
    if first == second == FAST_MODEL:
        return "single-read.md" if single else "summary.md"
    return f"compare/{first}-alone.md" if single else f"compare/{first}-then-{second}.md"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="report-reader")
    commands = parser.add_subparsers(dest="command", required=True)

    read = commands.add_parser("read", help="read one PDF and print the result")
    read.add_argument("pdf", type=Path)
    read.add_argument("--model", default=FAST_MODEL)

    report = commands.add_parser("write", help="write a report for one mock form")
    report.add_argument("form", help="a form name or the start of one, such as V01")
    report.add_argument("--root", type=Path, default=Path.cwd(), help="folder holding data/")

    score = commands.add_parser("evaluate", help="score the reader on the mock forms")
    score.add_argument("only", nargs="*", help="form names or prefixes, such as A01 or V")
    score.add_argument("--root", type=Path, default=Path.cwd(), help="folder holding data/")
    score.add_argument("--offline", action="store_true", help="saved readings only, no API calls")
    score.add_argument("--fresh", action="store_true", help="ignore saved readings and pay again")
    score.add_argument("--single", action="store_true", help="one read per form, no second looks")
    score.add_argument("--first", default=FAST_MODEL, help="model for the first read")
    score.add_argument("--second", default=FAST_MODEL, help="model for the second read")

    args = parser.parse_args(argv)
    try:
        if args.command == "read":
            reading = read_form(args.pdf, model=args.model)
            print(reading.extraction.model_dump_json(indent=2))
            cost = cost_usd(reading.model, reading.input_tokens, reading.output_tokens)
            print(f"{reading.model}, ${cost:.4f}", file=sys.stderr)
            return 0
        if args.command == "write":
            return write(args.root, args.form)
        if args.offline and args.fresh:
            parser.error("--offline and --fresh can't be used together")
        results, skipped = evaluate(
            args.root,
            args.only,
            args.offline,
            args.fresh,
            args.single,
            args.first,
            args.second,
        )
    except (ReadError, anthropic.AnthropicError) as error:
        print(f"Could not read the form: {error}", file=sys.stderr)
        return 1
    except (WriteError, FileNotFoundError) as error:
        print(f"Could not write the report: {error}", file=sys.stderr)
        return 1
    except NotImplementedError as error:
        print(f"{error} is not written yet.", file=sys.stderr)
        return 1

    if skipped:
        print(f"Skipped {len(skipped)} forms with no saved reading.")
    if not results:
        print("Nothing to score.")
        return 0
    report = summary(results)
    print(report)
    if not args.only and not skipped:
        path = args.root / "results" / report_name(args.single, args.first, args.second)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(report, encoding="utf-8")
        print(f"Saved to {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
