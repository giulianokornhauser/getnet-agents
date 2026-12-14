import re
import httpx
from ddgs import DDGS

TIMEOUT = 8
MAX_CHARS = 1500


def _fetch_text(url: str) -> str:
    try:
        r = httpx.get(
            url,
            timeout=TIMEOUT,
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if r.status_code != 200 or "text/html" not in r.headers.get("content-type", ""):
            return ""
        html = r.text
    except Exception:
        return ""
    html = re.sub(r"(?is)<(script|style|noscript|svg).*?</\1>", " ", html)
    text = re.sub(r"(?s)<[^>]+>", " ", html)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:MAX_CHARS]


def web_search(query: str, max_results: int = 5, fetch_pages: int = 2) -> list[dict]:
    results = []
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results, region="br-pt"))
            if len(results) < 3:
                results += list(ddgs.news(query, max_results=max_results, region="br-pt"))
    except Exception as e:
        print(f"[AVISO] falha na busca web: {e}")
        return []

    out = []
    for i, r in enumerate(results):
        url = r.get("href") or r.get("url", "")
        item = {
            "title": r.get("title", ""),
            "url": url,
            "snippet": r.get("body", ""),
            "content": "",
        }
        if i < fetch_pages and url:
            item["content"] = _fetch_text(url)
        out.append(item)
    return out