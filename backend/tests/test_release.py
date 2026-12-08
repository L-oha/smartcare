import httpx

from sqlmodel import Session, select

from app.main import seed_data
from app.models import User


def test_seed_does_not_create_default_admin(test_db, monkeypatch):
    monkeypatch.delenv("SMARTCARE_ADMIN_EMAIL", raising=False)
    monkeypatch.delenv("SMARTCARE_ADMIN_PASSWORD", raising=False)
    with Session(test_db) as session:
        seed_data(session)
        assert session.exec(select(User).where(User.role == "admin")).all() == []


def test_seed_provisions_configured_admin(test_db, monkeypatch):
    monkeypatch.setenv("SMARTCARE_ADMIN_EMAIL", "Owner@example.com")
    monkeypatch.setenv("SMARTCARE_ADMIN_PASSWORD", "synthetic-test-password")
    with Session(test_db) as session:
        seed_data(session)
        admin = session.exec(select(User).where(User.role == "admin")).one()
        assert admin.email == "owner@example.com"
        assert admin.password_hash != "synthetic-test-password"


def test_assistant_falls_back_with_model_error(client, test_db, monkeypatch):
    monkeypatch.delenv("SMARTCARE_ADMIN_EMAIL", raising=False)
    monkeypatch.delenv("SMARTCARE_ADMIN_PASSWORD", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-test-key")

    def unavailable(*args, **kwargs):
        raise httpx.ConnectError("Simulated model outage")

    monkeypatch.setattr("app.main.httpx.post", unavailable)
    with Session(test_db) as session:
        seed_data(session)
    token = client.post("/api/auth/register", json={
        "full_name": "Test Patient",
        "email": "patient@example.com",
        "password": "synthetic-test-password",
    }).json()["token"]
    response = client.post("/api/ai/schedule-assistant", headers={
        "Authorization": f"Bearer {token}",
    }, json={"message": "Family medicine in the afternoon"})
    assert response.status_code == 200
    assert response.json()["mode"] == "fallback"
    assert response.json()["suggestions"]
