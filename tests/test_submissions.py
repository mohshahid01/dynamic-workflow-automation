def test_public_form_retrieval(client, published_form):
    response = client.get(
        f"/public/forms/{published_form['slug']}"
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Automated Test Form"
    assert len(response.json()["fields"]) == 1


def test_valid_public_submission(client, published_form):
    response = client.post(
        f"/public/forms/{published_form['slug']}/submissions",
        json={
            "answers": {
                published_form["field_id"]: "Test Candidate"
            },
            "completion_time_seconds": 30,
        },
    )

    assert response.status_code == 201
    assert response.json()["response_id"]
    assert response.json()["message"] == "Submission received successfully"


def test_required_field_validation(client, published_form):
    response = client.post(
        f"/public/forms/{published_form['slug']}/submissions",
        json={"answers": {}},
    )

    assert response.status_code == 422


def test_unknown_field_rejected(client, published_form):
    response = client.post(
        f"/public/forms/{published_form['slug']}/submissions",
        json={
            "answers": {
                "00000000-0000-0000-0000-000000000001": "Unknown Field"
            }
        },
    )

    assert response.status_code == 422


def test_invalid_public_slug(client):
    response = client.get("/public/forms/invalid-test-slug")

    assert response.status_code == 404


def test_owner_can_list_submissions(client, auth_headers, published_form):
    client.post(
        f"/public/forms/{published_form['slug']}/submissions",
        json={
            "answers": {
                published_form["field_id"]: "Submission Test"
            }
        },
    )

    response = client.get(
        f"/forms/{published_form['form_id']}/submissions",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["answers"][0]["value"] == "Submission Test"


def test_public_form_returns_published_conditional_rules(client, auth_headers):
    # Create a draft form.
    form_response = client.post(
        "/forms",
        headers=auth_headers,
        json={"title": "Public Conditional Rules Test"},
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

    # Add a conditional rule.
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
    expected_rule = rule_response.json()

    # Publish the form.
    publish_response = client.post(
        f"/forms/{form_id}/publish",
        headers=auth_headers,
    )
    assert publish_response.status_code == 200, publish_response.text

    # Create a public share link.
    share_response = client.post(
        f"/forms/{form_id}/share-links",
        headers=auth_headers,
        json={},
    )
    assert share_response.status_code == 201, share_response.text
    slug = share_response.json()["slug"]

    # Retrieve the public form.
    public_response = client.get(f"/public/forms/{slug}")

    assert public_response.status_code == 200, public_response.text

    public_data = public_response.json()
    assert len(public_data["rules"]) == 1

    returned_rule = public_data["rules"][0]
    assert returned_rule["id"] == expected_rule["id"]
    assert returned_rule["trigger_field_id"] == trigger_id
    assert returned_rule["target_field_id"] == target_id
    assert returned_rule["operator"] == "equals"
    assert returned_rule["comparison_value"] == "experienced"
    assert returned_rule["action"] == "show"
