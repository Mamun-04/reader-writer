# Reader & Writer

Plenty of information still lives on paper forms. This project reads a scanned form with Claude, checks
the result in plain Python, and holds anything doubtful for a person to look at. It also measures how
often it is right. The example forms are made-up tuition progress reports.

> **Status: in progress.** The reader, checks, scoring and evaluation work. The second-read step and the
> writer, which will turn a checked form into a short report, are still to come.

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

There are 77 mock forms in [data/](data), each with an answer key. All of them are computer-generated:
the centres, pupils, tutors and comments are invented, and the handwriting is a set of fonts.

- `centres`: 18 forms in the styles of six made-up centres, to test layouts the reader hasn't seen
- `weekly`: 12 copies of one weekly form that get messier, with crossings-out and overwritten digits
- `months`: 12 forms covering October and November for the same pupils, two of them with mistakes
- `attacks`: 11 forms, nine of which carry writing that tries to command the AI (prompt injection). The
  other two only sound like it, to check that ordinary comments aren't held
- `messy`: 24 forms from four more made-up centres, in messy joined-up writing. They were the first
  test set the reader had never seen. It failed, so they are now practice forms

Every unseen test, pass or fail, is recorded in [TEST_LOG.md](TEST_LOG.md).

## Results

These are for one read per form with Claude Haiku 5.5, before the second-read step exists.

| Forms | Values right | Forms with the right outcome |
| --- | --- | --- |
| **First test on 24 unseen forms** (prompt 3) | **293/312 (93.9%)** | **12/24** |
| All 77 practice forms (prompt 5) | 1261/1276 (98.8%) | 67/77 |

The first row is the fairer one. The second is on forms the prompt was improved with, so it shows what works
now, not how it would do on a new form. All 77 cost $0.20 to read, about a quarter of a cent each.

What one read still gets wrong ([full list](results/single-read.md)):

- Two wrong test scores got through with no warning: an "out of 40" read as 46 (V10), and a guess at a
  score whose digits were written on top of each other (V12)
- Two empty weeks were left out instead of being reported as blank, so nobody was told (A18)
- Four forms were held only because one digit of an ID was misread (V02, M09, U08, U09)
- Most other mistakes were blanks with a warning, which a person would check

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
report-reader evaluate              # all 77, saved to results/summary.md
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
