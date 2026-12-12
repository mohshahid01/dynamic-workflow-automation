def create_second_user(client):
    signup = client.post(
        "/auth/signup",
        json={
            "full_name": "Another User",
            "email": "another.user@example.com",
            "password": "AnotherPassword@123",
        },
    )
    assert signup.status_code == 201, signup.text

    signin = client.post(
        "/auth/signin",
        json={
            "email": "another.user@example.com",
            "password": "AnotherPassword@123",
        },
    )
    assert signin.status_code == 200, signin.text

    token = signin.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def create_owned_form(client, auth_headers):
    response = client.post(
        "/forms",
        headers=auth_headers,
        json={"title": "Private Security Test Form"},
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_forms_require_authentication(client):
    response = client.get("/forms")
    assert response.status_code == 401


def test_invalid_token_rejected(client):
    response = client.get(
        "/auth/me",
        headers={"Authorization": "Bearer invalid.token.value"},
    )
    assert response.status_code == 401


def test_other_user_cannot_view_form(client, auth_headers):
    form_id = create_owned_form(client, auth_headers)
    other_headers = create_second_user(client)

    response = client.get(
        f"/forms/{form_id}",
        headers=other_headers,
    )

    assert response.status_code == 404


def test_other_user_cannot_list_form_submissions(
    client,
    auth_headers,
):
    form_id = create_owned_form(client, auth_headers)
    other_headers = create_second_user(client)

    response = client.get(
        f"/forms/{form_id}/submissions",
        headers=other_headers,
    )

    assert response.status_code == 404


def test_other_user_cannot_access_form_rules(
    client,
    auth_headers,
):
    form_id = create_owned_form(client, auth_headers)
    other_headers = create_second_user(client)

    response = client.get(
        f"/forms/{form_id}/rules",
        headers=other_headers,
    )

    assert response.status_code == 404
