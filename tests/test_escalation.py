import json

from app.agents import escalation


def test_wants_human_detects_request():
    assert escalation.wants_human("Quero falar com atendente, por favor")
    assert escalation.wants_human("I want to talk to a human")
    assert not escalation.wants_human("Como funciona o Pix?")


def test_escalate_creates_ticket(tmp_path, monkeypatch):
    tickets_file = tmp_path / "tickets.jsonl"
    monkeypatch.setattr(escalation, "TICKETS_FILE", tickets_file)

    result = escalation.escalate("cliente1988", "Preciso de ajuda", "user_request")

    assert result["ticket"]["protocol"].startswith("GTN-")
    assert result["ticket"]["protocol"] in result["response"]

    saved = json.loads(tickets_file.read_text(encoding="utf-8").strip())
    assert saved["user_id"] == "cliente1988"
    assert saved["status"] == "open"
    assert saved["reason"] == "user_request"