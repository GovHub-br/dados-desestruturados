"""Rotulo da tabela por instituicao no raw da ABECIP vem do mes do boletim.

A tabela de bancos (p. 8) e imagem e o OCR erra letras do cabecalho: o PDF de maio/2026 traz ``MAI/2026`` e saiu
``MAl/2026`` (L minusculo); o de novembro/2025 traz ``NOV/2025`` e saiu ``Nov/2025``. A tabela e sempre a do mes
do boletim, entao o rotulo e montado a partir de ``competencia_referencia``.
"""

from __future__ import annotations

import pytest

from document_processing.domain.raw.tabular import abecip_rows


def _schema(rotulo, outras_linhas=()):
    linha = {
        "periodo": {"rotulo_publicado": rotulo, "tipo_periodo": "mensal"},
        "modalidade": "aquisicao",
        "instituicao_financeira": "CAIXA",
        "volume_mensal_milhoes": 5,
        "unidades_mensais": 6,
        "volume_acumulado_ano_milhoes": 7,
        "unidades_acumuladas_ano": 8,
    }
    return {
        "financiamentos_imobiliarios": {
            "serie_mensal_sbpe": [
                {"periodo": {"rotulo_publicado": "Jan"}, "ano": 2026, "unidades_financiadas": 1,
                 "volume_financiado_milhoes": 2},
            ],
            "serie_historica_anual": [{"ano": 2025, "unidades_financiadas": 3, "volume_financiado_milhoes": 4}],
            "por_modalidade_e_instituicao": [linha, *outras_linhas],
        },
        "poupanca_sbpe": {"saldos_mensais": [], "captacoes_liquidas_mensais": []},
    }


def _bancos(rotulo, competencia):
    return abecip_rows(_schema(rotulo), {"competencia_referencia": competencia})["financiamentos_por_instituicao"]


@pytest.mark.parametrize(
    ("lido", "competencia", "esperado"),
    [
        ("MAl/2026", "2026-05", "MAI/2026"),  # OCR leu I maiusculo como l
        ("Nov/2025", "2025-11", "NOV/2025"),  # OCR leu V como v
        ("JUL/2026", "2026-07", "JUL/2026"),  # rotulo ja certo continua igual
        ("JAN/2026", "2026-01", "JAN/2026"),
        ("DEZ/2025", "2025-12", "DEZ/2025"),
        (None, "2026-03", "MAR/2026"),  # sem rotulo lido
        ("", "2026-10", "OUT/2026"),
    ],
)
def test_rotulo_da_tabela_de_bancos_e_o_mes_do_boletim(lido, competencia, esperado):
    assert [linha["periodo_rotulo"] for linha in _bancos(lido, competencia)] == [esperado]


def test_rotulo_de_outro_ano_para_a_ingestao():
    with pytest.raises(ValueError, match="nao e do ano do boletim"):
        _bancos("MAI/2025", "2026-05")


def test_todas_as_linhas_de_bancos_recebem_o_mesmo_rotulo():
    outra = {"periodo": {"rotulo_publicado": "MAI/2026", "tipo_periodo": "mensal"}, "modalidade": "construcao",
             "instituicao_financeira": "BRADESCO"}
    linhas = abecip_rows(_schema("MAl/2026", [outra]), {"competencia_referencia": "2026-05"})

    assert [linha["periodo_rotulo"] for linha in linhas["financiamentos_por_instituicao"]] == ["MAI/2026", "MAI/2026"]


def test_so_o_rotulo_da_tabela_de_bancos_muda():
    base = {"competencia_referencia": "2026-05", "entidade": "ABECIP"}
    tabelas = abecip_rows(_schema("MAl/2026"), base)

    assert tabelas["financiamentos_por_instituicao"] == [{
        **base,
        "periodo_rotulo": "MAI/2026",
        "tipo_periodo": "mensal",
        "modalidade": "aquisicao",
        "instituicao_financeira": "CAIXA",
        "volume_mensal_milhoes": 5,
        "unidades_mensais": 6,
        "volume_acumulado_ano_milhoes": 7,
        "unidades_acumuladas_ano": 8,
    }]
    assert tabelas["financiamentos_sbpe_mensal"] == [
        {**base, "ano": 2026, "mes": "Jan", "unidades_financiadas": 1, "volume_financiado_milhoes": 2},
    ]
