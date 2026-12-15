# First Aid and Medical Guidance System - Backend

FastAPI backend for user authentication and profile management. It covers
register, login, current user, and profile update.

## Live API

- Base URL: `https://first-aid-medical-backend-production.up.railway.app`
- Swagger UI: `https://first-aid-medical-backend-production.up.railway.app/docs`

## Requirements

- Python 3.14 (developed and tested on 3.14.6)

## Setup

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Open `.env` and set `JWT_SECRET_KEY` to a random value. The server refuses to
start with the placeholder:

```
python -c "import secrets; print(secrets.token_hex(32))"
```

## Run

```
venv\Scripts\activate
uvicorn app.main:app --reload
```

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

On first start the server creates `medical_system.db` with the `users` table.
The file can be inspected with DB Browser for SQLite.

## Test

```
venv\Scripts\python.exe -m pytest -v
```

The tests run against a temporary database, so `medical_system.db` is never touched.

## Endpoints

| Method | Path                    | Auth   | Success | Description                         |
| ------ | ----------------------- | ------ | ------- | ----------------------------------- |
| GET    | `/health`               | none   | 200     | Liveness check                      |
| POST   | `/api/v1/auth/register` | none   | 201     | Create an account, returns a token  |
| POST   | `/api/v1/auth/login`    | none   | 200     | Verify credentials, returns a token |
| GET    | `/api/v1/auth/me`       | Bearer | 200     | Profile of the logged-in user       |
| PATCH  | `/api/v1/users/me`      | Bearer | 200     | Update the logged-in user's profile |

Register request:

```json
{
  "fullName": "Mohamed Fathy",
  "email": "mohamed@example.com",
  "password": "StrongPassword123"
}
```

Rules: `fullName` is trimmed and must be 2-120 characters, `email` must be valid
and is stored lowercased, `password` needs at least 8 characters and at most 72
UTF-8 bytes (the bcrypt limit). Login takes only `email` and `password`.
Profile update accepts `fullName` and/or `email` with the same rules; sending
neither field returns `422`.

Register and login return the same body:

```json
{
  "accessToken": "<jwt>",
  "tokenType": "bearer",
  "user": {
    "userId": 1,
    "fullName": "Mohamed Fathy",
    "email": "mohamed@example.com",
    "createdAt": "2026-12-11T21:45:00.123456Z"
  }
}
```

Send the token on protected routes as `Authorization: Bearer <accessToken>`.
The password hash is never returned.

## Error format

Every error uses the same JSON body:

```json
{
  "httpStatusCode": 409,
  "errorType": "EMAIL_EXISTS",
  "errorMessage": "An account with this email already exists.",
  "fallbackInstruction": "Try logging in or use a different email address."
}
```

| Status | `errorType`           | Cause                                                 |
| ------ | --------------------- | ----------------------------------------------------- |
| 409    | `EMAIL_EXISTS`        | Email already used on register or profile update      |
| 401    | `INVALID_CREDENTIALS` | Wrong email or password on login                      |
| 401    | `SESSION_EXPIRED`     | Missing, malformed, forged or expired token           |
| 422    | `VALIDATION_ERROR`    | Invalid request body; `errorMessage` lists the fields |

Other HTTP errors (404, 405, ...) use the HTTP status name as `errorType`, for
example `NOT_FOUND`.

## Using auth in your router

```python
from app.core.security import CurrentUser
from app.db.database import SessionDep
from app.models.user import User

@router.get("/history")
def read_history(current_user: CurrentUser, db: SessionDep):
    # current_user is the User row that owns the token
    ...
```

`db` is the SQLAlchemy session for the request. A request without a valid token
gets `401 SESSION_EXPIRED` before the function runs. The explicit form
`current_user: User = Depends(verifyUserSession)` works as well.

To raise an error in the standard format:

```python
from app.core.error_handler import ApiError

raise ApiError(503, "SERVICE_UNAVAILABLE", "The AI service is unavailable.", "Try again in a few seconds.")
```

## Adding a model

1. Define the class in `app/models/` and use `UTCDateTime` for timestamp columns.
2. Import it in `app/models/__init__.py`, so `init_db()` creates the table.
3. Add the query functions in `app/db/`.

## Configuration

All values live in `.env` (see `.env.example`).

| Variable             | Description                         |
| -------------------- | ----------------------------------- |
| `DATABASE_URL`       | SQLAlchemy URL of the SQLite file   |
| `JWT_SECRET_KEY`     | Signing key, at least 32 characters |
| `JWT_ALGORITHM`      | Signing algorithm                   |
| `JWT_EXPIRE_MINUTES` | Token lifetime                      |
| `BCRYPT_ROUNDS`      | bcrypt work factor, 4-31            |
| `CORS_ORIGINS`       | JSON list of allowed origins        |

## Project layout

```
.env.example            Example environment variables
requirements.txt        Python dependencies
app/
  main.py               FastAPI app, lifespan, CORS, exception handlers
  core/
    config.py           Settings loaded from .env
    security.py         bcrypt hashing, JWT, verifyUserSession
    error_handler.py    ApiError and shared error responses
  db/
    database.py         Engine, SessionLocal, Base, init_db, get_db
    user_repository.py  Queries on the users table
  models/
    user.py             User (users table)
  schemas/
    auth.py             Request and response models
  routers/
    auth.py             /api/v1/auth endpoints
    users.py            /api/v1/users endpoints
tests/
  test_auth.py
  test_users.py
```
