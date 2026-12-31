# Task Manager API

[![CI](https://github.com/weilini/fastapi-demo/actions/workflows/ci.yml/badge.svg)](https://github.com/weilini/fastapi-demo/actions/workflows/ci.yml)

A REST API for managing tasks, built with FastAPI, with user registration and JWT login.

**Live demo:** [fastapi-demo-hbqh.onrender.com/docs](https://fastapi-demo-hbqh.onrender.com/docs). It runs on a free server that sleeps when idle, so the first request can take about a minute.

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

## Tests

```bash
pytest
```

The tests cover the task endpoints, access rules, error responses, registration, login and tokens. The approach is described in the [test plan](docs/test-plan.md). They use a separate test database and run in CI on every push to `main`.
