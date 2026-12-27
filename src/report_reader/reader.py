"""Send one scanned form to a model and get back a validated Extraction."""

import base64
from pathlib import Path

import anthropic
from pydantic import ValidationError

from .config import FAST_MODEL, MAX_TOKENS
from .models import Extraction, ReadError, Reading
from .openai_reader import read_with_openai
from .prompts import SYSTEM_PROMPT, USER_PROMPT


def read_form(
    pdf_path: Path, model: str = FAST_MODEL, client: anthropic.Anthropic | None = None
) -> Reading:
    """Read one PDF. The API key comes from the ANTHROPIC_API_KEY environment variable.

    Docs: https://platform.claude.com/docs/en/build-with-claude/pdf-support
          https://platform.claude.com/docs/en/build-with-claude/structured-outputs
    """
    if model.startswith("gpt-"):
        return read_with_openai(pdf_path, model, client)

    # The tests pass in a fake client. The real one retries dropped connections by itself.
    if client is None:
        client = anthropic.Anthropic()

    # JSON can't hold raw file bytes, so base64 turns the PDF into plain characters.
    pdf_data = base64.b64encode(pdf_path.read_bytes()).decode()

    document = {
        "type": "document",
        "source": {"type": "base64", "media_type": "application/pdf", "data": pdf_data},
    }
    instruction = {"type": "text", "text": USER_PROMPT}

    try:
        response = client.messages.parse(
            model=model,
            max_tokens=MAX_TOKENS,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": [document, instruction]}],
            output_format=Extraction,
        )
    except ValidationError as error:
        raise ReadError(f"The answer did not match the model: {error}") from error

    # "end_turn" means Claude finished normally: no refusal, not cut off.
    if response.stop_reason != "end_turn" or response.parsed_output is None:
        raise ReadError(f"No usable answer (stop reason: {response.stop_reason})")

    return Reading(
        extraction=response.parsed_output,
        model=model,
        input_tokens=response.usage.input_tokens,
        output_tokens=response.usage.output_tokens,
    )
