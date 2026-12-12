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
