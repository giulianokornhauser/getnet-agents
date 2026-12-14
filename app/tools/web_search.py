from ddgs import DDGS


def web_search(query: str, max_results: int = 5) -> list[dict]:
    try:
        with DDGS() as ddgs:
            results = ddgs.text(query, max_results=max_results, region="br-pt")
    except Exception as e:
        print(f"[AVISO] falha na busca web: {e}")
        return []
    return [
        {"title": r.get("title", ""), "url": r.get("href", ""), "snippet": r.get("body", "")}
        for r in results
    ]