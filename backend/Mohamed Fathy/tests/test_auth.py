import os
import shutil
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import bcrypt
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

VALID_USER = {
    "fullName": "Mohamed Fathy",
    "email": "mohamed@example.com",
    "password": "StrongPassword123",
}

ERROR_KEYS = {"httpStatusCode", "errorType", "errorMessage", "fallbackInstruction"}
EMAIL_EXISTS = {
    "httpStatusCode": 409,
    "errorType": "EMAIL_EXISTS",
    "errorMessage": "An account with this email already exists.",
    "fallbackInstruction": "Try logging in or use a different email address.",
}
INVALID_CREDENTIALS = {
    "httpStatusCode": 401,
    "errorType": "INVALID_CREDENTIALS",
    "errorMessage": "Incorrect email or password.",
    "fallbackInstruction": "Check your email and password, then try again.",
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


def login(client, **overrides):
    payload = {"email": VALID_USER["email"], "password": VALID_USER["password"]}
    return client.post(LOGIN_URL, json={**payload, **overrides})


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def db_rows(query):
    with engine.connect() as connection:
        return [dict(row) for row in connection.execute(text(query)).mappings()]


def sign(overrides, secret=TEST_SECRET, algorithm="HS256"):
    # A claim set to None is left out of the token entirely.
    claims = {key: value for key, value in {**VALID_CLAIMS, **overrides}.items() if value is not None}
    return jwt.encode(claims, secret, algorithm=algorithm)


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "first-aid-backend"}


def test_suite_runs_on_temp_database():
    assert Path(engine.url.database).parent == Path(TEST_DIR)


def test_register_creates_user_with_bcrypt_hash_and_jwt(client):
    response = register(client)

    assert response.status_code == 201
    body = response.json()
    assert set(body) == {"accessToken", "tokenType", "user"}
    assert body["tokenType"] == "bearer"
    assert "passwordHash" not in response.text

    rows = db_rows("SELECT * FROM users")
    assert len(rows) == 1
    stored_hash = rows[0]["passwordHash"]
    assert stored_hash.startswith("$2b$")
    assert bcrypt.checkpw(VALID_USER["password"].encode(), stored_hash.encode())

    created_at = datetime.fromisoformat(body["user"]["createdAt"])
    assert created_at.utcoffset() == timedelta(0)
    assert abs(datetime.now(timezone.utc) - created_at) < timedelta(minutes=1)
    assert body["user"] == {
        "userId": rows[0]["userId"],
        "fullName": "Mohamed Fathy",
        "email": "mohamed@example.com",
        "createdAt": body["user"]["createdAt"],
    }

    claims = jwt.decode(body["accessToken"], TEST_SECRET, algorithms=["HS256"])
    assert claims["sub"] == str(rows[0]["userId"])
    assert claims["email"] == "mohamed@example.com"
    assert claims["exp"] > claims["iat"] > 0


def test_register_normalizes_email_and_strips_full_name(client):
    response = register(client, fullName="  Mohamed Fathy  ", email="  Mohamed@Example.COM ")

    assert response.status_code == 201
    assert response.json()["user"]["email"] == "mohamed@example.com"
    assert db_rows("SELECT fullName, email FROM users") == [
        {"fullName": "Mohamed Fathy", "email": "mohamed@example.com"}
    ]


def test_register_stores_a_different_hash_per_user(client):
    register(client, email="one@example.com")
    register(client, email="two@example.com")

    hashes = [row["passwordHash"] for row in db_rows("SELECT passwordHash FROM users")]
    assert hashes[0] != hashes[1]


@pytest.mark.parametrize(
    ("first", "duplicate"),
    [
        ("mohamed@example.com", "mohamed@example.com"),
        ("mohamed@example.com", "Mohamed@Example.com"),
        ("mohamed@example.com", "  Mohamed@EXAMPLE.com "),
        ("user@example.com", "USER@Example.com"),
    ],
    ids=["same email", "different casing", "casing and padding", "spec example"],
)
def test_register_rejects_duplicate_email(client, first, duplicate):
    assert register(client, email=first).status_code == 201

    response = register(client, email=duplicate)

    assert response.status_code == 409
    assert response.json() == EMAIL_EXISTS
    assert len(db_rows("SELECT userId FROM users")) == 1


def test_register_treats_unique_constraint_race_as_conflict(client, monkeypatch):
    assert register(client).status_code == 201
    # Simulate a signup that passed the existence check before the first row was committed.
    monkeypatch.setattr("app.routers.auth.checkEmailExists", lambda db, email: False)

    response = register(client)

    assert response.status_code == 409
    assert response.json() == EMAIL_EXISTS
    assert len(db_rows("SELECT userId FROM users")) == 1
    # The failed insert must not leave the session unusable.
    assert register(client, email="other@example.com").status_code == 201


@pytest.mark.parametrize(
    ("overrides", "field"),
    [
        ({"fullName": "   "}, "fullName"),
        ({"fullName": "M"}, "fullName"),
        ({"fullName": "M" * 121}, "fullName"),
        ({"email": "not-an-email"}, "email"),
        ({"email": "mohamed@localhost"}, "email"),
        ({"password": "short"}, "password"),
        ({"password": "a" * 73}, "password"),
        ({"password": "\u0645" * 37}, "password"),
    ],
    ids=[
        "blank fullName",
        "fullName too short",
        "fullName too long",
        "email without @",
        "email without domain",
        "password too short",
        "password 73 bytes",
        "password 74 multibyte bytes",
    ],
)
def test_register_rejects_invalid_input(client, overrides, field):
    response = register(client, **overrides)

    assert response.status_code == 422
    body = response.json()
    assert set(body) == ERROR_KEYS
    assert body["httpStatusCode"] == 422
    assert body["errorType"] == "VALIDATION_ERROR"
    assert body["errorMessage"].startswith(f"{field}:")
    assert db_rows("SELECT userId FROM users") == []


