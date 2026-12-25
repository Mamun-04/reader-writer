"""read_form is tested with a fake client, so no test needs an API key or costs anything."""

import base64
from types import SimpleNamespace

import pytest
from helpers import form, todo

from report_reader.models import Extraction
from report_reader.reader import ReadError, read_form

pytestmark = todo


class FakeClient:
    def __init__(self, parsed, stop_reason="end_turn"):
        self.sent = None
        self.messages = SimpleNamespace(parse=self._parse)
        self._answer = SimpleNamespace(
            parsed_output=parsed,
            stop_reason=stop_reason,
            usage=SimpleNamespace(input_tokens=5000, output_tokens=900),
        )

    def _parse(self, **kwargs):
        self.sent = kwargs
        return self._answer


@pytest.fixture
def pdf(tmp_path):
    path = tmp_path / "form.pdf"
    path.write_bytes(b"%PDF-1.4 fake")
    return path


def test_the_pdf_is_sent_and_the_reading_comes_back(pdf):
    client = FakeClient(form())
    reading = read_form(pdf, model="claude-haiku-5-5", client=client)

    assert reading.extraction == form()
    assert (reading.input_tokens, reading.output_tokens) == (5000, 900)
    assert reading.model == client.sent["model"] == "claude-haiku-5-5"
    assert client.sent["output_format"] is Extraction

    blocks = client.sent["messages"][0]["content"]
    document = next(b for b in blocks if b["type"] == "document")
    assert document["source"]["media_type"] == "application/pdf"
    assert base64.b64decode(document["source"]["data"]) == pdf.read_bytes()


@pytest.mark.parametrize("stop_reason", ["refusal", "max_tokens"])
def test_an_unusable_answer_raises_read_error(pdf, stop_reason):
    with pytest.raises(ReadError):
        read_form(pdf, client=FakeClient(None, stop_reason))
