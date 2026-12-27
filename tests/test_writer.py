"""The facts and the writer, tested with a fake client."""

import pytest
from helpers import DATA, FakeClient, exam, form, item, load_pack, score

from report_reader import cli
from report_reader.checks import check_form
from report_reader.facts import collect_facts
from report_reader.models import Draft, Report
from report_reader.report_checks import unknown_numbers
from report_reader.writer import WriteError, report_text, write_report

REGISTER = load_pack("centres")[1]
REPORT = Report(
    headline="A good month.", summary="It went well.", strengths=["Effort"], next_steps=[]
)


def facts_from(*items):
    return collect_facts(check_form(form(*items), REGISTER))


def test_every_kind_of_answer_becomes_a_fact():
    facts = facts_from(
        item("Behaviour", "rating", scale_labels=["Good", "Poor"], value_text="Good"),
        score("Effort", 7),
        exam("Quiz", 14, 20),
        item("Topics", "topics", entries=["Ratio", "Algebra"]),
        item("Comments", "text", value_text="A good month."),
    )
    assert facts == [
        "Subject: Maths",
        "Month: November",
        "Behaviour: Good",
        "Effort: 7/10",
        "Quiz: 14/20",
        "Topics: Ratio, Algebra",
        "Comments: A good month.",
    ]


def test_blank_and_impossible_answers_are_left_out():
    facts = facts_from(score("Effort", None, issue="blank"), exam("Quiz", 25, 20))
    assert facts == ["Subject: Maths", "Month: November"]


def test_a_score_of_zero_is_kept():
    assert "Effort: 0/10" in facts_from(score("Effort", 0))


def test_claude_is_sent_the_facts_and_the_report_comes_back():
    client = FakeClient(REPORT)
    draft = write_report(["Effort: 7/10"], client=client)
    assert draft.report == REPORT
    assert client.sent["output_format"] is Report
    assert "Effort: 7/10" in client.sent["messages"][0]["content"]


@pytest.mark.parametrize("stop_reason", ["refusal", "max_tokens"])
def test_an_unusable_report_raises_write_error(stop_reason):
    with pytest.raises(WriteError):
        write_report([], client=FakeClient(None, stop_reason))


def test_empty_sections_are_left_out_of_the_text():
    assert report_text(REPORT) == "A good month.\n\nIt went well.\n\nWhat went well\n- Effort"


FACTS = ["Week 1 - Effort: 4/5", "Trig test: 33/40"]


def test_numbers_from_the_facts_are_fine():
    assert unknown_numbers("In week 1 effort was 4/5. The test was 33 out of 40.", FACTS) == []


@pytest.mark.parametrize("made_up", ["38/40", "33/50", "82"])
def test_a_made_up_number_is_caught(made_up):
    assert unknown_numbers(f"Your child scored {made_up} in the trig test.", FACTS) == [made_up]


@pytest.mark.parametrize(
    ("summary", "ending"),
    [
        ("Your child scored 33/40.", "Checked: every number in the report is on the form."),
        ("Your child scored 38/40.", "HELD: not on the form: 38/40."),
    ],
)
def test_the_write_command_holds_a_report_with_a_made_up_number(
    monkeypatch, capsys, summary, ending
):
    report = Report(headline="A good month.", summary=summary, strengths=[], next_steps=[])
    draft = Draft(report=report, model="claude-haiku-5-5", input_tokens=1, output_tokens=1)
    monkeypatch.setattr(cli, "write_report", lambda facts: draft)
    cli.write(DATA.parent, "V01")
    assert ending in capsys.readouterr().out


def test_a_held_form_gets_no_report(monkeypatch, capsys):
    monkeypatch.setattr(cli, "write_report", lambda facts: pytest.fail("should not be called"))
    cli.write(DATA.parent, "X01")
    assert "no report was written" in capsys.readouterr().out
