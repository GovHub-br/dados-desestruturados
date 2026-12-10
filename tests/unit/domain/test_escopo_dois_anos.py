"""Escopo ``ano_de_referencia_e_anterior``: a serie traz os dois anos publicados, cada linha no seu.

O boletim publica um grupo de colunas por ano. Cada fonte declara o ano que grava, e o
cabecalho da coluna (ou a contagem de meses, se o ano se perdeu) tem de confirmar.
"""

from __future__ import annotations

import pytest

from document_processing.domain.fallback.table_row_ranges import period_scope_problems
from document_processing.domain.raw.tabular import _year_month

SALDOS = "poupanca_sbpe.saldos_mensais"
MESES = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]


def _tabela(cabecalho: list[str]) -> dict:
    return {"schema": cabecalho, "rows": [[m, f"75{i}.496", f"76{i}.745" if i < 5 else ""] for i, m in enumerate(MESES)]}


def _fonte(coluna: int, ano: int | None) -> dict:
    fonte = {
        "arquivo_origem": "tables/table003.json",
        "campos": [
            {"caminho_saida": "periodo.rotulo_publicado", "indice_coluna": 0},
            {"caminho_saida": "saldo_milhoes", "indice_coluna": coluna, "tipo": "numero"},
        ],
    }
    if ano is not None:
        fonte["valores_por_segmento"] = {"ano": ano}
    return fonte


def _problemas(fontes: list[dict], cabecalho: list[str]) -> list[str]:
    return period_scope_problems(
        {SALDOS: {"tipo_origem": "linhas_de_tabelas", "fontes": fontes}},
        {"tables/table003.json": _tabela(cabecalho)},
        {SALDOS: "ano_de_referencia_e_anterior"},
        "2026-05",
    )


COM_ANO = ["Meses.", "2025.Saldo", "2026..Saldo"]
SEM_ANO = ["Meses.", "Saldo", "Saldo"]


@pytest.mark.parametrize("cabecalho", [COM_ANO, SEM_ANO])
def test_uma_fonte_por_ano_passa(cabecalho):
    assert _problemas([_fonte(1, 2025), _fonte(2, 2026)], cabecalho) == []


@pytest.mark.parametrize("cabecalho", [COM_ANO, SEM_ANO])
def test_anos_trocados_sao_recusados(cabecalho):
    assert len(_problemas([_fonte(1, 2026), _fonte(2, 2025)], cabecalho)) == 2


def test_so_o_ano_de_referencia_e_recusado():
    problemas = _problemas([_fonte(2, 2026)], COM_ANO)
    assert len(problemas) == 1 and "2025" in problemas[0]


def test_fonte_sem_ano_declarado_e_recusada():
    problemas = _problemas([_fonte(1, None), _fonte(2, 2026)], COM_ANO)
    assert len(problemas) == 1 and "valores_por_segmento.ano" in problemas[0]


def _com_ano_em_coluna(tabela: dict) -> list[str]:
    fonte = {
        "arquivo_origem": "tables/table003.json",
        "campos": [
            {"caminho_saida": "periodo.rotulo_publicado", "indice_coluna": 0},
            {"caminho_saida": "ano", "indice_coluna": 1, "tipo": "numero"},
            {"caminho_saida": "saldo_milhoes", "indice_coluna": 2, "tipo": "numero"},
        ],
    }
    return period_scope_problems(
        {SALDOS: {"tipo_origem": "linhas_de_tabelas", "fontes": [fonte]}},
        {"tables/table003.json": tabela},
        {SALDOS: "ano_de_referencia_e_anterior"},
        "2026-05",
    )


def test_ano_lido_de_coluna_de_valores_e_recusado():
    # o saldo no campo ano: o que a LLM fez em dois dos cinco PDFs do teste local
    problemas = _com_ano_em_coluna(_tabela(COM_ANO))
    assert len(problemas) == 1 and "nao tem anos" in problemas[0] and "valores_por_segmento.ano" in problemas[0]


def test_ano_lido_de_coluna_de_anos_passa():
    linhas = [[m, "2025", "1.0"] for m in MESES] + [[m, "2026", "2.0"] for m in MESES[:5]]
    assert _com_ano_em_coluna({"schema": ["Mes", "Ano", "Saldo"], "rows": linhas}) == []


def test_coluna_de_anos_com_um_ano_so_e_recusada():
    linhas = [[m, "2026", "2.0"] for m in MESES[:5]]
    problemas = _com_ano_em_coluna({"schema": ["Mes", "Ano", "Saldo"], "rows": linhas})
    assert len(problemas) == 1 and "so ha fonte para [2026]" in problemas[0]


def test_a_gravacao_mantem_o_ano_inteiro_declarado_na_linha():
    item = {"ano": 2025.0, "periodo": {"rotulo_publicado": "Jan"}}
    assert _year_month(item, "2026-05") == {"ano": 2025, "mes": "Jan"}
    assert isinstance(_year_month(item, "2026-05")["ano"], int)
