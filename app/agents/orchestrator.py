import logging
import time

from app.agents.escalation import escalate, wants_human
from app.agents.knowledge import answer_question
from app.agents.router import route_message
from app.agents.support import answer_support
from app.config import settings
from app.llm import chat
from app.tools.web_search import web_search

logger = logging.getLogger("orchestrator")

OUT_OF_SCOPE_REPLY = (
    "Não posso ajudar com esse tipo de pedido. "
    "Posso responder dúvidas sobre produtos da Getnet, ajudar com problemas "
    "de maquininha e vendas, ou buscar informações gerais como clima e câmbio."
)

def _answer_web(message: str) -> dict:
    results = web_search(message, max_results=5)

    if not results:
        return {
            "response": "Não consegui obter informações atuais na web agora. Tente novamente em instantes.",
            "sources": [],
        }

    context = "\n".join(
        f"- {r['title']}: {r['snippet']} ({r['url']})" for r in results
    )
    prompt = (
        "Responda à pergunta usando somente os resultados de busca abaixo. "
        "Se não houver a informação, diga que não encontrou. "
        "Seja direto e responda no mesmo idioma da pergunta.\n\n"
        f"Pergunta: {message}\n\nResultados:\n{context}"
    )
    response = chat(
        system="Você responde com base em resultados de busca, sem inventar dados.",
        user=prompt,
        temperature=0.1,
    )
    return {"response": response, "sources": [r["url"] for r in results[:3]]}


def handle_message(message: str, user_id: str) -> dict:
    start = time.perf_counter()

    result = {
        "response": "",
        "route": None,
        "sources": [],
        "tools_used": [],
        "confidence": None,
        "handoff": False,
        "ticket_protocol": None,
    }

    def _escalate(reason: str) -> None:
        esc = escalate(user_id, message, reason)
        result["response"] = esc["response"]
        result["handoff"] = True
        result["ticket_protocol"] = esc["ticket"]["protocol"]

    # Pedido explícito de humano tem prioridade sobre o roteamento.
    if wants_human(message):
        result["route"] = "human_escalation"
        _escalate("user_request")
    else:
        decision = route_message(message)
        route = decision["route"]
        result["route"] = route

        if route == "out_of_scope":
            result["response"] = OUT_OF_SCOPE_REPLY

        elif route == "knowledge":
            answer = answer_question(message)
            result["response"] = answer["response"]
            result["sources"] = answer["sources"]
            result["confidence"] = answer["confidence"]
            if answer["confidence"] < settings.min_similarity:
                _escalate("low_confidence")

        elif route == "support":
            answer = answer_support(message, user_id)
            result["response"] = answer["response"]
            result["tools_used"] = answer["tools_used"]

        elif route == "web_search":
            answer = _answer_web(message)
            result["response"] = answer["response"]
            result["sources"] = answer["sources"]
            result["tools_used"] = ["web_search"]

    elapsed_ms = round((time.perf_counter() - start) * 1000)
    result["latency_ms"] = elapsed_ms

    logger.info(
        "user_id=%s route=%s handoff=%s protocol=%s tools=%s latency_ms=%s",
        user_id, result["route"], result["handoff"],
        result["ticket_protocol"], result["tools_used"], elapsed_ms,
    )
    return result