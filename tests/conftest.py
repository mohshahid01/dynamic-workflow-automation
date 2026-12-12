import importlib
import pkgutil

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.connection import Base, get_db
import app.models


# Import every model so SQLAlchemy registers all tables and relationships.
for module in pkgutil.iter_modules(app.models.__path__):
    importlib.import_module(f"app.models.{module.name}")


@pytest.fixture(scope="session")
def test_engine():
    test_url = make_url(settings.DATABASE_URL).set(
        database="dynamic_workflow_test"
    )

    if test_url.database != "dynamic_workflow_test":
        raise RuntimeError("Refusing to run tests against a non-test database")

    engine = create_engine(test_url, pool_pre_ping=True)

    with engine.connect() as connection:
        database_name = connection.exec_driver_sql(
            "SELECT current_database()"
        ).scalar()

    if database_name != "dynamic_workflow_test":
        engine.dispose()
        raise RuntimeError("Connected to the wrong database")

    yield engine

    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def db_session(test_engine):
    # Every test starts with a clean schema in the isolated test database.
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    with Session(test_engine) as session:
        yield session


@pytest.fixture
def client(db_session, monkeypatch):
    def override_get_db():
        yield db_session

    from app.main import app
    from app import main as main_module

    # Prevent application startup from checking the development database.
    monkeypatch.setattr(
        main_module,
        "check_database_connection",
        lambda: True,
    )

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def auth_headers(client):
    signup = client.post(
        "/auth/signup",
        json={
            "full_name": "Test User",
            "email": "test.user@example.com",
            "password": "TestPassword@123",
        },
    )
    assert signup.status_code == 201, signup.text

    signin = client.post(
        "/auth/signin",
        json={
            "email": "test.user@example.com",
            "password": "TestPassword@123",
        },
    )
    assert signin.status_code == 200, signin.text

    token = signin.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def published_form(client, auth_headers):
    form_response = client.post(
        "/forms",
        headers=auth_headers,
        json={
            "title": "Automated Test Form",
            "description": "Form created by pytest.",
        },
    )
    assert form_response.status_code == 201, form_response.text

    form_id = form_response.json()["id"]

    field_response = client.post(
        f"/forms/{form_id}/fields",
        headers=auth_headers,
        json={
            "label": "Candidate Name",
            "field_type": "text",
            "is_required": True,
        },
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

    return {
        "form_id": form_id,
        "field_id": field_id,
        "slug": share_response.json()["slug"],
    }
