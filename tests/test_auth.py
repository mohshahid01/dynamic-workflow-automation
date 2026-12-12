def test_signup_success(client):
    response = client.post(
        "/auth/signup",
        json={
            "full_name": "Alice Test",
            "email": "alice@example.com",
            "password": "StrongPassword@123",
        },
    )

    assert response.status_code == 201
    assert response.json()["email"] == "alice@example.com"
    assert "password_hash" not in response.json()


def test_duplicate_signup_rejected(client):
    payload = {
        "full_name": "Alice Test",
        "email": "alice@example.com",
        "password": "StrongPassword@123",
    }

    first = client.post("/auth/signup", json=payload)
    second = client.post("/auth/signup", json=payload)

    assert first.status_code == 201
    assert second.status_code == 409


def test_signup_rejects_invalid_email(client):
    response = client.post(
        "/auth/signup",
        json={
            "full_name": "Invalid Email",
            "email": "not-an-email",
            "password": "StrongPassword@123",
        },
    )

    assert response.status_code == 422


def test_signin_success(client):
    client.post(
        "/auth/signup",
        json={
            "full_name": "Login User",
            "email": "login@example.com",
            "password": "StrongPassword@123",
        },
    )

    response = client.post(
        "/auth/signin",
        json={
            "email": "login@example.com",
            "password": "StrongPassword@123",
        },
    )

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


def test_signin_rejects_wrong_password(client):
    client.post(
        "/auth/signup",
        json={
            "full_name": "Login User",
            "email": "login@example.com",
            "password": "StrongPassword@123",
        },
    )

    response = client.post(
        "/auth/signin",
        json={
            "email": "login@example.com",
            "password": "WrongPassword@123",
        },
    )

    assert response.status_code == 401


def test_me_requires_authentication(client):
    response = client.get("/auth/me")

    assert response.status_code == 401
