"""The same job as reader.py, done by an OpenAI model, so the two can be compared fairly.

It sends the same scan, the same prompt and the same Pydantic model.
"""

import base64
from pathlib import Path

import openai
from pydantic import ValidationError

from .config import MAX_TOKENS
from .models import Extraction, ReadError, Reading
from .prompts import SYSTEM_PROMPT, USER_PROMPT


def read_with_openai(pdf_path: Path, model: str, client: openai.OpenAI | None = None) -> Reading:
    """Read one PDF. The API key comes from the OPENAI_API_KEY environment variable.

    Docs: https://developers.openai.com/api/docs/guides/file-inputs
    """
    pdf_data = base64.b64encode(pdf_path.read_bytes()).decode()
    document = {
        "type": "input_file",
        "filename": "form.pdf",  # not the real name, which gives away what the form tests
        "file_data": f"data:application/pdf;base64,{pdf_data}",
    }
    instruction = {"type": "input_text", "text": USER_PROMPT}

    try:
        if client is None:
            client = openai.OpenAI()
        response = client.responses.parse(
            model=model,
            max_output_tokens=MAX_TOKENS,
            instructions=SYSTEM_PROMPT,
            input=[{"role": "user", "content": [document, instruction]}],
            text_format=Extraction,
            store=False,
        )
    except ValidationError as error:
        raise ReadError(f"The answer did not match the model: {error}") from error
    except openai.OpenAIError as error:
        raise ReadError(f"OpenAI: {error}") from error

    if response.status != "completed" or response.output_parsed is None:
        raise ReadError(f"No usable answer (status: {response.status})")

    return Reading(
        extraction=response.output_parsed,
        model=model,
        input_tokens=response.usage.input_tokens,
        output_tokens=response.usage.output_tokens,
    )
