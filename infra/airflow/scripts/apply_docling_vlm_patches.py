from __future__ import annotations

import importlib.util
from pathlib import Path


def _find_module_file(module_name: str) -> Path:
    spec = importlib.util.find_spec(module_name)
    if spec is None or spec.origin is None:
        raise RuntimeError(f"Modulo nao encontrado para patch: {module_name}")
    return Path(spec.origin)


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _write_text(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def _replace_once(content: str, old: str, new: str, *, file_label: str) -> str:
    if new in content:
        return content
    if old not in content:
        raise RuntimeError(f"Trecho esperado nao encontrado em {file_label}")
    return content.replace(old, new, 1)


def _patch_transformers_masking_utils() -> str:
    module_name = "transformers.masking_utils"
    path = _find_module_file(module_name)
    content = _read_text(path)

    content = _replace_once(
        content,
        "    past_key_values: Cache | None,\n    position_ids: torch.Tensor | None = None,\n",
        (
            "    past_key_values: Cache | None,\n"
            "    cache_position: torch.Tensor | None = None,\n"
            "    position_ids: torch.Tensor | None = None,\n"
        ),
        file_label=module_name,
    )

    _write_text(path, content)
    return str(path)


def _patch_transformers_rt_detr_v2() -> str:
    module_name = "transformers.models.rt_detr_v2.modeling_rt_detr_v2"
    path = _find_module_file(module_name)
    content = _read_text(path)

    original_block = """    pos_dim = embed_dim // 4
    omega = torch.arange(pos_dim, dtype=torch.float64, device=device) / pos_dim
    omega = 1.0 / temperature**omega  # (D/4,)

    grid_h = torch.arange(height, dtype=torch.float64, device=device)
    grid_w = torch.arange(width, dtype=torch.float64, device=device)
    grid_h, grid_w = torch.meshgrid(grid_h, grid_w, indexing="ij")  # (H, W) each
"""
    patched_block = """    pos_dim = embed_dim // 4
    device_type = torch.device(device).type if device is not None else None
    arange_dtype = torch.float32 if device_type == "mps" else torch.float64
    omega = torch.arange(pos_dim, dtype=arange_dtype, device=device) / pos_dim
    omega = 1.0 / temperature**omega  # (D/4,)

    grid_h = torch.arange(height, dtype=arange_dtype, device=device)
    grid_w = torch.arange(width, dtype=arange_dtype, device=device)
    grid_h, grid_w = torch.meshgrid(grid_h, grid_w, indexing="ij")  # (H, W) each
"""
    content = _replace_once(content, original_block, patched_block, file_label=module_name)
    content = _replace_once(
        content,
        "        pos_embed = torch.cat([torch.zeros(1, embed_dim, dtype=torch.float64, device=device), pos_embed], dim=0)\n",
        "        pos_embed = torch.cat([torch.zeros(1, embed_dim, dtype=arange_dtype, device=device), pos_embed], dim=0)\n",
        file_label=module_name,
    )

    _write_text(path, content)
    return str(path)


def _patch_docling_chart_extraction() -> str:
    module_name = "docling.models.stages.chart_extraction.granite_vision"
    path = _find_module_file(module_name)
    content = _read_text(path)

    helper = """

def _safe_model_max_length(raw_value: Any, default: int = 1024) -> int:
    \"\"\"Clamp tokenizer sentinel values before using them as generation limits.\"\"\"
    try:
        value = int(raw_value)
    except (TypeError, ValueError, OverflowError):
        return default
    if value <= 0 or value > default:
        return default
    return value
"""
    content = _replace_once(
        content,
        "_log = logging.getLogger(__name__)\n",
        f"_log = logging.getLogger(__name__)\n{helper}",
        file_label=module_name,
    )
    content = _replace_once(
        content,
        "                supported_devices=[AcceleratorDevice.CPU, AcceleratorDevice.CUDA],\n",
        (
            "                supported_devices=[\n"
            "                    AcceleratorDevice.CPU,\n"
            "                    AcceleratorDevice.CUDA,\n"
            "                    AcceleratorDevice.MPS,\n"
            "                ],\n"
        ),
        file_label=module_name,
    )
    content = _replace_once(
        content,
        "            self._load_model(artifacts_path)\n",
        "            self._load_model(artifacts_path)\n            if self.device == \"mps\":\n                self.elements_batch_size = 1\n",
        file_label=module_name,
    )
    content = _replace_once(
        content,
        "        self._model_max_length = self._processor.tokenizer.model_max_length\n",
        "        self._model_max_length = _safe_model_max_length(self._processor.tokenizer.model_max_length, default=1024)\n",
        file_label=module_name,
    )
    # Granite Vision 4.1 (ChartExtractionModelGraniteVisionV4) declara um
    # model_max_length sentinela; o teto efetivo e este default. Com 4096, um
    # grafico que entra em repeticao gera 4x mais linhas espurias e a extracao
    # fica ~3x mais lenta (Cury 2T26: 83s -> 260s), sem ganho nos demais
    # graficos. 1024 e o valor validado em producao no Mac Studio.
    content = _replace_once(
        content,
        "            self._model_max_length = self._processor.tokenizer.model_max_length\n",
        "            self._model_max_length = _safe_model_max_length(self._processor.tokenizer.model_max_length, default=1024)\n",
        file_label=module_name,
    )

    _write_text(path, content)
    return str(path)


def _patch_docling_table_structure() -> str:
    module_name = "docling.models.stages.table_structure.table_structure_model_granite_vision"
    path = _find_module_file(module_name)
    content = _read_text(path)

    helper = """

def _safe_model_max_length(raw_value: Any, default: int = 4096) -> int:
    \"\"\"Clamp tokenizer sentinel values before using them as generation limits.\"\"\"
    try:
        value = int(raw_value)
    except (TypeError, ValueError, OverflowError):
        return default
    if value <= 0 or value > default:
        return default
    return value
"""
    content = _replace_once(
        content,
        "_log = logging.getLogger(__name__)\n",
        f"_log = logging.getLogger(__name__)\n{helper}",
        file_label=module_name,
    )
    content = _replace_once(
        content,
        "                supported_devices=[AcceleratorDevice.CPU, AcceleratorDevice.CUDA],\n",
        (
            "                supported_devices=[\n"
            "                    AcceleratorDevice.CPU,\n"
            "                    AcceleratorDevice.CUDA,\n"
            "                    AcceleratorDevice.MPS,\n"
            "                ],\n"
        ),
        file_label=module_name,
    )
    content = _replace_once(
        content,
        "            self._model_max_length = self._processor.tokenizer.model_max_length\n",
        "            self._model_max_length = _safe_model_max_length(self._processor.tokenizer.model_max_length, default=4096)\n",
        file_label=module_name,
    )

    _write_text(path, content)
    return str(path)


# Correcao A (cell matching do TableFormer): um titulo que ocupa varias colunas e ja
# casou com o texto do PDF continua no lugar, mesmo com cell_class <= 1. Sem isso ele e
# realinhado pela mediana da primeira coluna e o texto cai na caixa do grupo vizinho
# (ABECIP 2026-03, p. 7: "Variacao do Saldo" de 2026 sobre as colunas de Captacao).
MATCHING_GOOD_CELLS_ORIGINAL = """                if bad_match:
                    bad_table_cells.append(cell)

        return good_table_cells, bad_table_cells
"""
MATCHING_GOOD_CELLS_PATCHED = """                if bad_match:
                    bad_table_cells.append(cell)

        # ocr-cidades: titulo de varias colunas ja casado com texto nao e realinhado.
        matched_cell_ids = {
            match["table_cell_id"]
            for match_list in matches.values()
            for match in match_list
        }
        kept_cells = [
            cell
            for cell in bad_table_cells
            if (cell.get("colspan_val") or 1) > 1 and cell["cell_id"] in matched_cell_ids
        ]
        if kept_cells:
            good_table_cells = good_table_cells + kept_cells
            bad_table_cells = [cell for cell in bad_table_cells if cell not in kept_cells]

        return good_table_cells, bad_table_cells
"""


def patch_matching_post_processor_source(content: str) -> str:
    return _replace_once(
        content,
        MATCHING_GOOD_CELLS_ORIGINAL,
        MATCHING_GOOD_CELLS_PATCHED,
        file_label="docling_ibm_models matching_post_processor",
    )


def _patch_tableformer_matching() -> str:
    module_name = "docling_ibm_models.tableformer.data_management.matching_post_processor"
    path = _find_module_file(module_name)
    _write_text(path, patch_matching_post_processor_source(_read_text(path)))
    return str(path)


# Correcao B (recorte da tabela para o TableFormer): quando a caixa do layout comeca 8 pt
# ou mais acima do primeiro texto da tabela, o recorte desce ate 2 pt acima desse texto.
# Com a faixa vazia no topo, o TableFormer cria uma linha vazia no lugar da linha dos anos
# (ABECIP 2026-07, p. 7: "2025" e "2026" somem do cabecalho). Com limite de 4 pt, uma
# nota de rodape da Pacaembu 2T26 mudava de linha; com 8 pt, so as tabelas com o defeito
# mudam. A caixa do layout (e a posicao da tabela no documento) nao e alterada.
TABLE_CROP_HELPER_ANCHOR = "_log = logging.getLogger(__name__)\n"
TABLE_CROP_HELPER = """_log = logging.getLogger(__name__)

_TABLE_TOP_GAP_LIMIT = 8.0
_TABLE_TOP_PADDING = 2.0


def _table_crop_top(cluster, page_height):
    \"\"\"ocr-cidades: topo do recorte enviado ao TableFormer, sem a faixa vazia do layout.\"\"\"
    top = cluster.bbox.t
    if not cluster.cells:
        return top
    first_text = min(
        cell.rect.to_bounding_box().to_top_left_origin(page_height).t
        for cell in cluster.cells
    )
    if first_text - top >= _TABLE_TOP_GAP_LIMIT:
        return first_text - _TABLE_TOP_PADDING
    return top
"""
TABLE_CROP_TOP_ORIGINAL = "                            round(cluster.bbox.t) * self.scale,\n"
TABLE_CROP_TOP_PATCHED = (
    "                            round(_table_crop_top(cluster, page.size.height)) * self.scale,\n"
)


def patch_table_structure_model_source(content: str) -> str:
    label = "docling table_structure_model"
    content = _replace_once(content, TABLE_CROP_HELPER_ANCHOR, TABLE_CROP_HELPER, file_label=label)
    return _replace_once(content, TABLE_CROP_TOP_ORIGINAL, TABLE_CROP_TOP_PATCHED, file_label=label)


def _patch_tableformer_crop() -> str:
    module_name = "docling.models.stages.table_structure.table_structure_model"
    path = _find_module_file(module_name)
    _write_text(path, patch_table_structure_model_source(_read_text(path)))
    return str(path)


def main() -> None:
    patched_files = [
        _patch_transformers_masking_utils(),
        _patch_transformers_rt_detr_v2(),
        _patch_docling_chart_extraction(),
        _patch_docling_table_structure(),
        _patch_tableformer_matching(),
        _patch_tableformer_crop(),
    ]
    print("Applied VLM compatibility patches:")
    for patched in patched_files:
        print(f" - {patched}")


if __name__ == "__main__":
    main()
