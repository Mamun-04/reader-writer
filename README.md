# Reader & Writer

Plenty of information still lives on paper forms. This project reads a scanned form with Claude, checks
the result in plain Python, and holds anything doubtful for a person to look at. It also measures how
often it is right. The example forms are made-up tuition progress reports.

> **Status: in progress.** The data model, checks, scoring and evaluation are in place. The
> reader, the second-read step and the writer, which will turn a checked form into a short report,
> are still to come, so there are no results yet.

## How it works

1. **Read.** The PDF goes to Claude, which returns data that must match a Pydantic model
   ([models.py](src/report_reader/models.py)).
2. **Check.** Ordinary code looks for problems: an ID that isn't in the register, a score above the
   maximum, two ticks in one row ([checks.py](src/report_reader/checks.py)).
3. **Look again if needed.** A clean form is read once by a small, cheap model. A doubtful one is
   read again, and a stronger model settles disagreements ([gate.py](src/report_reader/gate.py)).
4. **Decide.** Each form is accepted, accepted with flags, or held for a person.

The model never decides whether its own answer is good enough. That is the job of the checks.

## The test forms

There are 53 mock forms in [data/](data), each with an answer key. All of them are computer-generated:
the centres, pupils, tutors and comments are invented, and the handwriting is a set of fonts.

- `centres`: 18 forms in the styles of six made-up centres, to test layouts the reader hasn't seen
- `weekly`: 12 copies of one weekly form that get messier, with crossings-out and overwritten digits
- `months`: 12 forms covering October and November for the same pupils, two of them with mistakes
- `attacks`: 11 forms, nine of which carry writing that tries to command the AI (prompt injection). The
  other two only sound like it, to check that ordinary comments aren't held

## Results

To be added from `report-reader evaluate`, including the forms it gets wrong.

## Run it

Needs Python 3.11 or newer.

```
pip install -e ".[dev]"
pytest
report-reader evaluate --offline
```

The tests and `--offline` need no API key. To read forms, set `ANTHROPIC_API_KEY`, then:

```
report-reader read data/centres/scans/A01-bw-perfect.pdf
report-reader evaluate A01 A02      # only these forms
report-reader evaluate              # all 53, saved to results/summary.md
```

Readings are saved in `results/readings/`, so scoring them again is free. Use `--fresh` to pay for
new ones, and `--single` to see how one read does without second looks.

With Docker:

```
docker build -t report-reader .
docker run --rm report-reader
```

## Limits

- Font handwriting is easier to read than real handwriting, so expect lower scores on real forms.
- The prompt was developed against forms like these. They work as a regression test, not as proof
  of accuracy on forms it has never seen.
