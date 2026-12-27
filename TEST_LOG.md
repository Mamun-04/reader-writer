# Test log

A record of every time the reader met forms it had never seen, including the times it failed.

**The rules**

1. A new test set is used once. The first score is the one that counts, and it is never replaced.
2. If it fails, the failure is written here before anything is changed.
3. After that, the forms become practice forms. A better score on them later is not proof of anything.
4. The fix is only proven by a new test set, with a pass mark chosen before it is run.

| Set | Date | Forms | Prompt | Values right | Forms with the right outcome | Result |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 26 Dec 2026 | U01 to U24 | 3 | 293/312 (93.9%) | 12/24 | **Failed** |
| 2 | 27 Dec 2026 | N01 to N16 | 5 | 380/380 (100%) | 16/16 | **Passed** |

## Set 2: passed

Every value was right and nothing was held by mistake. Full results: [set-2-prompt-5.md](results/history/set-2-prompt-5.md).

**What it shows.** The reader handles everyday forms in a layout it knows, including real-looking crossings-out.

**What it does not show.** It says nothing about new layouts, and none of these forms had a mistake that should be
held. Haiku's first read alone also got 380/380, so this set was too easy to tell whether the second read helps. Only
4 of the 16 forms needed one, all because an ID was marked unclear.

**Afterwards.** GPT-6 Luna read the same 16 forms alone, to compare the two models on forms neither had seen. It also
got 380/380, for 18% less. This does not change the result above.

**The plan, written and committed before it was run:**

- **Forms:** 16 forms with 380 values, from a mock autumn term. The layout is one the reader has practised on, but
  the forms are new. So this tests everyday forms, not new layouts. All 16 should be accepted.
- **Reader:** prompt 5. Claude Haiku 5.5 reads first, GPT-6 Luna gives the second read, and Claude Sonnet 5.6 settles
  what is left. This was chosen on the practice forms.
- **Pass mark:** at least 97% of values right (369 of 380), and no more than 2 wrong values without a warning.
- **Changed before running:** a pupil can now take several subjects with different tutors. The register for these
  forms needed it.

A set with new layouts is still to come, and will be set 3.

## Set 1: failed

Model: Claude Haiku 5.5, one read per form. Full results: [set-1-prompt-3.md](results/history/set-1-prompt-3.md).

**What went wrong.** 17 of the 19 mistakes had the same cause. When a tutor crossed out an answer by
circling over it until it was a solid blob, the reader took the blob for an answer.

| How the old mark was crossed out | Read correctly |
| --- | --- |
| Scribbled zigzag | 20/20 |
| Lines through it | 21/21 |
| Diagonal lines | 19/19 |
| Blob | 4/21 |

These are ticks, crosses and circled letters. The other two mistakes were corrected test scores that
came back blank.

**How serious it was.** 13 of the 19 were left blank with a warning, so a person would have looked. The
other 6 were wrong with no warning on that row, and 5 of those were on forms that weren't held.

**A weakness in the test.** On 5 forms the blob was the only mark in the row. The answer key says
"crossed out, so blank", but a person could fairly read it as a firm answer. The key was left as it was,
because changing answers after seeing the score would make the score meaningless.

**What changed.** Prompt 4 says that a blob is a crossing-out, unless filling in is how that form is
answered. The 24 forms moved to the practice set `messy`.

**Practice after the fix.** These scores are on forms the prompt was adjusted for, so they are not a new
test result.

| Prompt | The 24 `messy` forms | The other 53 forms |
| --- | --- | --- |
| 1 | not run | 948/964 |
| 3 | 293/312 | not run in full |
| 4 | 307/312, all 21 blobs right | 952/964 |
| 5 | 311/312 | 950/964 |

Prompt 4 had a side effect. It was too quick to call something crossed out: it missed corrected numbers on
U03 (17/17 before, then 14 and 15) and rejected a grade chosen with a large X on A08. Prompt 5 tells it to
look again for the new answer, and that an X over a printed letter is a choice.

Prompt 5 fixed U03 (17/17 in four runs out of four). It did not fix A08, which came back blank with a
warning every time. A large X over a letter could also mean "not this one", so sending it to a person is
reasonable, and the prompt was left alone. The small drop on the other 53 forms is within the usual change
from one run to the next.

**A lesson about the test itself.** A quarter of the crossings-out in set 1 were blobs, which is probably far
more than real tutors would draw. Set 2 should use a more realistic mix.

**Still to do.** Draw a set with new layouts and new kinds of crossing-out. No pass mark was written down
for set 1. From set 2 on it is at least 97% of values right, and no more than 2 wrong values without a warning.
