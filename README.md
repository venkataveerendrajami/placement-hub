# AI-Powered Placement Preparation Portal — Backend

**Phase 1: Foundation** (Django + DRF + PostgreSQL + manual PyJWT authentication)

This is the backend only. A React frontend will be connected later via the REST API.

---

## 1. Project Description

Backend for a placement preparation platform where students build profiles, discover
companies and placement drives, practice aptitude/coding, take assessments, get
AI-assisted resume analysis and mock interviews, and track a personalized preparation
roadmap. Admins/placement officers manage companies, drives, questions, and analytics.

Phase 1 delivers the foundation everything else is built on: project structure,
PostgreSQL configuration, the custom User model, and a complete, manually-implemented
JWT authentication system (no `djangorestframework-simplejwt`).

## 2. Features Implemented in Phase 1

- Custom `User` model (email as login identifier) with `STUDENT` / `ADMIN` roles
- Manual JWT auth using **PyJWT** — access + refresh tokens, no simplejwt
- Refresh-token rotation and **revocation** (`RevokedToken`, hash-only storage)
- Full auth API: register, login, refresh, logout, me, change-password,
  forgot-password, reset-password
- Role-based permissions (`IsStudent`, `IsAdmin`, `IsOwnerOrAdmin`, `ReadOnlyOrAdmin`)
  that always re-check the role against the database, never trusting the client
- Standard success/error JSON envelope + centralized DRF exception handler
- Pagination, filtering, and ordering configured project-wide
- Swagger / ReDoc API docs via `drf-spectacular`
- CORS via `django-cors-headers`, explicit allow-list only
- Django Admin registered for all Phase 1 models
- Split settings (`base` / `development` / `production`) driven entirely by `.env`
- `DATABASE_URL` auto-detected for production (Render); discrete `DB_*` vars for local dev

## 3. Architecture

```
backend/
├── manage.py
├── requirements.txt
├── .env / .env.example / .gitignore
├── config/
│   ├── urls.py, wsgi.py, asgi.py
│   └── settings/{base,development,production}.py
├── apps/
│   ├── common/          # response envelope, pagination, exception handler
│   └── accounts/        # User, JWT auth, permissions, auth API
├── media/
└── staticfiles/
```

Every domain (students, companies, placements, assessments, practice, resume,
interviews, recommendations, ai_assistant, roadmap, gamification, notifications,
analytics) will be its own Django app under `apps/`, added in later phases — the
`INSTALLED_APPS` list and `config/urls.py` already have commented placeholders for them.

## 4. Technology Stack

Python 3.12+, Django 5, Django REST Framework, PostgreSQL, PyJWT, django-cors-headers,
django-filter, drf-spectacular, dj-database-url, psycopg, Pillow, Gunicorn, WhiteNoise,
django-environ / python-dotenv.

## 5. Installation

### 5.1 Prerequisites
- Python 3.12+
- PostgreSQL 14+ running locally
- `pip` / a virtual environment tool

### 5.2 Clone & set up a virtual environment

```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 5.3 PostgreSQL setup (local)

```bash
# Using psql:
CREATE DATABASE placement_portal;
```

Or via createdb:

```bash
createdb placement_portal
```

### 5.4 Configure `.env`

Copy `.env.example` to `.env` and fill in real values. **Never commit `.env`.**

```bash
cp .env.example .env
```

Key variables:

```env
SECRET_KEY=<generate a long random string>
JWT_SECRET_KEY=<generate a different long random string>
DB_NAME=placement_portal
DB_USER=postgres
DB_PASSWORD=<your local postgres password>
DB_HOST=localhost
DB_PORT=5432
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://localhost:5173
GEMINI_API_KEY=<your Gemini key — only needed once AI phases are implemented>
```

Generate strong random secrets, e.g.:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(50))"
```

### 5.5 Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### 5.6 Create a superuser (ADMIN)

```bash
python manage.py createsuperuser
```

### 5.7 Run the development server

```bash
python manage.py runserver
```

By default this uses `config.settings.development` (see `manage.py` /
`DJANGO_SETTINGS_MODULE`). Server runs at `http://127.0.0.1:8000/`.

## 6. API Documentation

- Swagger UI: `http://127.0.0.1:8000/api/docs/`
- ReDoc: `http://127.0.0.1:8000/api/redoc/`
- Raw schema: `http://127.0.0.1:8000/api/schema/`
- Django Admin: `http://127.0.0.1:8000/admin/`

## 7. Authentication API

| Method | Endpoint                          | Auth required | Description                       |
|--------|------------------------------------|:--------------:|------------------------------------|
| POST   | `/api/auth/register/`             | No             | Create a STUDENT account          |
| POST   | `/api/auth/login/`                | No             | Get access + refresh tokens       |
| POST   | `/api/auth/refresh/`              | No             | Rotate refresh token, get new pair|
| POST   | `/api/auth/logout/`               | Yes            | Revoke a refresh token            |
| GET    | `/api/auth/me/`                   | Yes            | Get current user                  |
| PATCH  | `/api/auth/me/`                   | Yes            | Update current user's basic info  |
| POST   | `/api/auth/change-password/`      | Yes            | Change password (requires old)    |
| POST   | `/api/auth/forgot-password/`      | No             | Request a reset token (emailed)   |
| POST   | `/api/auth/reset-password/`       | No             | Reset password using the token    |

