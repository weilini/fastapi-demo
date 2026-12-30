"""Tests for how access tokens are signed and checked."""

import os
import subprocess
import sys
from datetime import timedelta

import jwt
import pytest

from auth import create_access_token
from test_main import client, reset_db  # noqa: F401  (shared fixtures)

OLD_PUBLIC_KEY = "dev-secret-change-me-at-least-32-bytes-long-please"
USER = {"username": "alice", "password": "example-password"}


@pytest.fixture
def registered(client):  # noqa: F811
    assert client.post("/register", json=USER).status_code == 201
    return client


def test_login_token_gives_access_to_me(registered):
    token = registered.post("/login", data=USER).json()["access_token"]
    r = registered.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["username"] == "alice"


def test_token_signed_with_old_public_key_is_rejected(registered):
    forged = jwt.encode({"sub": "alice"}, OLD_PUBLIC_KEY, algorithm="HS256")
    r = registered.get("/me", headers={"Authorization": f"Bearer {forged}"})
    assert r.status_code == 401


def test_app_does_not_start_without_secret_key():
    env = {k: v for k, v in os.environ.items() if k != "SECRET_KEY"}
    result = subprocess.run(
        [sys.executable, "-c", "import auth"], env=env, capture_output=True, text=True
    )
    assert result.returncode != 0
    assert "SECRET_KEY environment variable is not set" in result.stderr


# --- Registration ---


def test_register_returns_user_without_password(client):  # noqa: F811
    r = client.post("/register", json=USER)
    assert r.status_code == 201
    assert r.json() == {"id": 1, "username": "alice"}


def test_register_rejects_taken_username(registered):
    r = registered.post("/register", json=USER)
    assert r.status_code == 400
    assert r.json()["detail"] == "Username already exists"


@pytest.mark.parametrize("missing", ["username", "password"])
def test_register_requires_both_fields(client, missing):  # noqa: F811
    body = {k: v for k, v in USER.items() if k != missing}
    assert client.post("/register", json=body).status_code == 422


# --- Login ---


@pytest.mark.parametrize(
    "credentials",
    [
        pytest.param({**USER, "password": "wrong-password"}, id="wrong password"),
        pytest.param({**USER, "username": "nobody"}, id="unknown user"),
    ],
)
def test_failed_login_does_not_reveal_which_part_was_wrong(registered, credentials):
    r = registered.post("/login", data=credentials)
    assert r.status_code == 401
    assert r.json()["detail"] == "Incorrect username or password"


# --- Tokens: logged out, invalid and expired states ---


def test_me_requires_a_token(client):  # noqa: F811
    assert client.get("/me").status_code == 401


def test_malformed_token_is_rejected(registered):
    r = registered.get("/me", headers={"Authorization": "Bearer not-a-token"})
    assert r.status_code == 401


@pytest.mark.parametrize(
    ("lifetime", "expected_status"),
    [
        pytest.param(timedelta(minutes=1), 200, id="still valid"),
        pytest.param(timedelta(seconds=-1), 401, id="just expired"),
    ],
)
def test_token_works_only_until_it_expires(registered, lifetime, expected_status):
    token = create_access_token({"sub": "alice"}, lifetime)
    r = registered.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == expected_status


def test_token_for_user_that_does_not_exist_is_rejected(client):  # noqa: F811
    token = create_access_token({"sub": "alice"})
    r = client.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401
