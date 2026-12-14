import json
import logging
from ollama import Client
from .config import settings

log = logging.getLogger(__name__)
_client = Client(host=settings.ollama_host)


def chat(system: str, user: str, json_mode: bool = False, temperature: float = 0.0) -> str:
    resp = _client.chat(
        model=settings.chat_model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        format="json" if json_mode else None,
        options={"temperature": temperature, "num_ctx": 4096},
        keep_alive="30m",
    )
    return resp["message"]["content"]


def chat_json(system: str, user: str) -> dict:
    raw = chat(system, user, json_mode=True)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        log.warning("JSON inválido do LLM: %s", raw)
        return {}


def embed(texts: list[str]) -> list[list[float]]:
    resp = _client.embed(model=settings.embed_model, input=texts)
    return resp["embeddings"]