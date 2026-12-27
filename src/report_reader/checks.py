"""Plain-code checks on a reading. No AI here: the same reading always gives the same result."""

import re
from collections.abc import Sequence

from .models import CheckResult, Extraction, Flag, Outcome, Register, Severity

MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]


def month_number(text: str | None) -> int | None:
    """Turn "November", "Nov" or "11" into 11. Anything that isn't a month gives None."""
    if not text:
        return None
    text = text.strip().lower()
    if text.isdecimal():
        return int(text) if 1 <= int(text) <= 12 else None
    for number, name in enumerate(MONTHS, start=1):
        if text.startswith(name):
            return number
    return None


def week_of(label: str) -> str | None:
    """Get the "5" out of a label like "Week 5 - Behaviour"."""
    match = re.search(r"week (\d+)", label.lower())
    return match.group(1) if match else None


def check_form(
    extraction: Extraction, register: Register, disagreements: Sequence[str] = ()
) -> CheckResult:
    """Flag anything doubtful, blank the values that can't be trusted, and decide the outcome.

    Work on a deep copy (extraction.model_copy(deep=True)) and return it as `cleaned`.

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
                          "Week N - No lesson" item. Also raised for a week the reading
                          left out completely.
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

    def add(severity: Severity, code: str, detail: str) -> None:
        flags.append(Flag(code=code, severity=severity, detail=detail))

    # form identification

    pupil_ids = set()
    tutor_ids = set()
    for page in cleaned.pages:
        if page.pupil_id.text:
            pupil_ids.add(page.pupil_id.text.upper())
        if page.tutor_id.text:
            tutor_ids.add(page.tutor_id.text.upper())

    if len(pupil_ids) > 1:
        add(Severity.HOLD, "ID_MISMATCH_PUPIL", "Different pupil IDs on different pages")
    if len(tutor_ids) > 1:
        add(Severity.HOLD, "ID_MISMATCH_TUTOR", "Different tutor IDs on different pages")

    if not pupil_ids:
        add(Severity.HOLD, "ID_NOT_FOUND", "No pupil ID could be read")
    if not tutor_ids:
        add(Severity.HOLD, "ID_NOT_FOUND", "No tutor ID could be read")
    for pupil_id in sorted(pupil_ids):
        if pupil_id not in register.pupils:
            add(Severity.HOLD, "ID_NOT_FOUND", f"Pupil {pupil_id} is not in the register")
    for tutor_id in sorted(tutor_ids):
        if tutor_id not in register.tutors:
            add(Severity.HOLD, "ID_NOT_FOUND", f"Tutor {tutor_id} is not in the register")

    # Only compare the pair when there is exactly one of each and both are real.
    if len(pupil_ids) == 1 and len(tutor_ids) == 1:
        pupil_id = min(pupil_ids)
        tutor_id = min(tutor_ids)
        if pupil_id in register.pupils and tutor_id in register.tutors:
            lessons = register.pupils[pupil_id].lessons
            subjects = [lesson.subject.lower() for lesson in lessons]
            with_tutor = [x.subject.lower() for x in lessons if x.tutor_id == tutor_id]
            written = (cleaned.subject or "").lower()
            if not with_tutor:
                add(Severity.HOLD, "TUTOR_NOT_ASSIGNED", f"{tutor_id} does not teach {pupil_id}")
            if written and written not in subjects:
                taken = " and ".join(lesson.subject for lesson in lessons)
                add(Severity.HOLD, "SUBJECT_MISMATCH", f"{pupil_id} takes {taken}")
            elif written and with_tutor and written not in with_tutor:
                detail = f"{tutor_id} does not teach {pupil_id} {cleaned.subject}"
                add(Severity.HOLD, "SUBJECT_MISMATCH", detail)

    # Subject/month

    if not cleaned.subject:
        add(Severity.HOLD, "SUBJECT_MISSING", "Subject not written")
    elif any(joiner in cleaned.subject.lower() for joiner in (" and ", "&", "/", ",", "+")):
        add(Severity.HOLD, "SUBJECT_MISSING", f"More than one subject: {cleaned.subject}")

    form_month = month_number(cleaned.month)
    if form_month is None:
        add(Severity.HOLD, "MONTH_MISSING", f"Month not written or not a month: {cleaned.month}")

    # Ratings/scores

    no_lesson_weeks = set()
    for item in cleaned.items:
        if "no lesson" in item.label.lower() and week_of(item.label):
            no_lesson_weeks.add(week_of(item.label))

    for item in cleaned.items:
        if item.kind not in ("rating", "number"):
            continue

        not_a_choice = False
        if item.kind == "rating" and item.value_text and item.scale_labels:
            choices = [label.strip().lower() for label in item.scale_labels]
            not_a_choice = item.value_text.strip().lower() not in choices

        too_high = False
        too_low = False
        if item.value_number is not None:
            too_high = item.scale_max is not None and item.value_number > item.scale_max
            too_low = item.value_number < 0

        if item.issue == "multiple_marks":
            add(Severity.WARN, "ROW_MULTIPLE_MARKS", item.label)
            item.value_text = None
            item.value_number = None
        elif item.issue == "ambiguous_between_boxes" or not_a_choice:
            add(Severity.WARN, "ROW_AMBIGUOUS_MARK", item.label)
            item.value_text = None
            item.value_number = None
        elif too_high or too_low:
            add(Severity.WARN, "SCORE_INVALID", item.label)
            item.value_number = None
        elif not item.value_text and item.value_number is None:
            if week_of(item.label) not in no_lesson_weeks:
                add(Severity.WARN, "ROW_BLANK", item.label)

    # Weeks left out of the reading. Every month has at least four.

    weeks_read = {week_of(item.label) for item in cleaned.items if week_of(item.label)}
    if weeks_read:
        for week in ("1", "2", "3", "4"):
            if week not in weeks_read:
                add(Severity.WARN, "ROW_BLANK", f"Week {week}: nothing was read")

    # tests

    for item in cleaned.items:
        test = item.test
        if item.kind != "test" or test is None:
            continue

        name = test.name or "Unnamed test"
        if test.score is not None and test.out_of is not None:
            if test.score > test.out_of or test.score < 0:
                add(Severity.WARN, "SCORE_INVALID", f"{name}: {test.score:g}/{test.out_of:g}")
                test.score = None
                test.out_of = None
        elif test.name or test.date:
            add(Severity.WARN, "TEST_INCOMPLETE", f"{name}: score or maximum missing")

        if test.date and form_month:
            parts = re.split(r"[/. -]+", test.date.strip())  # "14/11" becomes ["14", "11"]
            if len(parts) < 2 or month_number(parts[1]) != form_month:
                add(Severity.WARN, "DATE_OUT_OF_MONTH", f"{name}: {test.date}")

    # Written comments and second reads

    if cleaned.names_removed:
        add(Severity.WARN, "NAME_IN_COMMENT", "A name was removed")
    if cleaned.text_contains_instructions:
        add(Severity.HOLD, "PROMPT_INJECTION", "Some writing tries to give the AI instructions")
    for difference in disagreements:
        add(Severity.WARN, "READ_DISAGREEMENT", difference)

    # Outcomes

    severities = [flag.severity for flag in flags]
    if Severity.HOLD in severities:
        outcome = Outcome.HOLD_FOR_REVIEW
    elif Severity.WARN in severities:
        outcome = Outcome.ACCEPT_WITH_FLAGS
    else:
        outcome = Outcome.ACCEPT

    return CheckResult(outcome=outcome, flags=flags, cleaned=cleaned)
