def test_create_form(client, auth_headers):
    response = client.post(
        "/forms",
        headers=auth_headers,
        json={
            "title": "Cybersecurity Application",
            "description": "Test application form.",
        },
    )

    assert response.status_code == 201
    assert response.json()["title"] == "Cybersecurity Application"
    assert response.json()["status"] == "draft"


def test_list_forms(client, auth_headers):
    client.post(
        "/forms",
        headers=auth_headers,
        json={"title": "First Form"},
    )

    response = client.get("/forms", headers=auth_headers)

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["title"] == "First Form"


def test_create_choice_field(client, auth_headers):
    form = client.post(
        "/forms",
        headers=auth_headers,
        json={"title": "Choice Field Test"},
    ).json()

    response = client.post(
        f"/forms/{form['id']}/fields",
        headers=auth_headers,
        json={
            "label": "Experience",
            "field_type": "select",
            "is_required": True,
            "options": [
                {"option_label": "Fresher", "option_value": "fresher"},
                {
                    "option_label": "Experienced",
                    "option_value": "experienced",
                },
            ],
        },
    )

    assert response.status_code == 201
    assert response.json()["field_type"] == "select"
    assert len(response.json()["options"]) == 2


def test_choice_field_requires_options(client, auth_headers):
    form = client.post(
        "/forms",
        headers=auth_headers,
        json={"title": "Invalid Choice Test"},
    ).json()

    response = client.post(
        f"/forms/{form['id']}/fields",
        headers=auth_headers,
        json={
            "label": "Experience",
            "field_type": "select",
        },
    )

    assert response.status_code == 422


def test_publish_form(client, auth_headers):
    form = client.post(
        "/forms",
        headers=auth_headers,
        json={"title": "Publish Test Form"},
    ).json()

    field_response = client.post(
        f"/forms/{form['id']}/fields",
        headers=auth_headers,
        json={
            "label": "Candidate Name",
            "field_type": "text",
            "is_required": True,
        },
    )
    assert field_response.status_code == 201, field_response.text

    response = client.post(
        f"/forms/{form['id']}/publish",
        headers=auth_headers,
    )

    assert response.status_code == 200, response.text
    assert response.json()["published_at"] is not None
    assert response.json()["version_number"] == 1


def test_retrieve_form(client, auth_headers):
    form = client.post(
        "/forms",
        headers=auth_headers,
        json={"title": "Retrieve Test"},
    ).json()

    response = client.get(
        f"/forms/{form['id']}",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["id"] == form["id"]
    assert response.json()["title"] == "Retrieve Test"


def test_retrieve_nonexistent_form(client, auth_headers):
    import uuid

    response = client.get(
        f"/forms/{uuid.uuid4()}",
        headers=auth_headers,
    )

    assert response.status_code == 404


def test_update_draft_form(client, auth_headers):
    form = client.post(
        "/forms",
        headers=auth_headers,
        json={
            "title": "Original Title",
            "description": "Original description",
        },
    ).json()

    response = client.put(
        f"/forms/{form['id']}",
        headers=auth_headers,
        json={
            "title": "Updated Title",
            "description": "Updated description",
        },
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Updated Title"
    assert response.json()["description"] == "Updated description"


def test_archive_form(client, auth_headers):
    form = client.post(
        "/forms",
        headers=auth_headers,
        json={"title": "Archive Test"},
    ).json()

    response = client.patch(
        f"/forms/{form['id']}/archive",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "archived"


def test_archive_form_twice(client, auth_headers):
    form = client.post(
        "/forms",
        headers=auth_headers,
        json={"title": "Double Archive Test"},
    ).json()

    first_response = client.patch(
        f"/forms/{form['id']}/archive",
        headers=auth_headers,
    )
    assert first_response.status_code == 200

    second_response = client.patch(
        f"/forms/{form['id']}/archive",
        headers=auth_headers,
    )

    assert second_response.status_code == 409


def test_update_published_form_rejected(client, auth_headers):
    form = client.post(
        "/forms",
        headers=auth_headers,
        json={"title": "Published Form Test"},
    ).json()

    field_response = client.post(
        f"/forms/{form['id']}/fields",
        headers=auth_headers,
        json={
            "label": "Candidate Name",
            "field_type": "text",
            "is_required": True,
        },
    )
    assert field_response.status_code == 201

    publish_response = client.post(
        f"/forms/{form['id']}/publish",
        headers=auth_headers,
    )
    assert publish_response.status_code == 200

    update_response = client.put(
        f"/forms/{form['id']}",
        headers=auth_headers,
        json={"title": "Changed Published Form"},
    )

    assert update_response.status_code == 409
