from app.rag.retriever import retrieve
from app.config import settings

question = "Como acompanho uma venda?"
results = retrieve(question, k=settings.top_k)

for i, item in enumerate(results, start=1):
    print(f"\n--- Resultado {i} | score={item['score']} ---")
    print(f"Fonte: {item['source']}")
    print(item["text"][:1200])
