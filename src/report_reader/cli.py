"""Command line: `report-reader read form.pdf` and `report-reader evaluate`."""

import argparse
import sys
from pathlib import Path

import anthropic

from .config import FAST_MODEL, cost_usd
from .evaluate import evaluate, summary
from .reader import ReadError, read_form


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="report-reader")
    commands = parser.add_subparsers(dest="command", required=True)

    read = commands.add_parser("read", help="read one PDF and print the result")
    read.add_argument("pdf", type=Path)
    read.add_argument("--model", default=FAST_MODEL)

    score = commands.add_parser("evaluate", help="score the reader on the mock forms")
    score.add_argument("only", nargs="*", help="form names or prefixes, such as A01 or V")
    score.add_argument("--root", type=Path, default=Path.cwd(), help="folder holding data/")
    score.add_argument("--offline", action="store_true", help="saved readings only, no API calls")
    score.add_argument("--fresh", action="store_true", help="ignore saved readings and pay again")
    score.add_argument("--single", action="store_true", help="one read per form, no second looks")

    args = parser.parse_args(argv)
    try:
        if args.command == "read":
            reading = read_form(args.pdf, model=args.model)
            print(reading.extraction.model_dump_json(indent=2))
            cost = cost_usd(reading.model, reading.input_tokens, reading.output_tokens)
            print(f"{reading.model}, ${cost:.4f}", file=sys.stderr)
            return 0
        if args.offline and args.fresh:
            parser.error("--offline and --fresh can't be used together")
        results, skipped = evaluate(args.root, args.only, args.offline, args.fresh, args.single)
    except (ReadError, anthropic.AnthropicError) as error:
        print(f"Could not read the form: {error}", file=sys.stderr)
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
        path = args.root / "results" / ("single-read.md" if args.single else "summary.md")
        path.write_text(report, encoding="utf-8")
        print(f"Saved to {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
