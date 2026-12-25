import shutil

import pytest
from helpers import DATA, load_pack, perfect_reading

from report_reader import evaluate as module
from report_reader.cli import main
from report_reader.config import cost_usd
from report_reader.models import Reading


@pytest.fixture
def root(tmp_path):
    """A project folder with the answer keys but no scans and no saved readings."""
    for source in DATA.glob("*/*.json"):
        target = tmp_path / "data" / source.parent.name / source.name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(source, target)
    return tmp_path


def fake_read_form(pdf, model):
    answer = load_pack(pdf.parent.parent.name)[0][pdf.stem]
    extraction = perfect_reading(answer)
    return Reading(extraction=extraction, model=model, input_tokens=1000, output_tokens=1000)


def test_cost():
    assert cost_usd("claude-haiku-5-5", 1_000_000, 1_000_000) == pytest.approx(0.60)


def test_offline_with_nothing_saved_skips_every_form(root):
    results, skipped = module.evaluate(root, [], offline=True)
    assert results == []
    assert len(skipped) == 30


def test_readings_are_saved_and_reused(root, monkeypatch):
    monkeypatch.setattr(module, "read_form", fake_read_form)
    first, _ = module.evaluate(root, ["A01"])
    assert first[0].wrong == []
    assert first[0].values == 8

    monkeypatch.setattr(module, "read_form", None)  # a second API call would now crash
    second, skipped = module.evaluate(root, ["A01"], offline=True)
    assert skipped == []
    assert second[0].reads == first[0].reads


def test_the_command_line_writes_a_summary(root, monkeypatch):
    monkeypatch.setattr(module, "read_form", fake_read_form)
    assert main(["evaluate", "--root", str(root)]) == 0
    assert "Forms: 30" in (root / "results" / "summary.md").read_text()
