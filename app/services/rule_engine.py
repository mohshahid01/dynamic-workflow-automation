from collections import defaultdict
from uuid import UUID


def is_empty(value) -> bool:
    return (
        value is None
        or value == []
        or (isinstance(value, str) and value.strip() == "")
    )


def evaluate_condition(trigger_value, operator: str, comparison_value: str) -> bool:
    """Evaluate one conditional rule against its trigger answer."""

    if operator == "is_empty":
        return is_empty(trigger_value)

    if is_empty(trigger_value):
        return False

    if operator == "equals":
        return str(trigger_value) == comparison_value

    if operator == "not_equals":
        return str(trigger_value) != comparison_value

    if operator == "contains":
        if isinstance(trigger_value, list):
            return comparison_value in trigger_value
        return comparison_value in str(trigger_value)

    if operator in {"greater_than", "less_than"}:
        try:
            actual = float(trigger_value)
            expected = float(comparison_value)
        except (TypeError, ValueError):
            raise ValueError(
                "Numeric conditional rules require numeric trigger values"
            )

        return actual > expected if operator == "greater_than" else actual < expected

    raise ValueError(f"Unsupported conditional operator: {operator}")


def evaluate_field_states(
    field_ids: set[UUID],
    rules: list,
    answers: dict[UUID, object],
) -> dict[UUID, dict[str, bool]]:
    """Determine visibility, enabled, and required state for every field."""

    states = {
        field_id: {
            "visible": True,
            "enabled": True,
            "required": False,
        }
        for field_id in field_ids
    }

    grouped_rules = defaultdict(list)

    for rule in rules:
        if (
            rule.trigger_field_id in field_ids
            and rule.target_field_id in field_ids
        ):
            grouped_rules[rule.target_field_id].append(rule)

    for target_id, target_rules in grouped_rules.items():
        matched_rules = []

        for rule in target_rules:
            if evaluate_condition(
                answers.get(rule.trigger_field_id),
                rule.operator,
                rule.comparison_value,
            ):
                matched_rules.append(rule)

        def has_action(action):
            return any(
                rule.action == action and rule in matched_rules
                for rule in target_rules
            )

        show_rules = [r for r in target_rules if r.action == "show"]
        enable_rules = [r for r in target_rules if r.action == "enable"]

        if show_rules:
            states[target_id]["visible"] = has_action("show")

        if has_action("hide"):
            states[target_id]["visible"] = False

        if enable_rules:
            states[target_id]["enabled"] = has_action("enable")

        if has_action("disable"):
            states[target_id]["enabled"] = False

        if has_action("require"):
            states[target_id]["required"] = True

    return states
