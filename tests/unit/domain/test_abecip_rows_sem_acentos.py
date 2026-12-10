"""Nome de banco sem acento no raw da ABECIP.

Os meses antigos do raw usam ``ITAU UNIBANCO`` e ``BANPARA``; o fluxo novo gravava ``ITAÚ`` e ``BANPARÁ``, e o OCR
de 2025-11 leu ``ITAÙ`` (acento grave) na tabela de aquisicao. Sem normalizar, o mesmo banco teria varias grafias.
"""

from __future__ import annotations

import pytest

from document_processing.domain.raw.tabular import abecip_rows, sem_acentos


def _schema(instituicao):
    return {
        "financiamentos_imobiliarios": {
            "serie_mensal_sbpe": [
                {"ano": 2026, "mes": "Jan", "unidades_financiadas": 1, "volume_financiado_milhoes": 2},
            ],
            "serie_historica_anual": [{"ano": 2025, "unidades_financiadas": 3, "volume_financiado_milhoes": 4}],
            "por_modalidade_e_instituicao": [
                {
                    "periodo": {"rotulo_publicado": "AGO/2026", "tipo_periodo": "mes"},
                    "modalidade": "aquisicao",
                    "instituicao_financeira": instituicao,
                    "volume_mensal_milhoes": 5,
                    "unidades_mensais": 6,
                    "volume_acumulado_ano_milhoes": 7,
                    "unidades_acumuladas_ano": 8,
                },
            ],
        },
        "poupanca_sbpe": {"saldos_mensais": [], "captacoes_liquidas_mensais": []},
    }


@pytest.mark.parametrize(
    ("lido", "esperado"),
    [
        ("ITAÚ UNIBANCO", "ITAU UNIBANCO"),
        ("ITAÙ UNIBANCO", "ITAU UNIBANCO"),
        ("ITAU UNIBANCO", "ITAU UNIBANCO"),
        ("BANPARÁ", "BANPARA"),
        ("CAIXA", "CAIXA"),
        (None, None),
    ],
)
def test_nome_do_banco_sai_sem_acento(lido, esperado):
    linhas = abecip_rows(_schema(lido), {"competencia_referencia": "2026-08"})["financiamentos_por_instituicao"]

    assert [linha["instituicao_financeira"] for linha in linhas] == [esperado]


def test_demais_campos_da_linha_nao_mudam():
    base = {"competencia_referencia": "2026-08", "entidade": "ABECIP"}
    linha = abecip_rows(_schema("ITAÚ UNIBANCO"), base)["financiamentos_por_instituicao"][0]

    assert linha == {
        **base,
        "periodo_rotulo": "AGO/2026",
        "tipo_periodo": "mes",
        "modalidade": "aquisicao",
        "instituicao_financeira": "ITAU UNIBANCO",
        "volume_mensal_milhoes": 5,
        "unidades_mensais": 6,
        "volume_acumulado_ano_milhoes": 7,
        "unidades_acumuladas_ano": 8,
    }


def test_sem_acentos_deixa_passar_o_que_nao_e_texto():
    assert sem_acentos(12.5) == 12.5
    assert sem_acentos(None) is None
    assert sem_acentos("") == ""
