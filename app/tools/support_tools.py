from datetime import date, timedelta


# Dados fictícios apenas para desenvolvimento e demonstração.
_DEMO_SALES = {
    "cliente1988": [
        {
            "sale_id": "venda-demo-001",
            "date": (date.today() - timedelta(days=1)).isoformat(),
            "amount": 245.90,
            "status": "approved",
            "expected_deposit": (date.today() + timedelta(days=1)).isoformat(),
        },
        {
            "sale_id": "venda-demo-002",
            "date": (date.today() - timedelta(days=3)).isoformat(),
            "amount": 89.50,
            "status": "paid",
            "expected_deposit": None,
        },
    ]
}


def lookup_sales(user_id: str, sale_date: str | None = None) -> dict:
    """Consulta vendas fictícias do usuário, opcionalmente filtrando por data."""
    sales = _DEMO_SALES.get(user_id)

    if sales is None:
        return {
            "found": False,
            "user_id": user_id,
            "demo_data": True,
            "message": "Não há dados de demonstração para esse usuário.",
            "sales": [],
        }

    if sale_date:
        sales = [s for s in sales if s["date"] == sale_date]

    return {
        "found": bool(sales),
        "user_id": user_id,
        "demo_data": True,
        "sales": sales,
    }


def diagnose_terminal(issue: str) -> dict:
    """Retorna orientações gerais de diagnóstico para problemas comuns."""
    text = issue.casefold()

    if any(term in text for term in ("internet", "wi-fi", "wifi", "conexão", "conexao", "rede")):
        category = "conectividade"
        steps = [
            "Confira se o Wi-Fi está ativado na maquininha.",
            "Verifique se a rede selecionada e a senha estão corretas.",
            "Aproxime a maquininha do roteador e tente novamente.",
            "Se o problema continuar, reinicie a maquininha e o roteador.",
        ]
    elif any(term in text for term in ("recusa", "recusada", "declined", "negada", "não autorizada")):
        category = "transação recusada"
        steps = [
            "Confira se a mensagem ou o código exibido na tela informa o motivo.",
            "Peça ao portador que confirme os dados e consulte o banco emissor do cartão.",
            "Não repita cobranças sem confirmar primeiro se a transação anterior foi concluída.",
        ]
    elif any(term in text for term in ("erro", "falha", "travada", "travou", "não liga", "nao liga")):
        category = "erro ou funcionamento"
        steps = [
            "Anote a mensagem ou o código de erro exibido.",
            "Confira a carga e a conexão da maquininha.",
            "Reinicie o equipamento e tente novamente.",
            "Se o erro persistir, contate o suporte oficial e informe o código exibido.",
        ]
    else:
        category = "problema não identificado"
        steps = [
            "Descreva a mensagem ou o código exibido na maquininha.",
            "Informe quando o problema começou e quais passos já tentou.",
            "Se continuar, contate o suporte oficial da Getnet.",
        ]

    return {
        "category": category,
        "steps": steps,
        "notice": (
            "Orientações gerais de demonstração; não consultam o equipamento "
            "nem os sistemas reais da Getnet."
        ),
    }