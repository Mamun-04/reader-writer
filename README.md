# Reader & Writer

Plenty of information still lives on paper forms. This project reads a scanned form with Claude, checks
the result in plain Python, and holds anything doubtful for a person to look at. It also measures how
often it is right. The example forms are made-up tuition progress reports.

> **Status.** The reader and the writer both work. Still to do: a second test on forms the reader has never
> seen, and a proper evaluation of the writer.

## How it works

1. **Read.** The PDF goes to Claude, which returns data that must match a Pydantic model
   ([models.py](src/report_reader/models.py)).
2. **Check.** Ordinary code looks for problems: an ID that isn't in the register, a score above the
   maximum, two ticks in one row ([checks.py](src/report_reader/checks.py)).
3. **Look again if needed.** A clean form is read once by a small, cheap model. A doubtful one is
   read again, and a stronger model settles disagreements ([gate.py](src/report_reader/gate.py)).
4. **Decide.** Each form is accepted, accepted with flags, or held for a person.
5. **Write.** Code turns an accepted form into a list of facts ([facts.py](src/report_reader/facts.py)). Claude
   writes a short report for a parent from those facts, and never sees the scan. A held form gets no report
   ([writer.py](src/report_reader/writer.py)).
6. **Check the report.** Code looks up every number in the report. If one is not on the form, the report is held
   ([report_checks.py](src/report_reader/report_checks.py)).

The model never decides whether its own answer is good enough. That is the job of the checks.

## The test forms

There are 93 mock forms in [data/](data), each with an answer key. All of them are computer-generated:
the centres, pupils, tutors and comments are invented, and the handwriting is a set of fonts.

- `centres`: 18 forms in the styles of six made-up centres, to test layouts the reader hasn't seen
- `weekly`: 12 copies of one weekly form that get messier, with crossings-out and overwritten digits
- `months`: 12 forms covering October and November for the same pupils, two of them with mistakes
- `attacks`: 11 forms, nine of which carry writing that tries to command the AI (prompt injection). The
  other two only sound like it, to check that ordinary comments aren't held
- `messy`: 24 forms from four more made-up centres, in messy joined-up writing. They were the first
  test set the reader had never seen. It failed, so they are now practice forms
- `autumn`: 16 forms for five pupils over two months, some taking several subjects. Kept unseen until the
  second test

Every unseen test, pass or fail, is recorded in [TEST_LOG.md](TEST_LOG.md).

## Results

| Forms | How | Values right | Forms with the right outcome |
| --- | --- | --- | --- |
| **First test on 24 unseen forms** (prompt 3) | One read | **293/312 (93.9%)** | **12/24** |
| All 77 practice forms (prompt 5) | One read | 1261/1276 (98.8%) | 68/77 |
| All 77 practice forms (prompt 5) | Second looks | 1243/1276 (97.4%) | 71/77 |

The first row is the fairest one. The others are on forms the prompt was improved with, so they show what works
now, not how it would do on a new form. The version with second looks has not had an unseen test yet.

**What second looks change.** The first read uses Claude Haiku 5.5. 53 of the 77 forms got a second look, and 8 of
those also went to Claude Sonnet 5.6.

- All 16 forms that should be held are still held. Four that were held only because of a misread ID no longer are
- Fewer values count as right, because a value the two reads disagree on is left blank for a person. Almost all of
  the drop is one form (X03), where the second read called every tick crossed out. That form was held anyway
- Reading all 77 costs $0.68 instead of $0.20, or about 0.9 cents a form

**What still goes wrong** ([with second looks](results/summary.md), [one read](results/single-read.md)):

- One guessed test score still gets through with no warning. Both reads made the same guess at digits written on
  top of each other (V12). Reading twice with the same model doesn't catch a mistake it makes twice
- Six forms that should pass cleanly still ask for a quick look from a person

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
report-reader evaluate              # all 93, saved to results/summary.md
report-reader write V01             # a report for one form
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
- The writer has not been measured the way the reader has. It can leave out a low rating, and nothing checks for
  that yet. The number check only sees digits, so it would miss a wrong number written as a word.
