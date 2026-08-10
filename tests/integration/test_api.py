from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app


def test_create_and_confirm_appointment() -> None:
    with TestClient(app) as client:
        reference = f"APT-API-{uuid4().hex[:8]}"
        created = client.post(
            "/api/v1/appointments",
            json={"customer_name": "Alex", "customer_phone": "+15551234567", "appointment_type": "Vehicle Service", "scheduled_for": "2026-09-15T11:00:00+05:30", "reference": reference},
        )
        assert created.status_code == 201
        appointment_id = created.json()["data"]["id"]
        confirmed = client.post(f"/api/v1/tools/appointments/{appointment_id}/confirm")
        assert confirmed.status_code == 200
        assert confirmed.json()["data"]["status"] == "confirmed"


def test_unknown_appointment_uses_standard_error_shape() -> None:
    with TestClient(app) as client:
        response = client.get("/api/v1/appointments/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"
