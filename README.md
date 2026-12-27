# Reader & Writer

Plenty of information still lives on paper forms. This project reads a scanned form with AI, checks
the result in plain Python, and holds anything doubtful for a person to look at. It also measures how
often it is right. The example forms are made-up tuition progress reports.

> **Status.** The reader and the writer both work. Still to do: a test on new layouts, and a proper evaluation of
> the writer.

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
- `autumn`: 16 forms for five pupils over two months, some taking several subjects. Used once, as the
  second unseen test

Every unseen test, pass or fail, is recorded in [TEST_LOG.md](TEST_LOG.md).

## Results

**Tests on forms the reader had never seen.** Each was run once ([TEST_LOG.md](TEST_LOG.md)).

| Test | Forms | Values right | Forms with the right outcome | |
| --- | --- | --- | --- | --- |
| 1 | 24 messy forms, four new layouts | 293/312 (93.9%) | 12/24 | Failed |
| 2 | 16 everyday forms, a familiar layout | 380/380 (100%) | 16/16 | Passed |

Test 1 is the harder one. Its main cause of failure has been fixed, but only a new set with new layouts can prove that.

**Practice forms.** The prompt was improved with these 77, so read the scores as a comparison between setups, not as
accuracy on new forms.

| First read, second read | Values right | Right outcome | Wrong with no warning | Cost for 77 |
| --- | --- | --- | --- | --- |
| Haiku 5.5 only | 1261/1276 | 68/77 | 2 | $0.20 |
| GPT-6 Luna only | 1245/1276 | 69/77 | 6 | $0.16 |
| Haiku, then Haiku | 1243/1276 | 71/77 | 1 | $0.68 |
| **Haiku, then Luna** | **1268/1276** | **74/77** | 2 | $1.04 |

In the last two, Claude Sonnet 5.6 settles what the first two reads can't. "Wrong with no warning" counts wrong values
on forms that were not held.

## Why these models

- **Haiku reads first because it leaves a blank when it isn't sure.** Luna guessed. Where digits were written on top of
  each other (V11), Haiku left both scores blank and Luna gave two confident answers. A blank gets checked by a
  person. A confident guess doesn't.
- **Luna reads second because it makes different mistakes.** Reading twice with Haiku often repeated the same one. Of
  the marks each model misread, only one was the same (V12).
- **Sonnet costs 20 times as much per token**, so it only sees the forms the first two can't agree on: 16 of 77.

**On unseen forms it was a draw.** Each model also read the 16 forms of test 2 alone, and both got 380/380. Luna cost
18% less ($0.046 against $0.056). So on everyday forms either would do, and the choice above rests on the messier
practice forms, where a guess and a blank are not the same thing.

Three limits on this comparison: the prompt was developed with Haiku, which gives it a head start. Each setup was run
once. And 24 of Luna's 31 misses were read correctly but returned as the wrong kind of field.

Using two companies also means the forms go to both. With real pupils' forms, that would need a decision about
privacy, and Haiku twice is the simpler choice.

**What still goes wrong**

- V12: Haiku and Luna both read overlapping digits as 28. Sonnet left it blank, which was right, but was outvoted
- V09: Luna and Sonnet both read 17/20 as 1/20, with digits written outside the boxes
- Full lists: [Haiku only](results/single-read.md), [Luna only](results/compare/gpt-6-luna-alone.md),
  [Haiku then Haiku](results/summary.md), [Haiku then Luna](results/compare/claude-haiku-5-5-then-gpt-6-luna.md)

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
report-reader evaluate --second gpt-6-luna   # compare models, needs OPENAI_API_KEY too
```

Readings are saved in `results/readings/`, so scoring them again is free. Use `--fresh` to pay for
new ones, and `--single` to see how one read does without second looks.

With Docker:

```
docker build -t report-reader .
docker run --rm report-reader
```

## Limits

- Computer-generated handwriting, even when messy, is easier to read than real handwriting, so expect lower
  scores on real forms.
- The prompt was developed against forms like these. They work as a regression test, not as proof
  of accuracy on forms it has never seen.
- The writer has not been measured the way the reader has. It can leave out a low rating, and nothing checks for
  that yet. The number check only sees digits, so it would miss a wrong number written as a word.
