"""Read once with the cheap model, and only pay for more reads when the checks see a reason."""

from collections.abc import Callable

from .checks import check_form
from .config import FAST_MODEL, STRONG_MODEL
from .models import CheckResult, Extraction, Item, Register, Severity


def looks_like_id(text: str | None) -> bool:
    """One letter, P or T, then four digits."""
    if not text:
        return False
    return len(text) == 5 and text[0] in "PT" and text[1:].isdigit()


def pick_id(first: str | None, second: str | None) -> str | None:
    """Choose between two readings of the same ID. None means we can't tell."""
    if first == second:
        return first
    if looks_like_id(first) and not looks_like_id(second):
        return first
    if not looks_like_id(first) and looks_like_id(second):
        return second
    return None


def same_text(first: str | None, second: str | None) -> bool:
    """True if they match, ignoring capitals and spaces at the ends."""
    return (first or "").strip().lower() == (second or "").strip().lower()


def row_name(item: Item) -> str:
    """What to match a row by: a test's own name, or the printed label."""
    if item.kind == "test" and item.test and item.test.name:
        return item.test.name
    return item.label


def find_row(wanted: Item, rows: list[Item]) -> Item | None:
    """Find the same row in the other reading. None means it isn't there."""
    for row in rows:
        if row.kind == wanted.kind and same_text(row_name(row), row_name(wanted)):
            return row
    return None


def has_value(item: Item) -> bool:
    """True if something was read for this row."""
    if item.kind == "test":
        return item.test is not None and item.test.score is not None
    return item.value_text is not None or item.value_number is not None


def merge_readings(first: Extraction, second: Extraction) -> tuple[Extraction, list[str]]:
    """Keep what two readings agree on. Blank what they don't, and describe each difference."""
    merged = first.model_copy(deep=True)
    differences = []

    # IDs, page by page

    for page, other in zip(merged.pages, second.pages, strict=False):
        pupil_id = pick_id(page.pupil_id.text, other.pupil_id.text)
        if pupil_id is None and page.pupil_id.text != other.pupil_id.text:
            differences.append(f"Pupil ID: {page.pupil_id.text} or {other.pupil_id.text}")
        page.pupil_id.text = pupil_id

        tutor_id = pick_id(page.tutor_id.text, other.tutor_id.text)
        if tutor_id is None and page.tutor_id.text != other.tutor_id.text:
            differences.append(f"Tutor ID: {page.tutor_id.text} or {other.tutor_id.text}")
        page.tutor_id.text = tutor_id

    # Subject and month

    if not same_text(merged.subject, second.subject):
        differences.append(f"Subject: {merged.subject} or {second.subject}")
        merged.subject = None

    if not same_text(merged.month, second.month):
        differences.append(f"Month: {merged.month} or {second.month}")
        merged.month = None

    # Ratings, numbers and tests

    for item in merged.items:
        other = find_row(item, second.items)
        if other is None:
            if item.kind in ("rating", "number", "test") and has_value(item):
                differences.append(f"{row_name(item)}: only one reading has this row")
            continue

        if item.kind == "rating" and not same_text(item.value_text, other.value_text):
            differences.append(f"{item.label}: {item.value_text} or {other.value_text}")
            item.value_text = None

        if item.kind == "number" and item.value_number != other.value_number:
            differences.append(f"{item.label}: {item.value_number} or {other.value_number}")
            item.value_number = None

        if item.kind == "test" and item.test and other.test:
            name = row_name(item)
            if item.test.score != other.test.score:
                differences.append(f"{name} score: {item.test.score} or {other.test.score}")
                item.test.score = None
            if item.test.out_of != other.test.out_of:
                differences.append(f"{name} out of: {item.test.out_of} or {other.test.out_of}")
                item.test.out_of = None

    # Rows that only the second reading has

    for item in second.items:
        if item.kind in ("rating", "number", "test") and find_row(item, first.items) is None:
            merged.items.append(item.model_copy(deep=True))
            if has_value(item):
                differences.append(f"{row_name(item)}: only one reading has this row")

    # A warning from either reading counts

    if second.text_contains_instructions:
        merged.text_contains_instructions = True
    if second.hard_to_read:
        merged.hard_to_read = True
    merged.names_removed = first.names_removed + second.names_removed

    return merged, differences


def needs_another_look(reading: Extraction, result: CheckResult) -> bool:
    """True if there is any reason to doubt this reading."""
    if reading.hard_to_read:
        return True

    for flag in result.flags:
        if flag.severity != Severity.INFO:
            return True

    for page in reading.pages:
        if not page.pupil_id.clear or not page.tutor_id.clear:
            return True

    return False


def needs_strong_model(result: CheckResult) -> bool:
    """True if two reads still disagree, or an ID is not in the register."""
    for flag in result.flags:
        if flag.code in ("READ_DISAGREEMENT", "ID_NOT_FOUND"):
            return True
    return False


def count_problems(result: CheckResult) -> int:
    """How bad a result is. One hold counts for more than any number of warnings."""
    total = 0
    for flag in result.flags:
        if flag.severity == Severity.HOLD:
            total += 100
        elif flag.severity == Severity.WARN:
            total += 1
    return total


def gated_read(
    read: Callable[[str], Extraction],
    register: Register,
    first_model: str = FAST_MODEL,
    second_model: str = FAST_MODEL,
) -> CheckResult:
    """Decide how many reads a form needs. `read(model)` makes one fresh read each time."""

    def merge_and_check(a: Extraction, b: Extraction) -> CheckResult:
        merged, differences = merge_readings(a, b)
        return check_form(merged, register, differences)

    first = read(first_model)
    result = check_form(first, register)
    if not needs_another_look(first, result):
        return result

    second = read(second_model)
    result = merge_and_check(first, second)
    if result.cleaned.text_contains_instructions or not needs_strong_model(result):
        return result

    third = read(STRONG_MODEL)
    results = [result, merge_and_check(first, third), merge_and_check(second, third)]
    for result in results:
        if result.cleaned.text_contains_instructions:
            return result  # one read that saw an instruction can't be outvoted
    return min(results, key=count_problems)
