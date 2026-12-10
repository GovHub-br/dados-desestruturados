from __future__ import annotations

import sys
from pathlib import Path

import pytest
from docling_pipeline.config import parse_args
from docling_pipeline.ocr import build_ocr_options, model_directory, prepare_ocr, rapidocr_params


def test_cli_profile_can_be_changed_without_editing_the_runner_environment(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DOCLING_OCR_PROFILE", "rapidocr-v4-torch")
    monkeypatch.setattr(
        sys, "argv", ["pipeline", "sample.pdf", "--ocr-profile", "rapidocr-v5-latin", "--no-do-ocr"]
    )
    config = parse_args()
    assert config.ocr_profile == "rapidocr-v5-latin"
    assert config.do_ocr is False


def test_invalid_profile_does_not_silently_select_another_engine():
    with pytest.raises(ValueError, match="Unknown OCR profile"):
        rapidocr_params("typo")


def test_auto_does_not_load_an_ocr_or_require_docling(monkeypatch):
    monkeypatch.setitem(sys.modules, "rapidocr", None)
    assert rapidocr_params("auto") == {}
    assert build_ocr_options("auto") is None
    assert prepare_ocr("auto")["status"] == "automatic_selection_not_preloaded"


def test_cache_uses_the_same_location_during_update_and_extraction(monkeypatch, tmp_path):
    monkeypatch.delenv("DOCLING_OCR_MODEL_DIR", raising=False)
    monkeypatch.setenv("HF_HOME", str(tmp_path / "cache"))
    assert model_directory() == tmp_path / "cache" / "rapidocr"
    monkeypatch.setenv("DOCLING_OCR_MODEL_DIR", str(tmp_path / "explicit"))
    assert model_directory() == tmp_path / "explicit"


def test_profile_overrides_old_checkpoints_and_dictionary_from_docling_cache(monkeypatch, tmp_path):
    pytest.importorskip("rapidocr")
    monkeypatch.setenv("DOCLING_OCR_MODEL_DIR", str(tmp_path))
    params = rapidocr_params("rapidocr-v5-latin")
    assert params["Rec.lang_type"].value == "latin"
    assert params["Rec.ocr_version"].value == "PP-OCRv5"
    assert params["Rec.rec_keys_path"] is None
    for stage in ("Det", "Cls", "Rec"):
        assert params[f"{stage}.model_path"] is None
        assert params[f"{stage}.engine_type"].value == "onnxruntime"
    assert params["Det.ocr_version"].value == "PP-OCRv4"
    assert Path(params["Global.model_root_dir"]) == tmp_path


def test_legacy_profile_is_torch_even_when_onnx_is_installed(monkeypatch, tmp_path):
    pytest.importorskip("rapidocr")
    monkeypatch.setenv("DOCLING_OCR_MODEL_DIR", str(tmp_path / "fresh-cache"))
    params = rapidocr_params("rapidocr-v4-torch")
    assert (tmp_path / "fresh-cache").is_dir()
    for stage in ("Det", "Cls", "Rec"):
        assert params[f"{stage}.engine_type"].value == "torch"
        assert params[f"{stage}.ocr_version"].value == "PP-OCRv4"
    assert params["Rec.lang_type"].value == "ch"


@pytest.mark.parametrize("profile", ["rapidocr-v5-latin", "rapidocr-v4-torch"])
def test_upside_down_classifier_stays_off(profile, monkeypatch, tmp_path):
    # It rotates short upright crops: "Jul" came out as "inc" and "6.099" as "660'9".
    pytest.importorskip("rapidocr")
    pytest.importorskip("docling.datamodel.pipeline_options")
    monkeypatch.setenv("DOCLING_OCR_MODEL_DIR", str(tmp_path))
    assert build_ocr_options(profile).use_cls is False


def test_real_docling_adapter_does_not_replace_latin_model_with_artifacts_v4(monkeypatch, tmp_path):
    rapidocr = pytest.importorskip("rapidocr")
    adapter = pytest.importorskip("docling.models.stages.ocr.rapid_ocr_model")
    from docling.datamodel.accelerator_options import AcceleratorOptions

    captured = {}

    def capture(*, params):
        captured.update(params)
        return object()

    monkeypatch.setattr(rapidocr, "RapidOCR", capture)
    monkeypatch.setenv("DOCLING_OCR_MODEL_DIR", str(tmp_path / "models"))
    options = build_ocr_options("rapidocr-v5-latin")
    # Docling fills in v4 checkpoint/dictionary paths from artifacts_path.
    # Our explicit params must override them before RapidOCR is constructed.
    adapter.RapidOcrModel(
        enabled=True,
        artifacts_path=tmp_path / "old-cache",
        options=options,
        accelerator_options=AcceleratorOptions(device="cpu", num_threads=2),
    )
    assert captured["Rec.rec_keys_path"] is None
    assert captured["Rec.model_path"] is None
    assert captured["Rec.lang_type"].value == "latin"
    assert captured["Rec.ocr_version"].value == "PP-OCRv5"
    assert captured["Rec.engine_type"].value == "onnxruntime"
