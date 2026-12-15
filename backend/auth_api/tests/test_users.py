import os
import shutil
import tempfile
import time
from pathlib import Path

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

# The app reads its settings at import time, so point it at a throwaway database first.
TEST_DIR = tempfile.mkdtemp(prefix="medical_backend_test_")
TEST_SECRET = "0123456789abcdef" * 4
WRONG_SECRET = "fedcba9876543210" * 4
os.environ["DATABASE_URL"] = f"sqlite:///{Path(TEST_DIR, 'test.db').as_posix()}"
os.environ["JWT_SECRET_KEY"] = TEST_SECRET
os.environ["BCRYPT_ROUNDS"] = "4"

from app.db.database import engine  # noqa: E402
from app.main import app  # noqa: E402

REGISTER_URL = "/api/v1/auth/register"
LOGIN_URL = "/api/v1/auth/login"
ME_URL = "/api/v1/auth/me"
USERS_ME_URL = "/api/v1/users/me"

VALID_USER = {
    "fullName": "Mohamed Fathy",
    "email": "mohamed@example.com",
    "password": "StrongPassword123",
}

EMAIL_EXISTS = {
    "httpStatusCode": 409,
    "errorType": "EMAIL_EXISTS",
    "errorMessage": "An account with this email already exists.",
    "fallbackInstruction": "Try logging in or use a different email address.",
}
SESSION_EXPIRED = {
    "httpStatusCode": 401,
    "errorType": "SESSION_EXPIRED",
    "errorMessage": "Your session is missing, invalid, or expired.",
    "fallbackInstruction": "Log in again to get a new access token.",
}

NOW = int(time.time())
VALID_CLAIMS = {
    "sub": "1",
    "email": VALID_USER["email"],
    "iat": NOW,
    "exp": NOW + 3600,
}


@pytest.fixture(scope="session", autouse=True)
def test_database():
    yield
    engine.dispose()
    shutil.rmtree(TEST_DIR, ignore_errors=True)


@pytest.fixture()
def client():
    with TestClient(app) as test_client:
        with engine.begin() as connection:
            connection.execute(text("DELETE FROM users"))
        yield test_client


def register(client, **overrides):
    return client.post(REGISTER_URL, json={**VALID_USER, **overrides})


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def db_rows(query):
    with engine.connect() as connection:
        return [dict(row) for row in connection.execute(text(query)).mappings()]


def sign(overrides, secret=TEST_SECRET, algorithm="HS256"):
    # A claim set to None is left out of the token entirely.
    claims = {key: value for key, value in {**VALID_CLAIMS, **overrides}.items() if value is not None}
    return jwt.encode(claims, secret, algorithm=algorithm)


def test_update_full_name_only(client):
    token = register(client).json()["accessToken"]
    original = client.get(ME_URL, headers=bearer(token)).json()

    response = client.patch(USERS_ME_URL, json={"fullName": "  New Name  "}, headers=bearer(token))

    assert response.status_code == 200
    body = response.json()
    assert "passwordHash" not in response.text
    assert body == {**original, "fullName": "New Name"}
    assert db_rows("SELECT fullName, email FROM users") == [
        {"fullName": "New Name", "email": "mohamed@example.com"}
    ]
    assert client.get(ME_URL, headers=bearer(token)).json() == body


def test_update_email_only_normalizes_and_keeps_session(client):
    token = register(client).json()["accessToken"]
    original = client.get(ME_URL, headers=bearer(token)).json()

    response = client.patch(
        USERS_ME_URL, json={"email": "  New@Example.COM "}, headers=bearer(token)
    )

    assert response.status_code == 200
    body = response.json()
    assert "passwordHash" not in response.text
    assert body == {**original, "email": "new@example.com"}
    assert db_rows("SELECT fullName, email FROM users") == [
        {"fullName": "Mohamed Fathy", "email": "new@example.com"}
    ]
    assert client.get(ME_URL, headers=bearer(token)).json() == body
    assert (
        client.post(
            LOGIN_URL, json={"email": "new@example.com", "password": VALID_USER["password"]}
        ).status_code
        == 200
    )


def test_update_both_fields(client):
    token = register(client).json()["accessToken"]

    response = client.patch(
        USERS_ME_URL,
        json={"fullName": "  Mohamed Ali  ", "email": "  Ali@Example.com "},
        headers=bearer(token),
    )

    assert response.status_code == 200
    body = response.json()
    assert "passwordHash" not in response.text
    assert body["fullName"] == "Mohamed Ali"
    assert body["email"] == "ali@example.com"
    assert db_rows("SELECT fullName, email FROM users") == [
        {"fullName": "Mohamed Ali", "email": "ali@example.com"}
    ]
    assert client.get(ME_URL, headers=bearer(token)).json() == body


