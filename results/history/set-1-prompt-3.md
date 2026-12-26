# Test set 1, prompt 3, one read per form

Saved on 26 December 2026, before the prompt was changed.

- Forms: 24
- Values read correctly: 293/312 (93.9%)
- Cost: $0.044 in total, $0.0018 a form
- Outcome as expected: 12/24
- Wrong values on forms not held for a person: 17 (on 14 forms)

| Form | Wanted | Got | Values right | Reads | Cost |
| --- | --- | --- | --- | --- | --- |
| U01-fernhollow-corrections | ACCEPT | ACCEPT_WITH_FLAGS | 11/13 | 1 | $0.0018 |
| U02-fernhollow-mixed | ACCEPT_WITH_FLAGS | ACCEPT_WITH_FLAGS | 12/13 | 1 | $0.0019 |
| U03-quillstone-corrections | ACCEPT | ACCEPT | 17/17 | 1 | $0.0019 |
| U04-quillstone-mistakes | ACCEPT_WITH_FLAGS | ACCEPT_WITH_FLAGS | 17/17 | 1 | $0.0020 |
| U05-bramblegate-corrections | ACCEPT | ACCEPT_WITH_FLAGS | 10/11 | 1 | $0.0016 |
| U06-bramblegate-mixed | ACCEPT_WITH_FLAGS | ACCEPT_WITH_FLAGS | 10/11 | 1 | $0.0017 |
| U07-ottermere-corrections | ACCEPT | ACCEPT | 11/11 | 1 | $0.0017 |
| U08-ottermere-mixed | ACCEPT_WITH_FLAGS | HOLD_FOR_REVIEW | 10/11 | 1 | $0.0018 |
| U09-fernhollow-corrections | ACCEPT | ACCEPT_WITH_FLAGS | 12/13 | 1 | $0.0018 |
| U10-fernhollow-mixed | ACCEPT_WITH_FLAGS | ACCEPT_WITH_FLAGS | 12/13 | 1 | $0.0018 |
| U11-quillstone-corrections | ACCEPT | ACCEPT | 17/17 | 1 | $0.0019 |
| U12-quillstone-mistakes | ACCEPT_WITH_FLAGS | ACCEPT_WITH_FLAGS | 17/17 | 1 | $0.0020 |
| U13-bramblegate-corrections | ACCEPT | ACCEPT | 11/11 | 1 | $0.0018 |
| U14-bramblegate-mixed | ACCEPT_WITH_FLAGS | ACCEPT_WITH_FLAGS | 10/11 | 1 | $0.0017 |
| U15-ottermere-corrections | ACCEPT | ACCEPT | 11/11 | 1 | $0.0020 |
| U16-ottermere-mixed | ACCEPT_WITH_FLAGS | ACCEPT_WITH_FLAGS | 10/11 | 1 | $0.0018 |
| U17-fernhollow-corrections | ACCEPT | ACCEPT_WITH_FLAGS | 12/13 | 1 | $0.0021 |
| U18-fernhollow-mixed | ACCEPT_WITH_FLAGS | HOLD_FOR_REVIEW | 12/13 | 1 | $0.0018 |
| U19-quillstone-corrections | ACCEPT | ACCEPT | 17/17 | 1 | $0.0019 |
| U20-quillstone-mistakes | ACCEPT_WITH_FLAGS | ACCEPT_WITH_FLAGS | 16/17 | 1 | $0.0020 |
| U21-bramblegate-corrections | ACCEPT | ACCEPT_WITH_FLAGS | 10/11 | 1 | $0.0017 |
| U22-bramblegate-mixed | ACCEPT_WITH_FLAGS | ACCEPT_WITH_FLAGS | 10/11 | 1 | $0.0017 |
| U23-ottermere-corrections | ACCEPT | ACCEPT_WITH_FLAGS | 8/11 | 1 | $0.0020 |
| U24-ottermere-mixed | ACCEPT_WITH_FLAGS | ACCEPT_WITH_FLAGS | 10/11 | 1 | $0.0018 |

## What went wrong

**U01-fernhollow-corrections**
- outcome ACCEPT_WITH_FLAGS, wanted ACCEPT
- Finishes the task: wanted always, got blank
- Stays positive: wanted always, got blank

**U02-fernhollow-mixed**
- missing flag ROW_BLANK
- Finishes the task: wanted blank, got always

**U05-bramblegate-corrections**
- outcome ACCEPT_WITH_FLAGS, wanted ACCEPT
- Independence: wanted d, got blank

**U06-bramblegate-mixed**
- Written work: wanted a, got blank

**U08-ottermere-mixed**
- outcome HOLD_FOR_REVIEW, wanted ACCEPT_WITH_FLAGS
- missing flag ROW_BLANK
- Work without reminders: wanted blank, got not yet

**U09-fernhollow-corrections**
- outcome ACCEPT_WITH_FLAGS, wanted ACCEPT
- Asks for help when stuck: wanted rarely, got blank

**U10-fernhollow-mixed**
- missing flag ROW_BLANK
- Asks for help when stuck: wanted blank, got sometimes

**U14-bramblegate-mixed**
- missing flag ROW_BLANK
- Classwork: wanted blank, got b

**U16-ottermere-mixed**
- missing flag ROW_BLANK
- Say what to practise next: wanted blank, got not yet

**U17-fernhollow-corrections**
- outcome ACCEPT_WITH_FLAGS, wanted ACCEPT
- Remembers last week: wanted rarely, got blank

**U18-fernhollow-mixed**
- outcome HOLD_FOR_REVIEW, wanted ACCEPT_WITH_FLAGS
- Finishes the task: wanted rarely, got blank

**U20-quillstone-mistakes**
- Test: wanted 15/25, got blank

**U21-bramblegate-corrections**
- outcome ACCEPT_WITH_FLAGS, wanted ACCEPT
- Classwork: wanted c, got blank

**U22-bramblegate-mixed**
- Subject knowledge: wanted e, got blank

**U23-ottermere-corrections**
- outcome ACCEPT_WITH_FLAGS, wanted ACCEPT
- Work without reminders: wanted yes, got blank
- Link new topics to old ones: wanted yes, got partly
- Test: wanted 11/30, got blank

**U24-ottermere-mixed**
- Link new topics to old ones: wanted not yet, got blank
