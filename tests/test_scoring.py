import pytest
from helpers import exam, item, load_pack, perfect_reading, score

from report_reader.evaluate import PACKS
from report_reader.scoring import wrong_values

CASES = [(pack, name) for pack in PACKS for name in load_pack(pack)[0]]


def number(label, value, scale_max=10):
    return {"label": label, "kind": "number", "scale_max": scale_max, "value": value}


def rating(label, value):
    return {"label": label, "kind": "rating", "value": value}


def test_right_and_wrong_values_are_counted():
    wrong, total = wrong_values(
        [number("Effort", 7), number("Homework", 8)], [score("Effort", 7), score("Homework", 3)]
    )
    assert total == 2
    assert wrong == ["Homework: wanted 8, got 3"]


def test_a_missing_row_is_wrong_even_if_it_should_be_blank():
    wrong, _ = wrong_values([number("Effort", None)], [])
    assert wrong == ["Effort: wanted blank, got missing"]


def test_the_right_value_in_the_wrong_row_is_wrong():
    answers = [rating("Behaviour", "Good"), rating("Homework", "Poor")]
    swapped = [
        item("Behaviour", "rating", value_text="Poor"),
        item("Homework", "rating", value_text="Good"),
    ]
    assert len(wrong_values(answers, swapped)[0]) == 2


def test_an_extra_row_does_not_shift_the_rest():
    answers = [rating("Week 1 - Effort", "Good"), rating("Week 1 - Behaviour", "Poor")]
    read = [
        item("Week 1", "rating"),
        item("Week 1 - Effort", "rating", value_text="Good"),
        item("Week 1 - Behaviour", "rating", value_text="Poor"),
    ]
    assert wrong_values(answers, read)[0] == []


def test_an_extra_row_is_ignored_when_labels_are_worded_differently():
    answers = [number("Cells: target grade", 6), number("Cells: effort", 3)]
    read = [score("Year", 9), score("Cells - Target (1-9)", 6), score("Cells - Effort (1-4)", 3)]
    assert wrong_values(answers, read)[0] == []


def test_an_impossible_score_should_have_been_blanked():
    answer = {"label": "Test", "kind": "test", "value": {"score": 45, "out_of": 40}}
    assert wrong_values([answer], [exam("Essay", None, None)])[0] == []
    assert len(wrong_values([answer], [exam("Essay", 45, 40)])[0]) == 1


@pytest.mark.parametrize(("pack", "name"), CASES)
def test_every_answer_key_can_be_scored(pack, name):
    answer = load_pack(pack)[0][name]
    _, total = wrong_values(answer["truth"]["items"], perfect_reading(answer).items)
    assert total > 0
