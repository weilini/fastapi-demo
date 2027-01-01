# Task Manager API

[![CI](https://github.com/weilini/fastapi-demo/actions/workflows/ci.yml/badge.svg)](https://github.com/weilini/fastapi-demo/actions/workflows/ci.yml)

A REST API for managing tasks, built with FastAPI, with user registration and JWT login.

**Live demo:** [fastapi-demo-hbqh.onrender.com/docs](https://fastapi-demo-hbqh.onrender.com/docs). It runs on a free server that sleeps when idle, so the first request can take about a minute. Accounts and tasks are deleted whenever it restarts, so please do not use real data.

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Welcome message |
| `GET` | `/health` | Health check |
| `POST` | `/register` | Create a user |
| `POST` | `/login` | Get an access token, valid for 30 minutes |
| `GET` | `/me` | Current user (needs a token) |
| `GET` | `/tasks` | List your tasks |
| `GET` | `/tasks/{id}` | Get one task |
| `POST` | `/tasks` | Create a task |
| `PUT` | `/tasks/{id}` | Update a task |
| `DELETE` | `/tasks/{id}` | Delete a task |

The task endpoints need a token. Users can only see and change their own tasks; anyone else's task returns `404`.

## Testing

I tested this API the way I would test a product at work: I wrote a [test plan](docs/test-plan.md) based on risk, explored the API by hand, reported what I found, and fixed each defect with tests that failed before the change.

| Defect | Severity | Fix |
|---|---|---|
| [Tasks could be read, changed and deleted without logging in](https://github.com/weilini/fastapi-demo/issues/1) | Critical | [#3](https://github.com/weilini/fastapi-demo/pull/3) |
| [Accounts could have an empty username and password](https://github.com/weilini/fastapi-demo/issues/2) | High | [#4](https://github.com/weilini/fastapi-demo/pull/4) |
| [Only the first 72 bytes of a password were checked](https://github.com/weilini/fastapi-demo/issues/6) | Medium | [#8](https://github.com/weilini/fastapi-demo/pull/8) |
| [Task titles could be empty or too long](https://github.com/weilini/fastapi-demo/issues/5) | Medium | [#8](https://github.com/weilini/fastapi-demo/pull/8) |
| [Unusual input caused server errors](https://github.com/weilini/fastapi-demo/issues/7) | Medium | [#8](https://github.com/weilini/fastapi-demo/pull/8) |

The automated tests run in CI on every push and pull request to `main`, using a separate test database:

| File | What it covers |
|---|---|
| `test_main.py` | Basic task operations and error responses |
| `test_auth.py` | Registration, login, and valid, expired and forged tokens |
| `test_task_access.py` | What the owner, another user and someone not logged in can do |
| `test_registration_rules.py` | Username and password length limits |
| `test_input_limits.py` | Task titles, password size in bytes, and very large ids |

Run them with `pytest`. They do not need a `SECRET_KEY`.

## Security

- Passwords are stored as bcrypt hashes.
- Tokens are signed with a key read from the `SECRET_KEY` environment variable. The app does not start without it.
- An earlier version had the signing key in the source code, so anyone could have forged a token. A regression test now checks that tokens signed with that old key are rejected.

## Tech stack

FastAPI, Pydantic, SQLAlchemy, SQLite, PyJWT, pytest, Docker, GitHub Actions, Render

## Run it locally

```bash
git clone https://github.com/weilini/fastapi-demo.git
cd fastapi-demo
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export SECRET_KEY=$(openssl rand -hex 32)
uvicorn main:app --reload
```

The interactive API docs are then at http://127.0.0.1:8000/docs.

With Docker:

```bash
docker build -t fastapi-demo .
docker run -p 8000:8000 -e SECRET_KEY=$(openssl rand -hex 32) fastapi-demo
```
