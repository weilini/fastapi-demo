"""Tests for how access tokens are signed and checked."""

import os
import subprocess
import sys

import jwt
import pytest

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
