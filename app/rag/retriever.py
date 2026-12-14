from app.config import settings
from app.llm import embed
from app.rag.store import get_collection


def retrieve(query: str, k: int | None = None) -> list[dict]:
    col = get_collection()
    if col.count() == 0:
        return []
    q_emb = embed([query])[0]
    res = col.query(query_embeddings=[q_emb], n_results=k or settings.top_k)
    results = []
    for doc, meta, dist in zip(
        res["documents"][0], res["metadatas"][0], res["distances"][0]
    ):
        results.append({
            "text": doc,
            "source": meta["source"],
            "score": 1 - dist,
        })
    return results