def create_test_form(client, auth_headers):
    return client.post(
        "/forms",
        headers=auth_headers,
        json={"title": "Field Management Test"},
    ).json()


def create_test_field(client, auth_headers, form_id, label):
    return client.post(
        f"/forms/{form_id}/fields",
        headers=auth_headers,
        json={
            "label": label,
            "field_type": "text",
            "is_required": False,
        },
    )


def test_list_fields(client, auth_headers):
    form = create_test_form(client, auth_headers)

    create_test_field(client, auth_headers, form["id"], "Name")
    create_test_field(client, auth_headers, form["id"], "Email")

    response = client.get(
        f"/forms/{form['id']}/fields",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 2
    assert response.json()[0]["label"] == "Name"
    assert response.json()[1]["label"] == "Email"


def test_delete_field(client, auth_headers):
    form = create_test_form(client, auth_headers)

    field = create_test_field(
        client, auth_headers, form["id"], "Name"
    ).json()

    response = client.delete(
        f"/fields/{field['id']}",
        headers=auth_headers,
    )

    assert response.status_code == 204

    listing = client.get(
        f"/forms/{form['id']}/fields",
        headers=auth_headers,
    )

    assert listing.status_code == 200
    assert listing.json() == []


def test_delete_nonexistent_field(client, auth_headers):
    import uuid

    response = client.delete(
        f"/fields/{uuid.uuid4()}",
        headers=auth_headers,
    )

    assert response.status_code == 404


def test_reorder_fields(client, auth_headers):
    form = create_test_form(client, auth_headers)

    first = create_test_field(
        client, auth_headers, form["id"], "First"
    ).json()

    second = create_test_field(
        client, auth_headers, form["id"], "Second"
    ).json()

    response = client.patch(
        f"/forms/{form['id']}/reorder-fields",
        headers=auth_headers,
        json={"field_ids": [second["id"], first["id"]]},
    )

    assert response.status_code == 200
    assert response.json()[0]["id"] == second["id"]
    assert response.json()[1]["id"] == first["id"]


def test_reorder_fields_rejects_missing_field(client, auth_headers):
    form = create_test_form(client, auth_headers)

    first = create_test_field(
        client, auth_headers, form["id"], "First"
    ).json()

    create_test_field(
        client, auth_headers, form["id"], "Second"
    )

    response = client.patch(
        f"/forms/{form['id']}/reorder-fields",
        headers=auth_headers,
        json={"field_ids": [first["id"]]},
    )

    assert response.status_code == 404
