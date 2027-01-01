"""Limits for task titles, password size and task ids."""

import pytest

from test_main import client, reset_db, user_client  # noqa: F401  (shared fixtures)


@pytest.mark.parametrize(
    ("title", "expected_status"),
    [
        pytest.param("", 422, id="empty"),
        pytest.param("   ", 422, id="only spaces"),
        pytest.param("a", 201, id="1 character"),
        pytest.param("a" * 200, 201, id="200 characters"),
        pytest.param("a" * 201, 422, id="201 characters"),
    ],
)
def test_title_length_when_creating(user_client, title, expected_status):  # noqa: F811
    r = user_client.post("/tasks", json={"title": title})
    assert r.status_code == expected_status


@pytest.mark.parametrize("title", ["", "   ", "a" * 201])
def test_invalid_title_is_rejected_when_updating(user_client, title):  # noqa: F811
    task = user_client.post("/tasks", json={"title": "Original"}).json()
    r = user_client.put(f"/tasks/{task['id']}", json={"title": title})
    assert r.status_code == 422
    assert user_client.get(f"/tasks/{task['id']}").json()["title"] == "Original"


@pytest.mark.parametrize(
    ("password", "expected_status"),
    [
        pytest.param("a" * 72, 201, id="72 bytes"),
        pytest.param("a" * 73, 422, id="73 bytes"),
        pytest.param("密" * 24, 201, id="24 characters, 72 bytes"),
        pytest.param("密" * 25, 422, id="25 characters, 75 bytes"),
        pytest.param("null\0character", 422, id="null character"),
    ],
)
def test_password_size_in_bytes(client, password, expected_status):  # noqa: F811
    r = client.post("/register", json={"username": "alice", "password": password})
    assert r.status_code == expected_status


@pytest.mark.parametrize(
    "password",
    [
        pytest.param("a" * 5000, id="5000 characters"),
        pytest.param("null\0character", id="null character"),
    ],
)
def test_unusual_password_at_login_is_just_wrong(client, password):  # noqa: F811
    client.post("/register", json={"username": "alice", "password": "example-password"})
    r = client.post("/login", data={"username": "alice", "password": password})
    assert r.status_code == 401


@pytest.mark.parametrize("method", ["GET", "PUT", "DELETE"])
def test_task_id_too_large_for_the_database(user_client, method):  # noqa: F811
    r = user_client.request(method, f"/tasks/{2**63}", json={})
    assert r.status_code == 422