@pytest.mark.parametrize("missing", ["fullName", "email", "password"])
def test_register_rejects_missing_field(client, missing):
    payload = {key: value for key, value in VALID_USER.items() if key != missing}

    response = client.post(REGISTER_URL, json=payload)

    assert response.status_code == 422
    body = response.json()
    assert body["errorType"] == "VALIDATION_ERROR"
    assert body["errorMessage"] == f"{missing}: Field required"


@pytest.mark.parametrize("content", ["not json", "[1, 2]"], ids=["not json", "json array"])
def test_register_reports_malformed_body_as_validation_error(client, content):
    response = client.post(REGISTER_URL, content=content, headers={"Content-Type": "application/json"})

    assert response.status_code == 422
    body = response.json()
    assert body["errorType"] == "VALIDATION_ERROR"
    assert body["errorMessage"].startswith("request body")


def test_register_accepts_password_at_the_bcrypt_byte_limit(client):
    password = "\u0645" * 36  # exactly 72 UTF-8 bytes

    assert register(client, password=password).status_code == 201
    assert login(client, password=password).status_code == 200


def test_login_returns_working_token(client):
    register(client)

    response = login(client)

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"accessToken", "tokenType", "user"}
    assert body["tokenType"] == "bearer"
    assert "passwordHash" not in response.text

    me = client.get(ME_URL, headers=bearer(body["accessToken"]))
    assert me.status_code == 200
    assert me.json() == body["user"]


def test_login_matches_email_case_insensitively(client):
    register(client)

    assert login(client, email="Mohamed@Example.com").status_code == 200


@pytest.mark.parametrize(
    "overrides",
    [{"password": "WrongPassword123"}, {"email": "unknown@example.com"}],
    ids=["wrong password", "unknown email"],
)
def test_login_rejects_invalid_credentials(client, overrides):
    register(client)

    response = login(client, **overrides)

    assert response.status_code == 401
    assert response.json() == INVALID_CREDENTIALS


def test_me_returns_authenticated_user(client):
    user = register(client).json()["user"]

    response = client.get(ME_URL, headers=bearer(login(client).json()["accessToken"]))

    assert response.status_code == 200
    assert response.json() == user
    assert "passwordHash" not in response.text


@pytest.mark.parametrize(
    "headers",
    [{}, {"Authorization": "Bearer"}, {"Authorization": ""}, {"Authorization": "Basic YWJjOjEyMw=="}],
    ids=["no header", "bearer without token", "empty header", "non-bearer scheme"],
)
def test_me_rejects_missing_or_malformed_authorization_header(client, headers):
    assert register(client).status_code == 201

    response = client.get(ME_URL, headers=headers)

    assert response.status_code == 401
    assert response.json() == SESSION_EXPIRED
    assert response.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.parametrize(
    "token",
    [
        "not-a-jwt",
        sign({}, secret=WRONG_SECRET),
        sign({"iat": NOW - 7200, "exp": NOW - 3600}),
        sign({"exp": None}),
        sign({"sub": None}),
        sign({"sub": "abc"}),
        sign({}, algorithm="HS384"),
        sign({}, secret="", algorithm="none"),
    ],
    ids=[
        "garbage",
        "signed with wrong secret",
        "expired",
        "missing exp",
        "missing sub",
        "sub is not a user id",
        "different algorithm",
        "unsigned",
    ],
)
def test_me_rejects_invalid_tokens(client, token):
    # User 1 exists, so only the token itself can cause the rejection.
    assert register(client).status_code == 201

    response = client.get(ME_URL, headers=bearer(token))

    assert response.status_code == 401
    assert response.json() == SESSION_EXPIRED


def test_me_rejects_token_of_deleted_user(client):
    token = register(client).json()["accessToken"]
    with engine.begin() as connection:
        connection.execute(text("DELETE FROM users"))

    response = client.get(ME_URL, headers=bearer(token))

    assert response.status_code == 401
    assert response.json() == SESSION_EXPIRED


def test_unknown_route_and_wrong_method_use_standard_error_format(client):
    response = client.get("/api/v1/unknown")

    assert response.status_code == 404
    assert response.json() == {
        "httpStatusCode": 404,
        "errorType": "NOT_FOUND",
        "errorMessage": "Not Found",
        "fallbackInstruction": "Check the request and try again.",
    }

    response = client.put(LOGIN_URL)

    assert response.status_code == 405
    assert response.json()["errorType"] == "METHOD_NOT_ALLOWED"
    assert response.headers["allow"] == "POST"


def test_cors_allows_configured_origins_only(client):
    preflight = {
        "Origin": "http://localhost:3000",
        "Access-Control-Request-Method": "POST",
    }

    response = client.options(LOGIN_URL, headers=preflight)

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert "access-control-allow-origin" not in client.get(
        "/health", headers={"Origin": "http://untrusted.example"}
    ).headers


def test_swagger_offers_bearer_auth_for_protected_routes(client):
    assert client.get("/docs").status_code == 200

    spec = client.get("/openapi.json").json()

    assert spec["components"]["securitySchemes"] == {"HTTPBearer": {"type": "http", "scheme": "bearer"}}
    assert spec["paths"][ME_URL]["get"]["security"] == [{"HTTPBearer": []}]
    # The public user schema must never advertise the hash.
    assert set(spec["components"]["schemas"]["UserResponse"]["properties"]) == {
        "userId",
        "fullName",
        "email",
        "createdAt",
    }
