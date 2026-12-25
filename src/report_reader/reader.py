"""Send one scanned form to Claude and get back a validated Extraction."""

from pathlib import Path

import anthropic

from .config import FAST_MODEL
from .models import Reading


class ReadError(Exception):
    """Claude did not return a usable reading (for example, a refusal or a cut-off answer)."""


def read_form(
    pdf_path: Path, model: str = FAST_MODEL, client: anthropic.Anthropic | None = None
) -> Reading:
    """Read one PDF. The API key comes from the ANTHROPIC_API_KEY environment variable.

    TODO, in order:
      1. Use the client passed in, or create anthropic.Anthropic(). It already retries dropped
         connections, rate limits and server errors, so no retry loop is needed.
      2. Base64-encode the file and call client.messages.parse(...) with:
           - model, max_tokens=MAX_TOKENS, system=SYSTEM_PROMPT
           - one user message holding a "document" block (the PDF) and then a "text" block
             (USER_PROMPT)
           - output_format=Extraction, so the SDK validates the answer against models.py
      3. Raise ReadError if stop_reason is not "end_turn" or parsed_output is None.
         A long form cut off at max_tokens can also fail validation inside parse():
         turn pydantic.ValidationError into a ReadError too.
      4. Return a Reading with the extraction, the `model` argument (it is the key used for
         prices) and the token counts from .usage.

    Docs: https://platform.claude.com/docs/en/build-with-claude/pdf-support
          https://platform.claude.com/docs/en/build-with-claude/structured-outputs
    """
    raise NotImplementedError("read_form")
