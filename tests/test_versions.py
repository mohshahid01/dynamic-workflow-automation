def test_version_history_and_draft_cloning(client, auth_headers):
    # Create a form.
    form_response = client.post(
        "/forms",
        headers=auth_headers,
        json={"title": "Version Management Test"},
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

    # Create choice field with options.
    target_response = client.post(
        f"/forms/{form_id}/fields",
        headers=auth_headers,
        json={
            "label": "Preferred Technology",
            "field_type": "select",
            "is_required": False,
            "options": [
                {"option_label": "Python", "option_value": "python"},
                {"option_label": "Linux", "option_value": "linux"},
            ],
        },
    )
    assert target_response.status_code == 201, target_response.text
    target_id = target_response.json()["id"]

    # Create conditional rule.
    rule_response = client.post(
        f"/forms/{form_id}/rules",
        headers=auth_headers,
        json={
            "trigger_field_id": trigger_id,
            "operator": "equals",
            "comparison_value": "experienced",
            "target_field_id": target_id,
            "action": "show",
        },
    )
    assert rule_response.status_code == 201, rule_response.text

    # Publish version 1.
    publish_response = client.post(
        f"/forms/{form_id}/publish",
        headers=auth_headers,
    )
    assert publish_response.status_code == 200, publish_response.text
    assert publish_response.json()["version_number"] == 1

    # Verify version history before creating a draft.
    history_response = client.get(
        f"/forms/{form_id}/versions",
        headers=auth_headers,
    )
    assert history_response.status_code == 200
    assert len(history_response.json()) == 1

    # Create version 2 draft.
    draft_response = client.post(
        f"/forms/{form_id}/create-draft",
        headers=auth_headers,
    )
    assert draft_response.status_code == 201, draft_response.text
    assert draft_response.json()["version_number"] == 2
    assert draft_response.json()["is_active"] is True
    assert draft_response.json()["published_at"] is None

    # Verify form returned to draft status.
    form_detail = client.get(
        f"/forms/{form_id}",
        headers=auth_headers,
    )
    assert form_detail.status_code == 200
    assert form_detail.json()["status"] == "draft"

    # Verify cloned fields.
    fields_response = client.get(
        f"/forms/{form_id}/fields",
        headers=auth_headers,
    )
    assert fields_response.status_code == 200

    fields = fields_response.json()
    assert len(fields) == 2

    fields_by_label = {field["label"]: field for field in fields}

    new_trigger = fields_by_label["Experience Level"]
    new_target = fields_by_label["Preferred Technology"]

    # Cloned fields must have new IDs.
    assert new_trigger["id"] != trigger_id
    assert new_target["id"] != target_id

    # Verify choice options were cloned.
    option_values = {
        option["option_value"] for option in new_target["options"]
    }
    assert option_values == {"python", "linux"}

    # Verify conditional rule was cloned with new field IDs.
    rules_response = client.get(
        f"/forms/{form_id}/rules",
        headers=auth_headers,
    )
    assert rules_response.status_code == 200

    rules = rules_response.json()
    assert len(rules) == 1

    cloned_rule = rules[0]
    assert cloned_rule["trigger_field_id"] == new_trigger["id"]
    assert cloned_rule["target_field_id"] == new_target["id"]
    assert cloned_rule["action"] == "show"

    # Verify both versions remain in history.
    final_history = client.get(
        f"/forms/{form_id}/versions",
        headers=auth_headers,
    )
    assert final_history.status_code == 200

    versions = final_history.json()
    assert len(versions) == 2
    assert [version["version_number"] for version in versions] == [2, 1]

    # Original version remains published and inactive.
    original_version = versions[1]
    assert original_version["published_at"] is not None
    assert original_version["is_active"] is False


def test_create_draft_rejected_for_unpublished_form(client, auth_headers):
    form_response = client.post(
        "/forms",
        headers=auth_headers,
        json={"title": "Unpublished Form"},
    )
    assert form_response.status_code == 201

    form_id = form_response.json()["id"]

    response = client.post(
        f"/forms/{form_id}/create-draft",
        headers=auth_headers,
    )

    assert response.status_code == 409


def test_version_history_not_found_for_unknown_form(client, auth_headers):
    import uuid

    response = client.get(
        f"/forms/{uuid.uuid4()}/versions",
        headers=auth_headers,
    )

    assert response.status_code == 404
