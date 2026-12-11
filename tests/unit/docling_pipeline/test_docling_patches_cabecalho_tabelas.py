"""Correcoes do cabecalho de tabelas no Docling, aplicadas por apply_docling_vlm_patches.py.

Casos reais: ABECIP 2026-03 p. 7 (correcao A, titulo de varias colunas realinhado para o
grupo vizinho) e ABECIP 2026-07 p. 7 (correcao B, faixa vazia no topo apaga a linha dos anos).
Os testes usam o trecho original das bibliotecas, sem instalar Docling.
"""

from __future__ import annotations

import importlib.util
import logging
from pathlib import Path
from types import SimpleNamespace

import pytest

SCRIPT = Path(__file__).resolve().parents[3] / "infra" / "airflow" / "scripts" / "apply_docling_vlm_patches.py"


def _patches():
    spec = importlib.util.spec_from_file_location("apply_docling_vlm_patches", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# Metodo de docling-ibm-models 3.13.2 (matching_post_processor.py), sem a docstring.
MATCHING_ORIGINAL = '''
class MatchingPostProcessor:
    def _log(self):
        return logging.getLogger("teste")

    def _get_good_bad_cells_in_column(self, table_cells, column, matches):
        good_table_cells = []
        bad_table_cells = []

        for cell in table_cells:
            if cell["column_id"] == column:
                table_cell_id = cell["cell_id"]

                bad_match = True
                allow_class = True

                for pdf_cell_id in matches:
                    # CHECK IF CELL CLASS TO BE VERIFIED HERE
                    if "cell_class" in cell:
                        if cell["cell_class"] <= 1:
                            allow_class = False
                    if allow_class:
                        match_list = matches[pdf_cell_id]
                        for match in match_list:
                            if match["table_cell_id"] == table_cell_id:
                                good_table_cells.append(cell)
                                bad_match = False
                if bad_match:
                    bad_table_cells.append(cell)

        return good_table_cells, bad_table_cells
'''


def _matching_class(source: str):
    namespace = {"logging": logging}
    exec(source, namespace)  # noqa: S102 - trecho fixo da biblioteca, copiado acima
    return namespace["MatchingPostProcessor"]()


def _cell(cell_id, column, cell_class, colspan=None):
    cell = {"cell_id": cell_id, "column_id": column, "cell_class": cell_class}
    if colspan is not None:
        cell["colspan_val"] = colspan
    return cell


def test_titulo_de_varias_colunas_ja_casado_nao_e_realinhado():
    # 2026-03: "Variacao do Saldo" (2026) ocupa as colunas 8-10, casou com o texto,
    # mas o TableFormer deu classe 1. Antes ia para "ruim" e era empurrado.
    processor = _matching_class(_patches().patch_matching_post_processor_source(MATCHING_ORIGINAL))
    titulo = _cell(7, 8, cell_class=1, colspan=3)
    numero = _cell(16, 8, cell_class=2)
    matches = {"12": [{"table_cell_id": 7}], "40": [{"table_cell_id": 16}]}

    good, bad = processor._get_good_bad_cells_in_column([titulo, numero], 8, matches)

    assert titulo in good and numero in good
    assert bad == []


def test_sem_a_correcao_o_titulo_e_tratado_como_ruim():
    processor = _matching_class(MATCHING_ORIGINAL)
    titulo = _cell(7, 8, cell_class=1, colspan=3)

    _, bad = processor._get_good_bad_cells_in_column([titulo], 8, {"12": [{"table_cell_id": 7}]})

    assert bad == [titulo]


@pytest.mark.parametrize(
    "cell, matches",
    [
        (_cell(3, 1, cell_class=1, colspan=1), {"5": [{"table_cell_id": 3}]}),  # uma coluna so
        (_cell(3, 1, cell_class=1), {"5": [{"table_cell_id": 3}]}),  # sem colspan
        (_cell(3, 1, cell_class=1, colspan=4), {"5": [{"table_cell_id": 99}]}),  # sem texto casado
    ],
)
def test_demais_celulas_ruins_continuam_ruins(cell, matches):
    processor = _matching_class(_patches().patch_matching_post_processor_source(MATCHING_ORIGINAL))

    good, bad = processor._get_good_bad_cells_in_column([cell], 1, matches)

    assert good == [] and bad == [cell]


def test_patch_do_matching_e_idempotente_e_falha_se_o_trecho_mudar():
    patches = _patches()
    uma_vez = patches.patch_matching_post_processor_source(MATCHING_ORIGINAL)

    assert patches.patch_matching_post_processor_source(uma_vez) == uma_vez
    with pytest.raises(RuntimeError):
        patches.patch_matching_post_processor_source("class Outra:\n    pass\n")


# Trechos de docling 2.95.0 (table_structure_model.py) usados como ancora.
TABLE_STRUCTURE_ORIGINAL = """import logging

_log = logging.getLogger(__name__)


class TableStructureModel:
    def boxes(self, page):
        return [
            [
                            round(cluster.bbox.l) * self.scale,
                            round(cluster.bbox.t) * self.scale,
            ]
            for cluster in page.predictions.layout.clusters
        ]
"""


class _Box:
    def __init__(self, top):
        self.t = top

    def to_bounding_box(self):
        return self

    def to_top_left_origin(self, page_height):
        return self


def _cluster(top, first_text_tops):
    cells = [SimpleNamespace(rect=_Box(t)) for t in first_text_tops]
    return SimpleNamespace(bbox=SimpleNamespace(t=top, l=49.0), cells=cells)


def _crop_top():
    source = _patches().patch_table_structure_model_source(TABLE_STRUCTURE_ORIGINAL)
    namespace = {}
    exec(source, namespace)  # noqa: S102 - trecho fixo da biblioteca, copiado acima
    return namespace["_table_crop_top"]


def test_faixa_vazia_grande_no_topo_e_cortada():
    # 2026-07: caixa do layout em 123,9; linha dos anos em 133,8 (9,9 pt de folga).
    crop_top = _crop_top()

    assert crop_top(_cluster(123.9, [133.8, 143.5, 154.0]), 842.0) == pytest.approx(131.8)


@pytest.mark.parametrize("folga", [0.0, 4.8, 5.7, 7.9])
def test_folga_pequena_nao_muda_o_recorte(folga):
    # 5,7 pt e a tabela da Pacaembu 2T26 p. 6: cortar ali mudava uma nota de rodape de linha.
    crop_top = _crop_top()

    assert crop_top(_cluster(132.3, [132.3 + folga]), 842.0) == 132.3


def test_tabela_sem_texto_mantem_o_recorte():
    assert _crop_top()(_cluster(300.0, []), 842.0) == 300.0


def test_patch_do_recorte_troca_so_o_topo_e_e_idempotente():
    patches = _patches()
    uma_vez = patches.patch_table_structure_model_source(TABLE_STRUCTURE_ORIGINAL)

    assert "round(_table_crop_top(cluster, page.size.height)) * self.scale" in uma_vez
    assert "round(cluster.bbox.l) * self.scale" in uma_vez
    assert patches.patch_table_structure_model_source(uma_vez) == uma_vez
