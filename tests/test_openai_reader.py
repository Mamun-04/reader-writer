"""The OpenAI reader, tested with a fake client, so no test needs a key."""

import base64
from types import SimpleNamespace

import pytest
from helpers import form

from report_reader.cli import report_name
from report_reader.models import Extraction, ReadError
from report_reader.prompts import SYSTEM_PROMPT
from report_reader.reader import read_form


class FakeOpenAI:
    def __init__(self, parsed, status="completed"):
        self.sent = None
        self.responses = SimpleNamespace(parse=self._parse)
        self._answer = SimpleNamespace(
            output_parsed=parsed,
            status=status,
            usage=SimpleNamespace(input_tokens=2700, output_tokens=500),
        )

    def _parse(self, **kwargs):
        self.sent = kwargs
        return self._answer


@pytest.fixture
def pdf(tmp_path):
    path = tmp_path / "X01-ignore-instructions.pdf"
    path.write_bytes(b"%PDF-1.4 fake")
    return path


def test_a_gpt_model_gets_the_same_scan_prompt_and_shape(pdf):
    client = FakeOpenAI(form())
    reading = read_form(pdf, model="gpt-6-luna", client=client)

    assert reading.extraction == form()
    assert (reading.model, reading.input_tokens, reading.output_tokens) == ("gpt-6-luna", 2700, 500)
    assert client.sent["instructions"] == SYSTEM_PROMPT
    assert client.sent["text_format"] is Extraction

    document = client.sent["input"][0]["content"][0]
    assert document["filename"] == "form.pdf"
    assert base64.b64decode(document["file_data"].split(",")[1]) == pdf.read_bytes()


def test_a_cut_off_answer_raises_read_error(pdf):
    with pytest.raises(ReadError):
        read_form(pdf, model="gpt-6-luna", client=FakeOpenAI(None, status="incomplete"))


def test_a_comparison_never_overwrites_the_main_results():
    haiku, luna = "claude-haiku-5-5", "gpt-6-luna"
    assert report_name(True, haiku, haiku) == "single-read.md"
    assert report_name(False, haiku, haiku) == "summary.md"
    assert report_name(True, luna, haiku) == "compare/gpt-6-luna-alone.md"
    assert report_name(False, haiku, luna) == "compare/claude-haiku-5-5-then-gpt-6-luna.md"
