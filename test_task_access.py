"""Who can do what to a task: owner, another user, or nobody logged in."""

import pytest
from fastapi.testclient import TestClient

from main import app
from test_main import reset_db  # noqa: F401  (shared fixture)

REQUESTS = [
    pytest.param("GET", "/tasks", None, id="list"),
    pytest.param("POST", "/tasks", {"title": "New task"}, id="create"),
    pytest.param("GET", "/tasks/1", None, id="read"),
    pytest.param("PUT", "/tasks/1", {"title": "Changed"}, id="update"),
    pytest.param("DELETE", "/tasks/1", None, id="delete"),
]
ONE_TASK_REQUESTS = REQUESTS[2:]


def logged_in_client(username):
    client = TestClient(app)
    user = {"username": username, "password": "example-password"}
    client.post("/register", json=user)
    token = client.post("/login", data=user).json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client


@pytest.fixture
def alice():
    client = logged_in_client("alice")
    client.post("/tasks", json={"title": "Private task"})
    return client


@pytest.fixture
def bob():
    return logged_in_client("bob")


@pytest.mark.parametrize(("method", "url", "body"), REQUESTS)
def test_requests_without_login_are_rejected(alice, method, url, body):
    r = TestClient(app).request(method, url, json=body)
    assert r.status_code == 401


@pytest.mark.parametrize(("method", "url", "body"), ONE_TASK_REQUESTS)
def test_other_users_cannot_reach_a_task(alice, bob, method, url, body):
    r = bob.request(method, url, json=body)
    assert r.status_code == 404
    assert alice.get("/tasks/1").json()["title"] == "Private task"


def test_users_only_see_their_own_tasks(alice, bob):
    bob.post("/tasks", json={"title": "Bob's task"})
    assert [t["title"] for t in alice.get("/tasks").json()] == ["Private task"]
    assert [t["title"] for t in bob.get("/tasks").json()] == ["Bob's task"]


def test_owner_can_read_update_and_delete(alice):
    assert alice.get("/tasks/1").status_code == 200
    assert alice.put("/tasks/1", json={"done": True}).json()["done"] is True
    assert alice.delete("/tasks/1").status_code == 204
    assert alice.get("/tasks/1").status_code == 404
