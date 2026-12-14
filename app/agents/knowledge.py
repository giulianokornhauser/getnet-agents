from pathlib import Path

from app.config import settings
from app.llm import chat
from app.rag.retriever import retrieve

PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompts" / "knowledge.md"


def _is_index_page(source: str) -> bool:
    return source.rstrip("/").endswith("get-ajuda")


def answer_question(question: str) -> dict:
    results = retrieve(question, k=settings.top_k)

    # Remove a página-índice da central de ajuda, que só lista títulos
    results = [r for r in results if not _is_index_page(r["source"])]

    if not results:
        return {
            "response": (
                "Não encontrei informações suficientes na base de conhecimento "
                "para responder com segurança."
            ),
            "sources": [],
            "confidence": 0.0,
        }

    context_parts = []
    sources = []

    for item in results:
        context_parts.append(
            f"Fonte: {item['source']}\n"
            f"Trecho: {item['text']}"
        )
        if (
            item["source"] not in sources
            and item["score"] >= settings.min_similarity
        ):
            sources.append(item["source"])

    context = "\n\n---\n\n".join(context_parts)
    prompt_template = PROMPT_PATH.read_text(encoding="utf-8")

    prompt = prompt_template.format(
        question=question,
        context=context,
    )

    best_score = max(item["score"] for item in results)

    if best_score < settings.min_similarity:
        return {
            "response": (
                "Não encontrei informações suficientemente relacionadas à sua pergunta "
                "na base de conhecimento. Consulte a central de ajuda da Getnet."
            ),
            "sources": [],
            "confidence": round(best_score, 2),
        }

    response = chat(
        system="Siga rigorosamente as instruções e responda com base nas fontes.",
        user=prompt,
        temperature=0.1,
    )

    return {
        "response": response,
        "sources": sources,
        "confidence": round(best_score, 2),
    }