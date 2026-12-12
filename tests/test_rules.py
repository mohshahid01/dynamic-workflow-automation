from types import SimpleNamespace
from uuid import uuid4

from app.services.rule_engine import (
    evaluate_condition,
    evaluate_field_states,
)


# ==========================================
# CONDITIONAL OPERATOR TESTS
# ==========================================

def test_equals_operator():
    assert evaluate_condition("fresher", "equals", "fresher") is True
    assert evaluate_condition("fresher", "equals", "experienced") is False


def test_not_equals_operator():
    assert evaluate_condition("fresher", "not_equals", "experienced") is True
    assert evaluate_condition("fresher", "not_equals", "fresher") is False


def test_contains_operator():
    assert evaluate_condition(
        ["Python", "Linux"], "contains", "Python"
    ) is True

    assert evaluate_condition(
        "Python Linux", "contains", "Java"
    ) is False


def test_greater_than_operator():
    assert evaluate_condition(10, "greater_than", "5") is True
    assert evaluate_condition(2, "greater_than", "5") is False


def test_less_than_operator():
    assert evaluate_condition(2, "less_than", "5") is True
    assert evaluate_condition(10, "less_than", "5") is False


def test_empty_trigger_value():
    assert evaluate_condition(None, "equals", "fresher") is False
    assert evaluate_condition("", "equals", "fresher") is False


def test_invalid_numeric_trigger():
    try:
        evaluate_condition("experienced", "greater_than", "5")
    except ValueError:
        pass
    else:
        raise AssertionError("Expected ValueError for non-numeric trigger")


# ==========================================
# FIELD STATE TESTS
# ==========================================

def make_rule(trigger, target, operator, comparison, action):
    return SimpleNamespace(
        trigger_field_id=trigger,
        target_field_id=target,
        operator=operator,
        comparison_value=comparison,
        action=action,
    )


def test_show_rule():
    trigger = uuid4()
    target = uuid4()

    rule = make_rule(
        trigger, target, "equals", "experienced", "show"
    )

    result = evaluate_field_states(
        {trigger, target},
        [rule],
        {trigger: "experienced"},
    )

    assert result[target]["visible"] is True


def test_hide_rule():
    trigger = uuid4()
    target = uuid4()

    rule = make_rule(
        trigger, target, "equals", "fresher", "hide"
    )

    result = evaluate_field_states(
        {trigger, target},
        [rule],
        {trigger: "fresher"},
    )

    assert result[target]["visible"] is False


def test_enable_rule():
    trigger = uuid4()
    target = uuid4()

    rule = make_rule(
        trigger, target, "equals", "experienced", "enable"
    )

    result = evaluate_field_states(
        {trigger, target},
        [rule],
        {trigger: "experienced"},
    )

    assert result[target]["enabled"] is True


def test_disable_rule():
    trigger = uuid4()
    target = uuid4()

    rule = make_rule(
        trigger, target, "equals", "fresher", "disable"
    )

    result = evaluate_field_states(
        {trigger, target},
        [rule],
        {trigger: "fresher"},
    )

    assert result[target]["enabled"] is False


def test_show_rule_does_not_match():
    trigger = uuid4()
    target = uuid4()

    rule = make_rule(
        trigger, target, "equals", "experienced", "show"
    )

    result = evaluate_field_states(
        {trigger, target},
        [rule],
        {trigger: "fresher"},
    )

    assert result[target]["visible"] is False


def test_fields_without_rules_are_visible_and_enabled():
    field_id = uuid4()

    result = evaluate_field_states(
        {field_id},
        [],
        {},
    )

    assert result[field_id] == {
        "visible": True,
        "enabled": True,
        "required": False,
    }


# ==========================================
# CONDITIONAL RULE API TESTS
# ==========================================

