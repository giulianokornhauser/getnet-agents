import json
from datetime import date, timedelta

from app.llm import chat
from app.tools.support_tools import diagnose_terminal, lookup_sales


def _needs_sales_lookup(message: str) -> bool:
    text = message.casefold()
    terms = (
        "quando cai",
        "quando será depositado",
        "quando sera depositado",
        "depósito",
        "deposito",
        "recebimento",
        "venda de ontem",
        "vendas de ontem",
        "status da venda",
        "money from",
        "deposited",
        "yesterday's sales",
        "payout",
    )
    return any(term in text for term in terms)


def _needs_terminal_diagnosis(message: str) -> bool:
    text = message.casefold()
    terms = (
        "maquininha",
        "máquina",
        "maquina",
        "internet",
        "wi-fi",
        "wifi",
        "erro",
        "recus",
        "decline",
        "card machine",
        "terminal",
    )
    return any(term in text for term in terms)


def _format_sales(result: dict, sale_date: str | None) -> str:
    if not result.get("found"):
        quando = f" em {sale_date}" if sale_date else ""
        return (
            f"Não encontrei vendas{quando} nos dados de demonstração para este usuário. "
            "Se precisar, contate o suporte oficial da Getnet."
        )

    linhas = ["Encontrei estas vendas (dados de demonstração, não reais):"]
    for s in result["sales"]:
        deposito = s["expected_deposit"] or "ainda sem previsão"
        linhas.append(
            f"- Venda {s['sale_id']} em {s['date']}: R$ {s['amount']:.2f}, "
            f"status {s['status']}, depósito previsto: {deposito}."
        )
    return "\n".join(linhas)


def answer_support(message: str, user_id: str) -> dict:
    """Executa as tools de suporte apropriadas e redige uma resposta."""
    tool_results = []
    sales_text = None

    if _needs_sales_lookup(message):
        text = message.casefold()
        sale_date = None
        if "ontem" in text or "yesterday" in text:
            sale_date = (date.today() - timedelta(days=1)).isoformat()
        sales_result = lookup_sales(user_id, sale_date)
        sales_text = _format_sales(sales_result, sale_date)
        tool_results.append({"tool": "lookup_sales", "result": sales_result})

    if _needs_terminal_diagnosis(message):
        tool_results.append({
            "tool": "diagnose_terminal",
            "result": diagnose_terminal(message),
        })

    # Consulta só de vendas: resposta determinística, sem passar pelo LLM.
    if sales_text and len(tool_results) == 1:
        return {
            "response": sales_text,
            "tools_used": ["lookup_sales"],
            "demo_data": True,
        }

    if not tool_results:
        tool_results.append({
            "tool": "no_tool_matched",
            "result": {
                "message": (
                    "Não foi possível identificar qual consulta de suporte é necessária. "
                    "Peça mais detalhes ao usuário."
                )
            },
        })

    prompt = f"""
Responda à mensagem do usuário usando somente os resultados das ferramentas abaixo.
Não invente status de vendas, datas, valores ou diagnósticos.
Se os dados forem de demonstração, deixe isso explícito.
Se não houver dados ou a ferramenta não puder resolver o caso, explique a limitação
e recomende contatar o suporte oficial da Getnet.
Se "found" for true, use os dados de "sales" (valor, status e expected_deposit) na resposta.
Todas as datas já estão no formato AAAA-MM-DD.
Responda de forma direta e curta, sem saudação formal, sem assinatura e sem espaços reservados como "[Seu Nome]".
Responda no mesmo idioma da mensagem do usuário.

Mensagem do usuário:
{message}

Resultados das ferramentas:
{json.dumps(tool_results, ensure_ascii=False, indent=2)}
""".strip()

    response = chat(
        system="Você é um agente de suporte. Seja claro, cauteloso e não invente informações.",
        user=prompt,
        temperature=0.1,
    )

    return {
        "response": response,
        "tools_used": [item["tool"] for item in tool_results],
        "demo_data": any(
            item["result"].get("demo_data", False)
            for item in tool_results
            if isinstance(item.get("result"), dict)
        ),
    }