def test_update_with_own_email_different_case_succeeds(client):
    token = register(client).json()["accessToken"]

    response = client.patch(
        USERS_ME_URL, json={"email": "  Mohamed@EXAMPLE.com "}, headers=bearer(token)
    )

    assert response.status_code == 200
    assert response.json()["email"] == "mohamed@example.com"
    assert len(db_rows("SELECT userId FROM users")) == 1


def test_update_rejects_email_of_another_user(client):
    first_token = register(client).json()["accessToken"]
    assert register(client, email="other@example.com").status_code == 201

    response = client.patch(
        USERS_ME_URL, json={"email": " Other@Example.com "}, headers=bearer(first_token)
    )

    assert response.status_code == 409
    assert response.json() == EMAIL_EXISTS
    assert db_rows("SELECT email FROM users ORDER BY userId") == [
        {"email": "mohamed@example.com"},
        {"email": "other@example.com"},
    ]


def test_update_treats_unique_constraint_race_as_conflict(client, monkeypatch):
    first_token = register(client).json()["accessToken"]
    assert register(client, email="other@example.com").status_code == 201
    monkeypatch.setattr("app.routers.users.checkEmailExists", lambda db, email: False)

    response = client.patch(
        USERS_ME_URL, json={"email": "other@example.com"}, headers=bearer(first_token)
    )

    assert response.status_code == 409
    assert response.json() == EMAIL_EXISTS
    assert (
        client.patch(USERS_ME_URL, json={"fullName": "New Name"}, headers=bearer(first_token))
        .status_code
        == 200
    )


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": "Bearer not-a-jwt"},
        {"Authorization": f"Bearer {sign({}, secret=WRONG_SECRET)}"},
        {"Authorization": f"Bearer {sign({'iat': NOW - 7200, 'exp': NOW - 3600})}"},
        {"Authorization": f"Bearer {sign({'sub': None})}"},
    ],
    ids=["missing token", "invalid token", "wrong secret", "expired token", "missing sub"],
)
def test_update_rejects_bad_tokens(client, headers):
    assert register(client).status_code == 201

    response = client.patch(USERS_ME_URL, json={"fullName": "New Name"}, headers=headers)

    assert response.status_code == 401
    assert response.json() == SESSION_EXPIRED
    assert db_rows("SELECT fullName FROM users") == [{"fullName": "Mohamed Fathy"}]


@pytest.mark.parametrize(
    "payload",
    [{}, {"fullName": None}, {"email": None}, {"fullName": None, "email": None}],
    ids=["empty body", "null fullName", "null email", "both null"],
)
def test_update_rejects_empty_payload(client, payload):
    token = register(client).json()["accessToken"]

    response = client.patch(USERS_ME_URL, json=payload, headers=bearer(token))

    assert response.status_code == 422
    body = response.json()
    assert body["errorType"] == "VALIDATION_ERROR"
    assert body["errorMessage"].startswith("request body:")
    assert db_rows("SELECT fullName, email FROM users") == [
        {"fullName": "Mohamed Fathy", "email": "mohamed@example.com"}
    ]


@pytest.mark.parametrize(
    ("payload", "field"),
    [
        ({"fullName": "   "}, "fullName"),
        ({"fullName": "M"}, "fullName"),
        ({"fullName": "M" * 121}, "fullName"),
        ({"email": "not-an-email"}, "email"),
        ({"email": "mohamed@localhost"}, "email"),
    ],
    ids=[
        "blank fullName",
        "fullName too short",
        "fullName too long",
        "email without @",
        "email without domain",
    ],
)
def test_update_rejects_invalid_fields(client, payload, field):
    token = register(client).json()["accessToken"]

    response = client.patch(USERS_ME_URL, json=payload, headers=bearer(token))

    assert response.status_code == 422
    body = response.json()
    assert body["errorType"] == "VALIDATION_ERROR"
    assert body["errorMessage"].startswith(f"{field}:")
    assert db_rows("SELECT fullName, email FROM users") == [
        {"fullName": "Mohamed Fathy", "email": "mohamed@example.com"}
    ]


@pytest.mark.parametrize(
    "extra",
    [
        {"password": "NewPassword123"},
        {"passwordHash": "$2b$12$notarealhash"},
        {"userId": 99},
        {"createdAt": "2026-01-01T00:00:00Z"},
    ],
    ids=["password", "passwordHash", "userId", "createdAt"],
)
def test_update_rejects_extra_fields(client, extra):
    token = register(client).json()["accessToken"]
    original = db_rows("SELECT fullName, email, passwordHash FROM users")

    response = client.patch(
        USERS_ME_URL, json={"fullName": "New Name", **extra}, headers=bearer(token)
    )

    assert response.status_code == 422
    body = response.json()
    field = next(iter(extra))
    assert body["errorType"] == "VALIDATION_ERROR"
    assert body["errorMessage"].startswith(f"{field}:")
    assert db_rows("SELECT fullName, email, passwordHash FROM users") == original
