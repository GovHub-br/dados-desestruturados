"""Explicit OCR profiles shared by Docling and the runner preflight.

The prepare_ocr CLI loads only OCR engines, not the PDF/layout/chart pipeline.
"""

from __future__ import annotations

import os
from pathlib import Path

DEFAULT_OCR_PROFILE = "rapidocr-v5-latin"
OCR_PROFILES = (DEFAULT_OCR_PROFILE, "rapidocr-v4-torch", "auto")


def selected_ocr_profile() -> str:
    profile = os.getenv("DOCLING_OCR_PROFILE", DEFAULT_OCR_PROFILE)
    if profile not in OCR_PROFILES:
        raise ValueError(f"Invalid DOCLING_OCR_PROFILE={profile!r}; expected one of {OCR_PROFILES}")
    return profile


def model_directory() -> Path:
    explicit = os.getenv("DOCLING_OCR_MODEL_DIR")
    if explicit:
        return Path(explicit).expanduser().resolve()
    cache = Path(os.getenv("HF_HOME", str(Path.home() / ".cache" / "huggingface")))
    return (cache.expanduser() / "rapidocr").resolve()


def rapidocr_params(profile: str) -> dict:
    if profile not in OCR_PROFILES:
        raise ValueError(f"Unknown OCR profile: {profile}")
    if profile == "auto":
        return {}
    cache = model_directory()
    # RapidOCR's ONNX backend requires the root directory to exist before it
    # downloads anything. A fresh runner/cache must work on its first update.
    cache.mkdir(parents=True, exist_ok=True)
    from rapidocr import EngineType, LangCls, LangDet, LangRec, ModelType, OCRVersion

    backend = EngineType.ONNXRUNTIME if profile == DEFAULT_OCR_PROFILE else EngineType.TORCH
    params = {
        "Global.model_root_dir": str(cache),
        "EngineConfig.onnxruntime.intra_op_num_threads": 2,
        "EngineConfig.onnxruntime.inter_op_num_threads": 1,
        "EngineConfig.onnxruntime.use_coreml": False,
        "EngineConfig.onnxruntime.use_cuda": False,
        "EngineConfig.onnxruntime.use_dml": False,
        "EngineConfig.torch.use_cuda": False,
        "EngineConfig.torch.use_mps": False,
        # Override Docling artifacts_path defaults too: a v4 dictionary or
        # checkpoint must never be applied to the v5 Latin recognizer.
        "Global.font_path": None,
        "Rec.rec_keys_path": None,
    }
    for stage in ("Det", "Cls", "Rec"):
        params.update(
            {
                f"{stage}.engine_type": backend,
                f"{stage}.model_type": ModelType.MOBILE,
                f"{stage}.ocr_version": OCRVersion.PPOCRV4,
                f"{stage}.model_path": None,
            }
        )
    params.update(
        {"Det.lang_type": LangDet.CH, "Cls.lang_type": LangCls.CH, "Rec.lang_type": LangRec.CH}
    )
    if profile == DEFAULT_OCR_PROFILE:
        params.update({"Rec.ocr_version": OCRVersion.PPOCRV5, "Rec.lang_type": LangRec.LATIN})
    return params


def build_ocr_options(profile: str):
    if profile == "auto":
        return None
    from docling.datamodel.pipeline_options import RapidOcrOptions

    return RapidOcrOptions(
        backend="onnxruntime" if profile == DEFAULT_OCR_PROFILE else "torch",
        # The 180-degree classifier flips short upright crops: "Jul" is read as "inc".
        use_cls=False,
        rapidocr_params=rapidocr_params(profile),
    )


def prepare_ocr(profile: str) -> dict:
    """Download and load the selected OCR checkpoints, failing on errors."""
    if profile == "auto":
        return {"profile": profile, "status": "automatic_selection_not_preloaded"}
    from rapidocr import RapidOCR

    # Use exactly the options supplied through Docling's adapter in extraction.
    # No layout, TableFormer, charts, LLM, or PDF conversion is loaded here.
    params = rapidocr_params(profile)
    engine = RapidOCR(params=params)
    del engine
    return {"profile": profile, "status": "loaded", "model_directory": str(model_directory())}
