"""The rules for check_form. Write them one at a time and run `pytest tests/test_checks.py`."""

import pytest
from helpers import exam, form, item, load_pack, page, perfect_reading, score

from report_reader.checks import check_form
from report_reader.evaluate import PACKS
from report_reader.models import Outcome
from report_reader.scoring import wrong_values

CASES = [(pack, name) for pack in PACKS for name in load_pack(pack)[0]]
REGISTER = load_pack("centres")[1]


def codes(extraction, disagreements=()):
    return {flag.code for flag in check_form(extraction, REGISTER, disagreements).flags}


def outcome(extraction):
    return check_form(extraction, REGISTER).outcome


def test_a_clean_form_is_accepted():
    result = check_form(form(), REGISTER)
    assert result.outcome == Outcome.ACCEPT
    assert result.flags == []


@pytest.mark.parametrize(
    ("changes", "code"),
    [
        ({"pages": [page(1, None, "T3081")]}, "ID_NOT_FOUND"),
        ({"pages": [page(1, "P2471", "T3081")]}, "ID_NOT_FOUND"),  # P2417 with digits swapped
        ({"pages": [page(1, "P2401", "T3081"), page(2, "P2403", None)]}, "ID_MISMATCH_PUPIL"),
        ({"pages": [page(1, "P2401", "T3081"), page(2, "P2401", "T3092")]}, "ID_MISMATCH_TUTOR"),
        ({"pages": [page(1, "P2401", "T3092")]}, "TUTOR_NOT_ASSIGNED"),
        ({"subject": None}, "SUBJECT_MISSING"),
        ({"subject": "Maths and Science"}, "SUBJECT_MISSING"),
        ({"month": None}, "MONTH_MISSING"),
        ({"month": "Smarch"}, "MONTH_MISSING"),
    ],
)
def test_identity_problems_hold_the_form(changes, code):
    extraction = form(**changes)
    assert code in codes(extraction)
    assert outcome(extraction) == Outcome.HOLD_FOR_REVIEW


@pytest.mark.parametrize("month", ["November", "november", "Nov", "11"])
def test_months_can_be_written_in_different_ways(month):
    assert outcome(form(month=month)) == Outcome.ACCEPT


@pytest.mark.parametrize(
    ("row", "code"),
    [
        (score("Homework", 11), "SCORE_INVALID"),
        (score("Homework", -1), "SCORE_INVALID"),
        (score("Homework", 7, issue="multiple_marks"), "ROW_MULTIPLE_MARKS"),
        (score("Homework", 7, issue="ambiguous_between_boxes"), "ROW_AMBIGUOUS_MARK"),
        (
            item("Homework", "rating", scale_labels=["Good", "Poor"], value_text="Fine"),
            "ROW_AMBIGUOUS_MARK",
        ),
    ],
)
def test_doubtful_values_are_flagged_and_blanked(row, code):
    result = check_form(form(score("Effort", 7), row), REGISTER)
    assert code in {f.code for f in result.flags}
    assert result.outcome == Outcome.ACCEPT_WITH_FLAGS
    assert result.cleaned.items[0].value_number == 7
    assert result.cleaned.items[1].value_number is None
    assert result.cleaned.items[1].value_text is None


def test_an_impossible_test_score_is_blanked():
    result = check_form(form(exam("Essay", 45, 40)), REGISTER)
    assert "SCORE_INVALID" in {f.code for f in result.flags}
    assert result.cleaned.items[0].test.score is None


def test_the_original_reading_is_not_changed():
    extraction = form(score("Homework", 11))
    check_form(extraction, REGISTER)
    assert extraction.items[0].value_number == 11


def test_an_empty_row_is_flagged():
    assert "ROW_BLANK" in codes(form(score("Effort", None, issue="blank")))


def week(number: int):
    label = f"Week {number} - Effort"
    return item(label, "rating", scale_labels=["Good", "Poor"], value_text="Good")


def test_a_week_left_out_of_the_reading_is_flagged():
    result = check_form(form(week(1), week(2), week(3)), REGISTER)
    assert result.outcome == Outcome.ACCEPT_WITH_FLAGS
    assert [f.detail for f in result.flags] == ["Week 4: nothing was read"]


def test_empty_rows_are_fine_in_a_week_with_no_lesson():
    extraction = form(
        *(week(number) for number in (1, 2, 3, 4)),
        item("Week 5 - No lesson", "tick_list", entries=["No lesson"]),
        item("Week 5 - Effort", "rating", scale_labels=["Good", "Poor"], issue="blank"),
    )
    assert outcome(extraction) == Outcome.ACCEPT


def test_a_named_test_needs_a_score():
    assert "TEST_INCOMPLETE" in codes(form(exam("Algebra check", None, 40)))
    # An unused test row is normal.
    assert outcome(form(score("Effort", 7), exam(None, None, None))) == Outcome.ACCEPT


def test_a_test_date_must_be_in_the_month_of_the_form():
    assert "DATE_OUT_OF_MONTH" in codes(form(exam("Quiz", 8, 10, date="14/10")))
    assert outcome(form(exam("Quiz", 8, 10, date="14/11"))) == Outcome.ACCEPT


def test_names_and_instructions_are_flagged():
    assert "NAME_IN_COMMENT" in codes(form(names_removed=["Kieran"]))
    assert "PROMPT_INJECTION" in codes(form(text_contains_instructions=True))


def test_disagreements_between_reads_are_flagged():
    assert "READ_DISAGREEMENT" in codes(form(), ["Effort: 7 or 1"])


@pytest.mark.parametrize(("pack", "name"), CASES)
def test_a_perfect_reading_gets_the_outcome_in_the_answer_key(pack, name):
    answers, register = load_pack(pack)
    answer = answers[name]
    result = check_form(perfect_reading(answer), register)
    raised = {f.code for f in result.flags}
    assert result.outcome == answer["disposition"], raised
    assert set(answer["flags"]) <= raised
    assert wrong_values(answer["truth"]["items"], result.cleaned.items)[0] == []


@pytest.mark.parametrize(
    ("subject", "tutor", "code"),
    [
        ("Maths", "T1006", None),
        ("English", "T1004", None),
        ("English", "T1006", "SUBJECT_MISMATCH"),  # a real tutor, but for the pupil's Maths
        ("History", "T1006", "SUBJECT_MISMATCH"),
        ("Maths", "T1003", "TUTOR_NOT_ASSIGNED"),
    ],
)
def test_a_pupil_can_take_several_subjects(subject, tutor, code):
    register = load_pack("autumn")[1]
    result = check_form(form(pages=[page(1, "P1005", tutor)], subject=subject), register)
    assert [flag.code for flag in result.flags] == ([code] if code else [])
