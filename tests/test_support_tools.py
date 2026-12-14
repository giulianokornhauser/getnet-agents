from app.tools.support_tools import diagnose_terminal, lookup_sales


def test_lookup_sales_returns_demo_sale_for_yesterday():
    result = lookup_sales("cliente1988")

    assert result["found"] is True
    assert result["demo_data"] is True
    assert result["sales"]
    assert result["sales"][0]["amount"] == 245.90


def test_lookup_sales_returns_empty_for_unknown_user():
    result = lookup_sales("usuario-sem-dados")

    assert result["found"] is False
    assert result["sales"] == []


def test_diagnose_terminal_detects_connectivity_issue():
    result = diagnose_terminal("Minha maquininha não conecta à internet")

    assert result["category"] == "conectividade"
    assert len(result["steps"]) >= 1
    assert "demonstração" in result["notice"]