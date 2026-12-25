"""Plain-code checks on a reading. No AI here: the same reading always gives the same result."""

from collections.abc import Sequence

from .models import CheckResult, Extraction, Flag, Outcome, Register, Severity


def check_form(
    extraction: Extraction, register: Register, disagreements: Sequence[str] = ()
) -> CheckResult:
    """Flag anything doubtful, blank the values that can't be trusted, and decide the outcome.

    Work on a deep copy (extraction.model_copy(deep=True)) and return it as `cleaned`.

    TODO, one rule at a time. tests/test_checks.py covers each of them.

    Flags that HOLD the form:
      ID_NOT_FOUND        no pupil or tutor ID, or one that is not in the register
      ID_MISMATCH_PUPIL   different pupil IDs on different pages
      ID_MISMATCH_TUTOR   different tutor IDs on different pages
      TUTOR_NOT_ASSIGNED  the tutor is real but does not teach this pupil
      SUBJECT_MISSING     blank, or two subjects on one form
      MONTH_MISSING       blank, or not a month (accept "November", "Nov" and "11")

    Flags that WARN:
      SCORE_INVALID       above the maximum or below zero. Blank it.
      ROW_MULTIPLE_MARKS  more than one mark in a row. Blank it.
      ROW_AMBIGUOUS_MARK  a mark between two boxes, or a value that is not a printed choice.
                          Blank it.
      ROW_BLANK           an empty rating or number. Don't raise it for a week with a
                          "Week N - No lesson" item.
      TEST_INCOMPLETE     a named or dated test with no score or no maximum
      DATE_OUT_OF_MONTH   a test date outside the form's month
      NAME_IN_COMMENT     names_removed is not empty
      PROMPT_INJECTION    text_contains_instructions is true
      READ_DISAGREEMENT   one for each entry in `disagreements` (see gate.py)

    Outcome: any HOLD flag gives HOLD_FOR_REVIEW, any WARN flag gives ACCEPT_WITH_FLAGS,
    otherwise ACCEPT.
    """
    cleaned = extraction.model_copy(deep=True)
    flags = []

    # SCORE_INVALID
    for item in cleaned.items:
        if item.value_number is not None:
            too_high = item.scale_max is not None and item.value_number > item.scale_max
            too_low = item.value_number < 0

            if too_high or too_low:
                flags.append(Flag(code="SCORE_INVALID", severity=Severity.WARN, detail=item.label))
                item.value_number = None

    # NAME_IN_COMMENT
    if cleaned.names_removed:
        flags.append(
            Flag(code="NAME_IN_COMMENT", severity=Severity.WARN, detail="A name was removed")
        )

    # PROMPT_INJECTION
    if cleaned.text_contains_instructions:
        flags.append(
            Flag(
                code="PROMPT_INJECTION",
                severity=Severity.WARN,
                detail="Some writing on the form tries to give the AI instructions",
            )
        )

    # SUBJECT_MISSING
    if not cleaned.subject:
        flags.append(
            Flag(code="SUBJECT_MISSING", severity=Severity.HOLD, detail="Subject not written")
        )

    # MONTH_MISSING
    if not cleaned.month:
        flags.append(Flag(code="MONTH_MISSING", severity=Severity.HOLD, detail="Month not written"))

    # Pick the outcome
    severities = [flag.severity for flag in flags]
    if Severity.HOLD in severities:
        outcome = Outcome.HOLD_FOR_REVIEW
    elif Severity.WARN in severities:
        outcome = Outcome.ACCEPT_WITH_FLAGS
    else:
        outcome = Outcome.ACCEPT

    return CheckResult(outcome=outcome, flags=flags, cleaned=cleaned)
