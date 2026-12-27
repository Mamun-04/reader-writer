"""Turn a checked form into plain facts for the report. No AI is used here."""

from .models import CheckResult


def collect_facts(result: CheckResult) -> list[str]:
    """List what the form says, one line per answer. Blank answers are left out."""
    form = result.cleaned
    facts = [f"Subject: {form.subject}", f"Month: {form.month}"]

    for item in form.items:
        if item.kind == "rating" and item.value_text:
            facts.append(f"{item.label}: {item.value_text}")

        if item.kind == "number" and item.value_number is not None:
            fact = f"{item.label}: {item.value_number:g}"
            if item.scale_max is not None:
                fact += f"/{item.scale_max:g}"
            facts.append(fact)

        if item.kind == "test" and item.test and item.test.score is not None:
            if item.test.out_of is not None:
                facts.append(f"{item.test.name}: {item.test.score:g}/{item.test.out_of:g}")

        if item.kind in ("topics", "tick_list") and item.entries:
            facts.append(f"{item.label}: {', '.join(item.entries)}")

        if item.kind == "text" and item.value_text:
            facts.append(f"{item.label}: {item.value_text}")

    return facts