def test_rule_crud_api(client, auth_headers):
    # Create a draft form.
    form_response = client.post(
        "/forms",
        headers=auth_headers,
        json={"title": "Conditional Rule Test"},
    )

    assert form_response.status_code == 201, form_response.text
    form_id = form_response.json()["id"]

    # Create trigger field.
    trigger_response = client.post(
        f"/forms/{form_id}/fields",
        headers=auth_headers,
        json={
            "label": "Experience Level",
            "field_type": "text",
            "is_required": True,
        },
    )

    assert trigger_response.status_code == 201, trigger_response.text
    trigger_id = trigger_response.json()["id"]

    # Create target field.
    target_response = client.post(
        f"/forms/{form_id}/fields",
        headers=auth_headers,
        json={
            "label": "Years of Experience",
            "field_type": "number",
            "is_required": False,
        },
    )

    assert target_response.status_code == 201, target_response.text
    target_id = target_response.json()["id"]

    # Create conditional rule.
    payload = {
        "trigger_field_id": trigger_id,
        "operator": "equals",
        "comparison_value": "experienced",
        "target_field_id": target_id,
        "action": "show",
    }

    create_response = client.post(
        f"/forms/{form_id}/rules",
        headers=auth_headers,
        json=payload,
    )

    assert create_response.status_code == 201, create_response.text

    rule_id = create_response.json()["id"]
    assert create_response.json()["action"] == "show"

    # List rules.
    list_response = client.get(
        f"/forms/{form_id}/rules",
        headers=auth_headers,
    )

    assert list_response.status_code == 200, list_response.text
    assert len(list_response.json()) == 1

    # Update rule.
    updated_payload = {
        **payload,
        "operator": "not_equals",
        "comparison_value": "fresher",
        "action": "hide",
    }

    update_response = client.put(
        f"/forms/{form_id}/rules/{rule_id}",
        headers=auth_headers,
        json=updated_payload,
    )

    assert update_response.status_code == 200, update_response.text
    assert update_response.json()["action"] == "hide"
    assert update_response.json()["operator"] == "not_equals"

    # Delete rule.
    delete_response = client.delete(
        f"/forms/{form_id}/rules/{rule_id}",
        headers=auth_headers,
    )

    assert delete_response.status_code == 204, delete_response.text

    # Confirm deletion.
    final_response = client.get(
        f"/forms/{form_id}/rules",
        headers=auth_headers,
    )

    assert final_response.status_code == 200
    assert len(final_response.json()) == 0


def test_rule_rejects_same_trigger_and_target(client, auth_headers):
    form_response = client.post(
        "/forms",
        headers=auth_headers,
        json={"title": "Invalid Rule Test"},
    )

    form_id = form_response.json()["id"]

    field_response = client.post(
        f"/forms/{form_id}/fields",
        headers=auth_headers,
        json={
            "label": "Experience",
            "field_type": "text",
        },
    )

    field_id = field_response.json()["id"]

    response = client.post(
        f"/forms/{form_id}/rules",
        headers=auth_headers,
        json={
            "trigger_field_id": field_id,
            "operator": "equals",
            "comparison_value": "fresher",
            "target_field_id": field_id,
            "action": "show",
        },
    )

    assert response.status_code == 422


def test_rule_rejects_non_numeric_comparison(client, auth_headers):
    form_response = client.post(
        "/forms",
        headers=auth_headers,
        json={"title": "Numeric Rule Test"},
    )

    form_id = form_response.json()["id"]

    first_field = client.post(
        f"/forms/{form_id}/fields",
        headers=auth_headers,
        json={"label": "Experience", "field_type": "number"},
    )

    second_field = client.post(
        f"/forms/{form_id}/fields",
        headers=auth_headers,
        json={"label": "Years", "field_type": "number"},
    )

    response = client.post(
        f"/forms/{form_id}/rules",
        headers=auth_headers,
        json={
            "trigger_field_id": first_field.json()["id"],
            "operator": "greater_than",
            "comparison_value": "not-a-number",
            "target_field_id": second_field.json()["id"],
            "action": "show",
        },
    )

    assert response.status_code == 422



def test_is_empty_operator():
    assert evaluate_condition(None, "is_empty", "") is True
    assert evaluate_condition("", "is_empty", "") is True
    assert evaluate_condition("   ", "is_empty", "") is True
    assert evaluate_condition([], "is_empty", "") is True
    assert evaluate_condition("Python", "is_empty", "") is False


def test_require_rule():
    trigger = uuid4()
    target = uuid4()
    rule = make_rule(trigger, target, "equals", "experienced", "require")

    result = evaluate_field_states(
        {trigger, target},
        [rule],
        {trigger: "experienced"},
    )

    assert result[target]["required"] is True


def test_require_rule_does_not_match():
    trigger = uuid4()
    target = uuid4()
    rule = make_rule(trigger, target, "equals", "experienced", "require")

    result = evaluate_field_states(
        {trigger, target},
        [rule],
        {trigger: "fresher"},
    )

    assert result[target]["required"] is False
