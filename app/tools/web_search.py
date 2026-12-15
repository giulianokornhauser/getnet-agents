import logging
import re
import time
from typing import Optional

import httpx
from ddgs import DDGS

logger = logging.getLogger(__name__)

TIMEOUT = 8
MAX_CHARS = 1500
CACHE_TTL_SECONDS = 24 * 60 * 60

# Cache em memória: mantém a última taxa válida enquanto o processo da API
# permanecer ativo. Não deve ser apresentado como cotação em tempo real.
_currency_cache: dict[str, tuple[float, dict]] = {}

CURRENCIES = {
    "euro": ("EUR", "euro"),
    "dólar": ("USD", "dólar americano"),
    "dolar": ("USD", "dólar americano"),
}

# Duas fontes independentes para reduzir falhas ocasionais.
CURRENCY_PROVIDERS = (
    "https://api.frankfurter.app/latest",
    "https://open.er-api.com/v6/latest/{base}",
)


def _currency_from_query(query: str) -> Optional[tuple[str, str]]:
    query_lower = query.lower()

    for keyword, (code, name) in CURRENCIES.items():
        if keyword in query_lower:
            return code, name

    return None


def _get_rate_from_frankfurter(base: str) -> Optional[dict]:
    response = httpx.get(
        CURRENCY_PROVIDERS[0],
        params={"from": base, "to": "BRL"},
        timeout=TIMEOUT,
    )
    response.raise_for_status()
    data = response.json()

    rate = data.get("rates", {}).get("BRL")
    date = data.get("date")

    if not isinstance(rate, (int, float)) or not date:
        return None

    return {"rate": float(rate), "date": str(date), "provider": "Frankfurter"}


def _get_rate_from_er_api(base: str) -> Optional[dict]:
    url = CURRENCY_PROVIDERS[1].format(base=base)
    response = httpx.get(url, timeout=TIMEOUT)
    response.raise_for_status()
    data = response.json()

    if data.get("result") != "success":
        return None

    rate = data.get("rates", {}).get("BRL")
    date = data.get("time_last_update_utc") or data.get("time_last_update_unix")

    if not isinstance(rate, (int, float)) or not date:
        return None

    return {"rate": float(rate), "date": str(date), "provider": "ExchangeRate-API"}


def _get_currency_rate(base: str) -> Optional[dict]:
    providers = (_get_rate_from_frankfurter, _get_rate_from_er_api)

    for provider in providers:
        try:
            result = provider(base)
            if result:
                _currency_cache[base] = (time.time(), result)
                return result
        except Exception as exc:
            logger.warning(
                "Falha na fonte de câmbio %s: %s",
                provider.__name__,
                exc,
            )

    cached = _currency_cache.get(base)
    if cached:
        cached_at, result = cached
        if time.time() - cached_at <= CACHE_TTL_SECONDS:
            result = result.copy()
            result["cached"] = True
            return result

    return None


def _currency_result(query: str) -> Optional[list[dict]]:
    currency = _currency_from_query(query)
    if not currency:
        return None

    base, currency_name = currency
    result = _get_currency_rate(base)

    if not result:
        # Devolve uma resposta explícita, em vez de procurar a cotação no DDGS.
        # Assim, uma falha da API não é confundida com "nenhum resultado web".
        message = (
            f"Não foi possível consultar agora a taxa de referência de "
            f"{currency_name} para real (BRL). As fontes de câmbio estão "
            "temporariamente indisponíveis; não vou estimar nem inventar o valor."
        )
        return [{
            "title": f"Consulta de câmbio indisponível para {currency_name}",
            "url": "https://www.frankfurter.app/",
            "snippet": message,
            "content": message,
        }]

    rate_text = f'{result["rate"]:.4f}'.replace(".", ",")
    cache_note = (
        " Valor reutilizado do cache após falha das fontes atuais."
        if result.get("cached")
        else ""
    )
    detail = (
        f"Taxa de referência: 1 {base} = {rate_text} BRL. "
        f'Data informada pela fonte: {result["date"]}. '
        f'Fonte: {result["provider"]}. '
        "É uma taxa de referência, não necessariamente a cotação de "
        "compra ou venda oferecida por um banco ou casa de câmbio."
        f"{cache_note}"
    )

    return [{
        "title": f"Taxa de referência de {currency_name} para real",
        "url": (
            "https://api.frankfurter.app/latest"
            f"?from={base}&to=BRL"
        ),
        "snippet": detail,
        "content": detail,
    }]


def _fetch_text(url: str) -> str:
    try:
        response = httpx.get(
            url,
            timeout=TIMEOUT,
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if response.status_code != 200:
            return ""
        if "text/html" not in response.headers.get("content-type", ""):
            return ""

        html = response.text
    except Exception as exc:
        logger.warning("Falha ao baixar página %s: %s", url, exc)
        return ""

    html = re.sub(r"(?is)<(script|style|noscript|svg).*?</\1>", " ", html)
    text = re.sub(r"(?s)<[^>]+>", " ", html)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:MAX_CHARS]


def web_search(
    query: str,
    max_results: int = 5,
    fetch_pages: int = 2,
) -> list[dict]:
    # Para euro e dólar, usa fontes de câmbio estruturadas, não resultados
    # variáveis de busca geral.
    currency_results = _currency_result(query)
    if currency_results is not None:
        return currency_results

    try:
        with DDGS() as ddgs:
            results = list(
                ddgs.text(
                    query,
                    max_results=max_results,
                    region="br-pt",
                )
            )

            if len(results) < 3:
                results.extend(
                    list(
                        ddgs.news(
                            query,
                            max_results=max_results,
                            region="br-pt",
                        )
                    )
                )
    except Exception as exc:
        logger.exception("Falha na busca web DDGS: %s", exc)
        return []

    output = []
    for index, result in enumerate(results):
        url = result.get("href") or result.get("url", "")
        item = {
            "title": result.get("title", ""),
            "url": url,
            "snippet": result.get("body", ""),
            "content": "",
        }

        if index < fetch_pages and url:
            item["content"] = _fetch_text(url)

        output.append(item)

    return output