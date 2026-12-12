import pytest


def create_public_form(client, auth_headers, field_payload):
    form_response = client.post(
        "/forms",
        headers=auth_headers,
        json={"title": "Field Validation Test"},
    )
    assert form_response.status_code == 201, form_response.text

    form_id = form_response.json()["id"]

    field_response = client.post(
        f"/forms/{form_id}/fields",
        headers=auth_headers,
        json=field_payload,
    )
    assert field_response.status_code == 201, field_response.text

    field_id = field_response.json()["id"]

    publish_response = client.post(
        f"/forms/{form_id}/publish",
        headers=auth_headers,
    )
    assert publish_response.status_code == 200, publish_response.text

    share_response = client.post(
        f"/forms/{form_id}/share-links",
        headers=auth_headers,
        json={},
    )
    assert share_response.status_code == 201, share_response.text

    return share_response.json()["slug"], field_id


@pytest.mark.parametrize(
    "field_payload,invalid_answer",
    [
        (
            {
                "label": "Email",
                "field_type": "email",
                "is_required": False,
            },
            "not-an-email",
        ),
        (
            {
                "label": "Website",
                "field_type": "url",
                "is_required": False,
            },
            "not-a-url",
        ),
        (
            {
                "label": "Phone",
                "field_type": "phone",
                "is_required": False,
                "validation_config": {
                    "min_length": 10,
                    "max_length": 15,
                },
            },
            "abc123",
        ),
        (
            {
                "label": "Date",
                "field_type": "date",
                "is_required": False,
            },
            "2026-02-30",
        ),
        (
            {
                "label": "Experience",
                "field_type": "number",
                "is_required": False,
                "validation_config": {
                    "minimum": 0,
                    "maximum": 10,
                },
            },
            11,
        ),
        (
            {
                "label": "Skills",
                "field_type": "checkbox",
                "is_required": False,
                "options": [
                    {
                        "option_label": "Python",
                        "option_value": "python",
                    },
                    {
                        "option_label": "Linux",
                        "option_value": "linux",
                    },
                ],
                "validation_config": {
                    "min_selections": 1,
                    "max_selections": 2,
                },
            },
            ["unknown"],
        ),
    ],
)
def test_invalid_field_answers_rejected(
    client,
    auth_headers,
    field_payload,
    invalid_answer,
):
    slug, field_id = create_public_form(
        client,
        auth_headers,
        field_payload,
    )

    response = client.post(
        f"/public/forms/{slug}/submissions",
        json={
            "answers": {
                field_id: invalid_answer,
            },
        },
    )

    assert response.status_code == 422, response.text


def test_number_within_range_accepted(client, auth_headers):
    slug, field_id = create_public_form(
        client,
        auth_headers,
        {
            "label": "Experience",
            "field_type": "number",
            "is_required": False,
            "validation_config": {
                "minimum": 0,
                "maximum": 10,
            },
        },
    )

    response = client.post(
        f"/public/forms/{slug}/submissions",
        json={
            "answers": {
                field_id: 5,
            },
        },
    )

    assert response.status_code == 201, response.text


def test_checkbox_valid_selection_accepted(client, auth_headers):
    slug, field_id = create_public_form(
        client,
        auth_headers,
        {
            "label": "Skills",
            "field_type": "checkbox",
            "is_required": False,
            "options": [
                {
                    "option_label": "Python",
                    "option_value": "python",
                },
                {
                    "option_label": "Linux",
                    "option_value": "linux",
                },
            ],
            "validation_config": {
                "min_selections": 1,
                "max_selections": 2,
            },
        },
    )

    response = client.post(
        f"/public/forms/{slug}/submissions",
        json={
            "answers": {
                field_id: ["python", "linux"],
            },
        },
    )

    assert response.status_code == 201, response.text
