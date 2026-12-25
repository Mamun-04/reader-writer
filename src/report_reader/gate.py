"""Read once with the cheap model, and only pay for more reads when the checks see a reason."""

from collections.abc import Callable

from .models import CheckResult, Extraction, Register


def merge_readings(a: Extraction, b: Extraction) -> tuple[Extraction, list[str]]:
    """Keep what two readings agree on. Blank what they don't, and describe each difference.

    TODO: compare IDs page by page, then subject, month, and each rating, number and test score.
    Match items by label, not by position: one extra row would shift everything after it.
    """
    raise NotImplementedError("merge_readings")


def gated_read(read: Callable[[str], Extraction], register: Register) -> CheckResult:
    """Decide how many reads a form needs. `read(model)` makes one fresh read each time.

    TODO:
      1. Read with FAST_MODEL and check it. If nothing is doubtful, stop here.
         Doubtful means any flag above INFO, an ID marked not clear, or hard_to_read.
      2. Otherwise read again with FAST_MODEL, merge the two, and check the result.
      3. If they still disagree, or an ID is not in the register, read with STRONG_MODEL.
         Of the three possible pairs, keep the merged result with the fewest problems.
    """
    raise NotImplementedError("gated_read")
