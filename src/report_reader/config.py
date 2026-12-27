"""Model names and prices in one place."""

FAST_MODEL = "claude-haiku-5-5"
STRONG_MODEL = "claude-sonnet-5-6"

# The most Claude may write for one form, including any thinking before its answer.
# A messy two-page form can use over 8,000. You only pay for what is used.
MAX_TOKENS = 16_000

# US dollars per million tokens (input, output), checked 25 to 27 December 2026.
# Haiku's price is for prompts up to 100,000 tokens, far more than one form needs.
# https://platform.claude.com/docs/en/about-claude/pricing
PRICES = {
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-sonnet-5-6": (2.00, 10.00),
    "gpt-6-luna": (0.10, 0.50),  # https://developers.openai.com/docs/models/gpt-6-luna
}


def cost_usd(model: str, input_tokens: int, output_tokens: int) -> float:
    price_in, price_out = PRICES[model]
    return (input_tokens * price_in + output_tokens * price_out) / 1_000_000
