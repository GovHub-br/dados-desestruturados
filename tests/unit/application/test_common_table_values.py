"""Valores comuns de uma colecao devem sobreviver a resolucao de suas fontes."""

import json
from copy import deepcopy

import pytest

from document_processing.application.use_cases.resolution.resolve_schema import ResolveSchemaUseCase


@pytest.fixture
def resolve(tmp_path):
    table = tmp_path / "table.json"
    table.write_text(json.dumps({"rows": [["A", "10"], ["B", "20"]]}))

    def run(mapping):
        original = deepcopy(mapping)
        result = ResolveSchemaUseCase().resolve_canonical_mapping(
            {
                "contrato_semantico": {
                    "schema_saida": {
                        "registros": [
                            {
                                "nome": "string",
                                "valor": "number",
                                "contexto": {"rotulo": "string", "tipo": "string"},
                            }
                        ]
                    },
                },
                "layout_signature": {"mapeamento_canonico": {"registros": mapping}},
                "extraction_root": str(tmp_path),
                "manifest": {},
            },
            {"status_compatibilidade": {"status": "compativel"}},
        )
        assert mapping == original, "A assinatura recebida nao pode ser modificada"
        return result["schema_saida"]["registros"]

    return run


def source(**extra):
    return {
        "arquivo_origem": "table.json",
        "campos": [
            {"caminho_saida": "nome", "indice_coluna": 0},
            {"caminho_saida": "valor", "indice_coluna": 1, "tipo": "numero"},
        ],
        **extra,
    }


@pytest.mark.parametrize(
    "common",
    [
        {"contexto.rotulo": "comum", "contexto.tipo": "observado"},
        {"contexto": {"rotulo": "comum", "tipo": "observado"}},
    ],
)
def test_valores_comuns_sao_aplicados_a_todas_as_fontes(resolve, common):
    rows = resolve(
        {
            "tipo_origem": "linhas_de_tabelas",
            "valores_fixos": common,
            "fontes": [source(), source()],
        }
    )
    assert [row["nome"] for row in rows] == ["A", "B", "A", "B"]
    assert [row["valor"] for row in rows] == [10, 20, 10, 20]
    assert all(row["contexto"] == {"rotulo": "comum", "tipo": "observado"} for row in rows)


def test_fonte_e_segmento_prevalecem_sem_perder_campos_comuns(resolve):
    rows = resolve(
        {
            "tipo_origem": "linhas_de_tabelas",
            "valores_fixos": {"contexto": {"rotulo": "comum", "tipo": "observado"}},
            "fontes": [
                source(valores_fixos={"contexto.rotulo": "fonte fixa"}),
                source(
                    valores_fixos={"contexto.rotulo": "fonte fixa"},
                    valores_por_segmento={"contexto": {"rotulo": "fonte"}},
                    segmentos=[
                        {"linha_inicial": 0, "linha_final": 0},
                        {
                            "linha_inicial": 1,
                            "linha_final": 1,
                            "valores_por_segmento": {"contexto.rotulo": "segmento"},
                        },
                    ],
                ),
            ],
        }
    )
    assert [row["contexto"]["rotulo"] for row in rows] == [
        "fonte fixa",
        "fonte fixa",
        "fonte",
        "segmento",
    ]
    assert all(row["contexto"]["tipo"] == "observado" for row in rows)


@pytest.mark.parametrize("multiple", [True, False])
def test_assinatura_antiga_sem_valores_comuns_preserva_o_resultado(resolve, multiple):
    entry = source(valores_por_segmento={"contexto.rotulo": "legado"})
    mapping = (
        {"tipo_origem": "linhas_de_tabelas", "fontes": [entry]}
        if multiple
        else {"tipo_origem": "linhas_de_tabela", **entry}
    )
    rows = resolve(mapping)
    assert [(row["nome"], row["valor"], row["contexto"]["rotulo"]) for row in rows] == [
        ("A", 10, "legado"),
        ("B", 20, "legado"),
    ]
