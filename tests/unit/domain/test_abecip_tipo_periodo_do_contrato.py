"""ABECIP v2.7.0: o ``tipo_periodo`` da tabela por instituicao vem do contrato, nao da LLM.

Ate a v2.6.0 o campo era ``"string"`` e so saia preenchido quando a LLM escrevia
``periodo.tipo_periodo`` nos ``valores_por_segmento`` do layout. Ela esqueceu em cerca de
30% dos layouts (lote 23), e a linha do banco ia para o raw com ``tipo_periodo`` vazio. Com
o literal ``"mensal"`` no ``schema_saida`` a resolucao grava o valor em toda linha, como
ja fazia com ``funding``.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
from test_escopo_de_periodo import _candidato_com_saldo_na_coluna, _contexto

from document_processing.domain.contracts.schema import (
    apply_contract_literals,
    contract_literal_paths,
)
from document_processing.domain.fallback.candidate_validation import (
    FallbackCandidateValidationService,
)
from document_processing.domain.raw.tabular import abecip_rows

BANCOS = "financiamentos_imobiliarios.por_modalidade_e_instituicao"


def _contrato(versao: str) -> dict:
    caminho = Path(f"infra/minio-bootstrap/contracts/abecip/{versao}/contrato_semantico_abecip.json")
    return json.loads(caminho.read_text(encoding="utf-8"))


def _linha_de_banco(**periodo) -> dict:
    return {
        "periodo": periodo,
        "modalidade": "aquisicao",
        "instituicao_financeira": "CAIXA",
        "volume_mensal_milhoes": 10.0,
        "unidades_mensais": 100,
    }


@pytest.mark.parametrize(("versao", "esperado"), [("v2.6.0", None), ("v2.7.0", "mensal")])
def test_so_a_v2_7_0_fixa_o_tipo_de_periodo_da_tabela_por_instituicao(versao, esperado):
    literais = contract_literal_paths(_contrato(versao)["schema_saida"])
    assert literais.get(f"{BANCOS}.periodo.tipo_periodo") == esperado


def test_o_rotulo_do_mes_continua_vindo_do_documento():
    literais = contract_literal_paths(_contrato("v2.7.0")["schema_saida"])
    assert f"{BANCOS}.periodo.rotulo_publicado" not in literais


def test_linha_sem_tipo_de_periodo_sai_mensal_e_preserva_o_rotulo():
    # Mesmo passo da resolucao (resolve_schema): os literais do contrato entram depois dos valores.
    contrato = _contrato("v2.7.0")
    schema = copy.deepcopy(contrato["schema_saida"])
    schema["financiamentos_imobiliarios"]["por_modalidade_e_instituicao"] = [
        _linha_de_banco(rotulo_publicado="JUL/2026"),
        _linha_de_banco(rotulo_publicado="JUL/2026", tipo_periodo=None),
    ]
    resolvido = apply_contract_literals(schema, contrato["schema_saida"])

    linhas = resolvido["financiamentos_imobiliarios"]["por_modalidade_e_instituicao"]
    assert [linha["periodo"] for linha in linhas] == [
        {"rotulo_publicado": "JUL/2026", "tipo_periodo": "mensal"},
        {"rotulo_publicado": "JUL/2026", "tipo_periodo": "mensal"},
    ]
    assert {linha["funding"] for linha in linhas} == {"sbpe"}


def test_o_valor_do_contrato_vence_o_que_a_llm_escrever():
    contrato = _contrato("v2.7.0")
    schema = copy.deepcopy(contrato["schema_saida"])
    schema["financiamentos_imobiliarios"]["por_modalidade_e_instituicao"] = [
        _linha_de_banco(rotulo_publicado="JUL/2026", tipo_periodo="acumulado_ano"),
    ]
    resolvido = apply_contract_literals(schema, contrato["schema_saida"])
    assert resolvido["financiamentos_imobiliarios"]["por_modalidade_e_instituicao"][0]["periodo"]["tipo_periodo"] == "mensal"


def test_a_linha_do_raw_recebe_o_tipo_de_periodo():
    contrato = _contrato("v2.7.0")
    schema = {
        "financiamentos_imobiliarios": {
            "serie_mensal_sbpe": [{"ano": 2026, "periodo": {"rotulo_publicado": "Jul"}, "volume_financiado_milhoes": 1.0}],
            "serie_historica_anual": [{"ano": 2025, "periodo": {"rotulo_publicado": "2025"}, "volume_financiado_milhoes": 1.0}],
            "por_modalidade_e_instituicao": [_linha_de_banco(rotulo_publicado="JUL/2026")],
        },
    }
    resolvido = apply_contract_literals(schema, contrato["schema_saida"])

    bancos = [
        linha
        for linhas in abecip_rows(resolvido, {"competencia_referencia": "2026-07"}).values()
        for linha in linhas
        if linha.get("instituicao_financeira") == "CAIXA"
    ]
    assert bancos
    assert {(linha["periodo_rotulo"], linha["tipo_periodo"]) for linha in bancos} == {("JUL/2026", "mensal")}


@pytest.mark.parametrize("valores", [{"modalidade": "aquisicao"}, {"modalidade": "aquisicao", "periodo.tipo_periodo": "mensal"}])
def test_o_validador_aceita_o_layout_com_ou_sem_o_tipo_de_periodo(valores):
    candidato = _candidato_com_saldo_na_coluna(2)
    for fonte in candidato["mapeamento_canonico"][BANCOS]["fontes"]:
        fonte["valores_por_segmento"] = {**valores, "modalidade": fonte["valores_por_segmento"]["modalidade"]}
    contexto = _contexto("v2.7.0")
    # Sem o periodo do documento o validador pula o escopo das series (dois anos), que tem teste proprio
    # em test_escopo_de_periodo; aqui so interessa a tabela por instituicao.
    contexto["identidade_documento"] = {**contexto["identidade_documento"], "periodo": None}
    FallbackCandidateValidationService().validate_candidate_layout(candidato, contexto)
