import json
import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger("escalation")

TICKETS_FILE = Path("data/tickets.jsonl")

REASONS = {
    "low_confidence": "Baixa confiança na resposta gerada.",
    "no_data": "Não foram encontradas informações suficientes.",
    "user_request": "O usuário pediu atendimento humano.",
}


def create_ticket(user_id: str, message: str, reason: str) -> dict:
    """Registra um ticket de escalonamento e devolve o protocolo."""
    ticket = {
        "protocol": f"GTN-{uuid.uuid4().hex[:8].upper()}",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "user_id": user_id,
        "message": message,
        "reason": reason,
        "reason_description": REASONS.get(reason, reason),
        "status": "open",
    }

    TICKETS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with TICKETS_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(ticket, ensure_ascii=False) + "\n")

    logger.info(
        "ticket_created protocol=%s user_id=%s reason=%s",
        ticket["protocol"], user_id, reason,
    )
    return ticket


def wants_human(message: str) -> bool:
    """Detecta pedido explícito de atendimento humano."""
    text = message.casefold()
    terms = (
        "falar com atendente",
        "falar com um atendente",
        "falar com humano",
        "falar com uma pessoa",
        "atendente humano",
        "quero um humano",
        "speak to a human",
        "talk to a human",
        "human agent",
        "real person",
    )
    return any(term in text for term in terms)


def escalate(user_id: str, message: str, reason: str) -> dict:
    ticket = create_ticket(user_id, message, reason)
    response = (
        "Não consegui resolver sua solicitação com segurança, então encaminhei "
        f"para um atendente humano. Seu protocolo é **{ticket['protocol']}**."
    )
    return {"response": response, "ticket": ticket}