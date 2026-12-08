import json
from datetime import datetime, timedelta

import httpx
import pytest
from sqlmodel import Session, select

from app.main import seed_data
from app.models import Slot
from app.scheduling import interpret


@pytest.mark.parametrize("message,expected", [
    ("family medicine after lunch", ((12, 17), "Family Medicine")),
    ("please find something after work", ((17, 24), None)),
    ("early in the day", ((8, 12), None)),
    ("whatever is open", (None, None)),
])
def test_scheduling_intent(message, expected):
    assert interpret(message, ["Family Medicine", "Pediatrics"]) == expected


@pytest.fixture
def seeded_patient(client, test_db, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("SMARTCARE_DEMO_SLOTS", "1")
    with Session(test_db) as session:
        seed_data(session)
    data = {"email": "m6@example.com", "password": "fake-demo-password"}
    response = client.post("/api/auth/register", json={**data, "full_name": "Demo Patient"})
    assert response.status_code == 200
    token = client.post("/api/auth/login", json=data).json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_demo_slot_refresh_is_idempotent(seeded_patient, test_db):
    with Session(test_db) as session:
        slots = session.exec(select(Slot)).all()
        assert max(slot.start_time for slot in slots) > datetime.now() + timedelta(days=28)
        seed_data(session)
        assert len(session.exec(select(Slot)).all()) == len(slots)


@pytest.mark.parametrize("valid", [True, False])
def test_ai_validates_model_ranking(client, seeded_patient, monkeypatch, valid):
    monkeypatch.setenv("OPENAI_API_KEY", "unit-test-value")
    message = "Family medicine after lunch. Private demo marker."

    def rank(*args, **kwargs):
        encoded = kwargs["json"]["input"]
        assert "Private demo marker" not in encoded
        options = json.loads(encoded)["options"]
        ids = [slot["slot_id"] for slot in options][::-1] if valid else [-1]
        body = {"output": [{"type": "message", "content": [
            {"type": "output_text", "text": json.dumps({"slot_ids": ids})}
        ]}]}
        return httpx.Response(200, request=httpx.Request("POST", args[0]), json=body)

    monkeypatch.setattr("app.main.httpx.post", rank)
    path = "/api/ai/schedule-assistant"
    ranked = client.post(path, headers=seeded_patient, json={"message": message}).json()
    monkeypatch.delenv("OPENAI_API_KEY")
    local = client.post(path, headers=seeded_patient, json={"message": message}).json()
    assert ranked["mode"] == ("ai" if valid else "fallback")
    assert ranked["suggestions"] == (local["suggestions"][::-1] if valid else local["suggestions"])


def test_patient_journey(client, seeded_patient):
    assert client.get("/api/health").json() == {"status": "ok"}
    provider = client.get("/api/providers").json()[0]
    slots_path = f"/api/slots?provider_id={provider['id']}"
    slot = client.get(slots_path).json()[0]
    booking = client.post("/api/appointments", headers=seeded_patient, json={"slot_id": slot["id"]})
    assert booking.status_code == 200
    assert slot["id"] not in {x["id"] for x in client.get(slots_path).json()}
    appointment = booking.json()
    cancelled = client.patch(f"/api/appointments/{appointment['id']}/cancel", headers=seeded_patient)
    assert cancelled.json()["status"] == "cancelled"
    assert slot["id"] in {x["id"] for x in client.get(slots_path).json()}
    assert client.get("/api/appointments", headers=seeded_patient).json()[0]["status"] == "cancelled"


def test_authentication_and_appointment_ownership(client, seeded_patient):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer invalid"}).status_code == 401
    assert client.get("/api/auth/me", headers=seeded_patient).json()["email"] == "m6@example.com"
    assert client.post("/api/auth/login", json={
        "email": "m6@example.com", "password": "wrong",
    }).status_code == 401
    assert client.patch("/api/appointments/99999/cancel", headers=seeded_patient).status_code == 404
    other = client.post("/api/auth/register", json={
        "email": "other@example.com", "full_name": "Other Demo", "password": "other-demo-password",
    }).json()
    other_headers = {"Authorization": f"Bearer {other['token']}"}
    slot = client.get("/api/slots").json()[0]
    appointment = client.post("/api/appointments", headers=seeded_patient, json={"slot_id": slot["id"]}).json()
    path = f"/api/appointments/{appointment['id']}/cancel"
    assert client.get("/api/appointments", headers=other_headers).json() == []
    assert client.patch(path, headers=other_headers).status_code == 404
    assert client.patch(path, headers=seeded_patient).status_code == 200
    assert client.patch(path, headers=seeded_patient).status_code == 200


def test_admin_manages_availability(client, seeded_patient, test_db, monkeypatch):
    monkeypatch.setenv("SMARTCARE_ADMIN_EMAIL", "admin-m6@example.com")
    monkeypatch.setenv("SMARTCARE_ADMIN_PASSWORD", "synthetic-admin-password")
    with Session(test_db) as session:
        seed_data(session)
        seed_data(session)
    token = client.post("/api/auth/login", json={
        "email": "admin-m6@example.com", "password": "synthetic-admin-password",
    }).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    provider = client.post("/api/admin/providers", headers=headers, json={
        "name": "Demo Provider", "specialty": "General Practice",
    }).json()
    data = {"provider_id": provider["id"], "start_time": (datetime.now() + timedelta(days=2)).isoformat()}
    assert client.post("/api/admin/slots", headers=seeded_patient, json=data).status_code == 403
    assert client.post("/api/admin/slots", headers=headers, json={**data, "provider_id": 99999}).status_code == 404
    slot = client.post("/api/admin/slots", headers=headers, json=data).json()
    appointment = client.post("/api/appointments", headers=seeded_patient, json={"slot_id": slot["id"]}).json()
    assert client.get("/api/admin/stats", headers=headers).json()["patients"] == 1
    assert client.get("/api/admin/appointments", headers=headers).json()[0]["id"] == appointment["id"]
    assert client.patch("/api/admin/appointments/99999/status", headers=headers, json={"status": "completed"}).status_code == 404
    path = f"/api/admin/appointments/{appointment['id']}/status"
    assert client.patch(path, headers=headers, json={"status": "invalid"}).status_code == 400
    assert client.patch(path, headers=headers, json={"status": "completed"}).status_code == 200


def test_assistant_handles_empty_schedule_and_long_request(client, test_db):
    token = client.post("/api/auth/register", json={
        "full_name": "Demo Patient", "email": "empty@example.com", "password": "fake-demo-password",
    }).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    path = "/api/ai/schedule-assistant"
    assert client.post(path, headers=headers, json={"message": "morning"}).json()["suggestions"] == []
    assert client.post(path, headers=headers, json={"message": "a" * 501}).status_code == 400
