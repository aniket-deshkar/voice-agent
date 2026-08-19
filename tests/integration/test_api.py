from uuid import uuid4

from fastapi.testclient import TestClient

from app.api.dependencies import llm_provider
from app.integrations.llm import MockLLMProvider
from app.main import app


def test_create_and_confirm_appointment() -> None:
    with TestClient(app) as client:
        reference = f"APT-API-{uuid4().hex[:8]}"
        created = client.post(
            "/api/v1/appointments",
            json={
                "customer_name": "Alex",
                "customer_phone": "+15551234567",
                "appointment_type": "Vehicle Service",
                "scheduled_for": "2026-09-15T11:00:00+05:30",
                "reference": reference,
            },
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


def test_platform_neutral_agent_endpoint() -> None:
    app.dependency_overrides[llm_provider] = MockLLMProvider
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/agent/respond",
                json={"messages": [{"role": "user", "content": "Please confirm my appointment."}]},
            )
        assert response.status_code == 200
        assert response.json()["data"]["provider"] == "mock"
        assert "confirm my appointment" in response.json()["data"]["content"]
    finally:
        app.dependency_overrides.clear()


def test_normalized_voice_webhook_is_idempotent() -> None:
    payload = {
        "event_id": f"evt-{uuid4().hex}",
        "event_type": "call.status",
        "call_id": "external-call-123",
        "status": "in_progress",
    }
    with TestClient(app) as client:
        first = client.post("/api/v1/webhooks/platform/retell", json=payload)
        duplicate = client.post("/api/v1/webhooks/platform/retell", json=payload)
    assert first.status_code == 200
    assert first.json()["data"]["message"] == "Webhook accepted."
    assert duplicate.json()["data"]["message"] == "Duplicate webhook ignored."
