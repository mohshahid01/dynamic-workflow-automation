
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

        if operator == "greater_than":
            return actual > expected

        return actual < expected

    raise ValueError(f"Unsupported conditional operator: {operator}")


def evaluate_field_states(
    field_ids: set[UUID],
    rules: list,
    answers: dict[UUID, object],
) -> dict[UUID, dict[str, bool]]:
    """
    Determine visibility and enabled state for every field.

    Rules:
    - SHOW: if a target has show rules, at least one must match.
    - HIDE: any matching hide rule hides the target.
    - ENABLE: if a target has enable rules, at least one must match.
    - DISABLE: any matching disable rule disables the target.
    """

    states = {
        field_id: {
            "visible": True,
            "enabled": True,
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
            trigger_value = answers.get(rule.trigger_field_id)

            matched = evaluate_condition(
                trigger_value,
                rule.operator,
                rule.comparison_value,
            )

            if matched:
                matched_rules.append(rule)

        show_rules = [
            rule for rule in target_rules if rule.action == "show"
        ]
        hide_rules = [
            rule for rule in target_rules if rule.action == "hide"
        ]
        enable_rules = [
            rule for rule in target_rules if rule.action == "enable"
        ]
        disable_rules = [
            rule for rule in target_rules if rule.action == "disable"
        ]

        if show_rules:
            states[target_id]["visible"] = any(
                rule in matched_rules for rule in show_rules
            )

        if any(rule in matched_rules for rule in hide_rules):
            states[target_id]["visible"] = False

        if enable_rules:
            states[target_id]["enabled"] = any(
                rule in matched_rules for rule in enable_rules
            )

        if any(rule in matched_rules for rule in disable_rules):
            states[target_id]["enabled"] = False

    return states
