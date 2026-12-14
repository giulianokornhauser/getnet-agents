from pathlib import Path

from app.llm import chat_json

PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompts" / "router.md"
VALID_ROUTES = {"knowledge", "support", "web_search", "out_of_scope"}


def route_message(message: str) -> dict:
    prompt = PROMPT_PATH.read_text(encoding="utf-8").replace("{message}", message)
    result = chat_json(
        system="Você classifica mensagens. Responda apenas com JSON válido.",
        user=prompt,
    )
    route = result.get("route")
    if route not in VALID_ROUTES:
        route = "knowledge"  # fallback seguro
    return {"route": route, "reason": result.get("reason", "fallback")}