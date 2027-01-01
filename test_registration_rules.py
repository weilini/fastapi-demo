"""Length limits for new accounts, from the test plan."""

import pytest

from test_main import client, reset_db  # noqa: F401  (shared fixtures)

VALID_USERNAME = "alice"
VALID_PASSWORD = "example-password"


@pytest.mark.parametrize(
    ("length", "expected_status"),
    [(0, 422), (2, 422), (3, 201), (50, 201), (51, 422)],
)
def test_username_length(client, length, expected_status):  # noqa: F811
    body = {"username": "a" * length, "password": VALID_PASSWORD}
    assert client.post("/register", json=body).status_code == expected_status


@pytest.mark.parametrize(
    ("length", "expected_status"),
    [(0, 422), (7, 422), (8, 201)],
)
def test_password_minimum_length(client, length, expected_status):  # noqa: F811
    body = {"username": VALID_USERNAME, "password": "a" * length}
    assert client.post("/register", json=body).status_code == expected_status
