"""The gate is tested with made-up readings, to check when it pays for another read."""

from helpers import exam, form, item, load_pack, page, score

from report_reader.config import FAST_MODEL, STRONG_MODEL
from report_reader.gate import gated_read, merge_readings
from report_reader.models import Outcome

REGISTER = load_pack("centres")[1]


class FakeReads:
    def __init__(self, *readings):
        self.readings, self.models = list(readings), []

    def __call__(self, model):
        self.models.append(model)
        return self.readings.pop(0)


def test_merging_keeps_agreement_and_blanks_the_rest():
    a = form(score("Effort", 7), score("Homework", 8), exam("Quiz", 14, 20))
    b = form(score("Effort", 7), score("Homework", 3), exam("Quiz", 19, 20))
    merged, disagreements = merge_readings(a, b)
    assert merged.items[0].value_number == 7
    assert merged.items[1].value_number is None
    assert merged.items[2].test.score is None
    assert merged.items[2].test.out_of == 20
    assert len(disagreements) == 2


def test_merging_matches_rows_by_label():
    a = form(item("Week 1", "rating"), score("Effort", 7), score("Homework", 8))
    b = form(score("Effort", 7), score("Homework", 8))
    assert merge_readings(a, b)[1] == []


def test_merging_blanks_ids_that_differ():
    a, b = form(), form(pages=[page(1, "P2407", "T3081")])
    merged, disagreements = merge_readings(a, b)
    assert merged.pages[0].pupil_id.text is None
    assert disagreements


def test_merging_keeps_a_row_only_one_reading_has():
    short, full = form(score("Effort", 7)), form(score("Effort", 7), exam("Quiz", 14, 20))
    for a, b in ((short, full), (full, short)):
        merged, disagreements = merge_readings(a, b)
        assert [i.label for i in merged.items] == ["Effort", "Test"]
        assert disagreements == ["Quiz: only one reading has this row"]


def test_merging_keeps_a_blank_row_only_one_reading_has():
    short = form(score("Effort", 7))
    full = form(score("Effort", 7), score("Homework", None, issue="blank"))
    merged, disagreements = merge_readings(short, full)
    assert len(merged.items) == 2
    assert disagreements == []


def test_merging_keeps_an_injection_warning_from_either_reading():
    safe, attack = form(), form(text_contains_instructions=True)
    assert merge_readings(safe, attack)[0].text_contains_instructions
    assert merge_readings(attack, safe)[0].text_contains_instructions


def test_a_clean_form_is_read_once():
    reads = FakeReads(form())
    assert gated_read(reads, REGISTER).outcome == Outcome.ACCEPT
    assert reads.models == [FAST_MODEL]


def test_a_doubtful_form_is_read_twice():
    blank = form(score("Effort", 7), score("Homework", None, issue="blank"))
    reads = FakeReads(blank, blank)
    assert gated_read(reads, REGISTER).outcome == Outcome.ACCEPT_WITH_FLAGS
    assert reads.models == [FAST_MODEL, FAST_MODEL]


def test_an_unclear_id_is_a_reason_to_read_again():
    reads = FakeReads(form(pages=[page(1, "P2401", "T3081", clear=False)]), form())
    gated_read(reads, REGISTER)
    assert reads.models == [FAST_MODEL, FAST_MODEL]


def test_the_strong_model_settles_a_disagreement():
    wrong = form(pages=[page(1, "P2471", "T3081")])
    reads = FakeReads(wrong, form(), form())
    assert gated_read(reads, REGISTER).outcome == Outcome.ACCEPT
    assert reads.models == [FAST_MODEL, FAST_MODEL, STRONG_MODEL]


def test_two_reads_of_an_attack_do_not_pay_for_a_third():
    attack = form(text_contains_instructions=True)
    reads = FakeReads(attack, form(pages=[page(1, "P2471", "T3081")]))
    assert gated_read(reads, REGISTER).outcome == Outcome.HOLD_FOR_REVIEW
    assert reads.models == [FAST_MODEL, FAST_MODEL]


def test_an_attack_only_the_strong_model_sees_is_held():
    wrong = form(pages=[page(1, "P2471", "T3081")])
    reads = FakeReads(wrong, form(), form(text_contains_instructions=True))
    assert gated_read(reads, REGISTER).outcome == Outcome.HOLD_FOR_REVIEW


def test_the_second_read_can_use_another_model():
    blank = form(score("Effort", 7), score("Homework", None, issue="blank"))
    reads = FakeReads(blank, blank)
    gated_read(reads, REGISTER, second_model="gpt-6-luna")
    assert reads.models == [FAST_MODEL, "gpt-6-luna"]
