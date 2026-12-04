from app import app


def test_home_page():
    client = app.test_client()
    res = client.get("/")
    assert res.status_code == 200
    assert b"DevOps Task Tracker" in res.data


def test_health_endpoint():
    client = app.test_client()
    res = client.get("/health")
    assert res.status_code == 200
    data = res.get_json()
    assert data["status"] == "healthy"


def test_api_tasks_create_and_list():
    client = app.test_client()
    create_res = client.post("/api/tasks", json={"title": "Test CI Pipeline"})
    assert create_res.status_code == 201
    list_res = client.get("/api/tasks")
    assert list_res.status_code == 200
    titles = [t["title"] for t in list_res.get_json()["tasks"]]
    assert "Test CI Pipeline" in titles


def test_metrics_endpoint():
    client = app.test_client()
    client.get("/health")
    res = client.get("/metrics")
    assert res.status_code == 200
    assert b"http_requests_total" in res.data