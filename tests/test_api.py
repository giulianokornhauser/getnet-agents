from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_ok():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_chat_returns_orchestrator_result(monkeypatch):
    expected = {
        "response": "Resposta de teste.",
        "route": "knowledge",
        "sources": [],
        "tools_used": [],
        "confidence": 0.9,
        "handoff": False,
        "latency_ms": 12,
    }

    def fake_handle_message(message: str, user_id: str) -> dict:
        assert message == "Como funciona o Pix?"
        assert user_id == "cliente1988"
        return expected

    monkeypatch.setattr("app.main.handle_message", fake_handle_message)

    response = client.post(
        "/chat",
        json={
            "message": "Como funciona o Pix?",
            "user_id": "cliente1988",
        },
    )

    assert response.status_code == 200
    assert response.json() == expected


def test_chat_rejects_empty_message():
    response = client.post(
        "/chat",
        json={"message": "", "user_id": "cliente1988"},
    )

    assert response.status_code == 422


def test_chat_rejects_missing_user_id():
    response = client.post(
        "/chat",
        json={"message": "Olá"},
    )

    assert response.status_code == 422