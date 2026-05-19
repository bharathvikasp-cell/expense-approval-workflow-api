from app.main import app


def test_health_endpoint(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_create_and_submit_expense_claim(client):
    payload = {
        "employee_id": "E200",
        "department": "Sales",
        "amount": 325.75,
        "description": "Conference travel expense",
        "idempotency_key": "api-key-200",
    }
    created = client.post("/api/v1/expenses", json=payload)
    assert created.status_code == 201
    claim_id = created.json()["id"]

    submitted = client.post(
        f"/api/v1/expenses/{claim_id}/decisions",
        json={"actor_id": "E200", "actor_role": "employee", "action": "submit"},
    )
    assert submitted.status_code == 200
    assert submitted.json()["status"] == "pending_manager"
