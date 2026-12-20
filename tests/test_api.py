from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_create_and_get_todo():
    response = client.post("/todos", json={"title": "Write the report"})
    assert response.status_code == 201
    todo = response.json()
    assert todo["title"] == "Write the report"
    assert todo["done"] is False

    response = client.get(f"/todos/{todo['id']}")
    assert response.status_code == 200
    assert response.json() == todo


def test_empty_title_is_rejected():
    response = client.post("/todos", json={"title": "   "})
    assert response.status_code == 400


def test_missing_todo_returns_404():
    response = client.get("/todos/9999")
    assert response.status_code == 404


def test_delete_todo():
    todo_id = client.post("/todos", json={"title": "temp"}).json()["id"]
    assert client.delete(f"/todos/{todo_id}").status_code == 204
    assert client.get(f"/todos/{todo_id}").status_code == 404


def test_metrics_endpoint_exposes_request_counter():
    client.get("/health")
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "http_requests_total" in response.text


def test_simulated_error_returns_500():
    assert client.get("/simulate/error").status_code == 500