All access-protected endpoints expect:

```
Authorization: Bearer <access_token>
```

### Example: Register

```bash
curl -X POST http://127.0.0.1:8000/api/auth/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "student1@example.com",
    "username": "student1",
    "first_name": "Asha",
    "last_name": "Rao",
    "phone": "9999999999",
    "password": "StrongPass123",
    "confirm_password": "StrongPass123"
  }'
```

### Example: Login

```bash
curl -X POST http://127.0.0.1:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"email": "student1@example.com", "password": "StrongPass123"}'
```

Response:

```json
{
    "success": true,
    "message": "Login successful",
    "data": {
        "access_token": "...",
        "refresh_token": "...",
        "user": {"id": 1, "email": "student1@example.com", "role": "STUDENT", "...": "..."}
    }
}
```

### Example: Authenticated request

```bash
curl http://127.0.0.1:8000/api/auth/me/ \
  -H "Authorization: Bearer <access_token>"
```

### Example: Refresh

```bash
curl -X POST http://127.0.0.1:8000/api/auth/refresh/ \
  -H "Content-Type: application/json" \
  -d '{"refresh_token": "<refresh_token>"}'
```

Refresh tokens **rotate** on every use: the old one is revoked and a new pair is
issued. Reusing a spent refresh token, or one from a `logout/` call, returns
`401 Unauthorized` with `"This refresh token has been revoked."`

### Example: Logout

```bash
curl -X POST http://127.0.0.1:8000/api/auth/logout/ \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"refresh_token": "<refresh_token>"}'
```

## 8. Testing the flow manually

1. Register a student → note `access_token` / `refresh_token`.
2. Call `GET /api/auth/me/` with the access token → should return the user.
3. Call `GET /api/auth/me/` with **no** header → should return `401` in the
   standard error envelope.
4. Call `POST /api/auth/refresh/` with the refresh token → get a new pair.
5. Re-use the **old** refresh token → should be rejected as revoked.
6. Call `POST /api/auth/logout/` with the current refresh token.
7. Try to refresh with that same token again → rejected as revoked.
8. `POST /api/auth/forgot-password/` with a registered email → check console
   output (dev `EMAIL_BACKEND`) for the reset token; unregistered emails get the
   **same** generic response (no account enumeration).
9. `POST /api/auth/reset-password/` with that token → password changes; reusing
   the token afterwards fails.
10. `createsuperuser` → log in → `role` in the response is `ADMIN`.

## 9. Security Notes

- Passwords are hashed with Django's PBKDF2 hasher — never stored or logged in plain text.
- JWTs never contain the password or other sensitive PII.
- Refresh tokens are stored only as SHA-256 hashes (`RevokedToken.token_hash`) —
  a compromised database row can't be replayed as a usable token.
- Login returns an identical error for "no such user" and "wrong password" to
  prevent account enumeration; the same applies to `forgot-password`.
- Roles are always re-verified against the authenticated DB user — never trusted
  from the JWT payload or client-supplied data — for any role-gated logic added later.
- `SECRET_KEY`, `JWT_SECRET_KEY`, `DATABASE_URL`, and `GEMINI_API_KEY` are read
  only from environment variables and must never be committed or hardcoded.
- `DEBUG=False` and HTTPS-only cookies/HSTS are enforced in `config/settings/production.py`.
- CORS uses an explicit origin allow-list in both environments — never "allow all" in production.

## 10. Render Deployment (for later phases, config already in place)

1. Create a Render PostgreSQL instance; copy its **Internal Database URL**.
2. Create a Render Web Service from this repo.
3. Set environment variables on Render: `SECRET_KEY`, `JWT_SECRET_KEY`, `DATABASE_URL`
   (the Internal Database URL from step 1), `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`,
   `DJANGO_SETTINGS_MODULE=config.settings.production`, `GEMINI_API_KEY`, email vars.
4. Build command:
   ```bash
   pip install -r requirements.txt
   python manage.py collectstatic --noinput
   python manage.py migrate
   ```
5. Start command:
   ```bash
   gunicorn config.wsgi:application
   ```
6. Create a superuser on Render via the shell tab: `python manage.py createsuperuser`.
7. Confirm `CORS_ALLOWED_ORIGINS` includes your deployed frontend's URL.
8. Hit `/api/docs/` on the deployed URL to confirm the API is live.

The app automatically uses `DATABASE_URL` when present (production) and falls back
to discrete `DB_*` variables otherwise (local dev) — see `config/settings/base.py`.

## 11. What's NOT in Phase 1

Everything else in the spec — student profiles, skills, resumes, companies,
placement drives, assessments, coding practice, skill-gap analysis, recommendations,
AI resume analyzer / mock interview / assistant, roadmap, gamification, interview
experiences, and analytics — is intentionally deferred to later phases and will be
built without breaking the models/APIs/architecture established here.
