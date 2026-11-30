"""Run one OCR configuration without importing Docling.

Coordinates in the output are normalized, with origin at the top left.
Each invocation should run in a separate process to release model memory.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import resource
import threading
import time
from pathlib import Path

import psutil
from PIL import Image


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--engine",
        choices=[
            "rapid-v4",
            "rapid-v5-latin",
            "rapid-v5-server",
            "rapid-v5-server-latin",
            "rapid-v6-medium",
            "apple",
        ],
        required=True,
    )
    parser.add_argument("--input", type=Path, action="append", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--scale", type=float, default=1)
    parser.add_argument("--channel-order", choices=["bgr", "rgb"], default="bgr")
    parser.add_argument("--backend", choices=["onnxruntime", "torch"], default="onnxruntime")
    parser.add_argument("--memory-limit-mib", type=int, default=2048)
    args = parser.parse_args()

    process = psutil.Process()
    stop = threading.Event()
    peak = [process.memory_info().rss]

    def monitor() -> None:
        while not stop.wait(0.1):
            rss = process.memory_info().rss
            peak[0] = max(peak[0], rss)
            if rss > args.memory_limit_mib * 1024**2:
                args.output.parent.mkdir(parents=True, exist_ok=True)
                args.output.with_suffix(".aborted.json").write_text(
                    json.dumps(
                        {
                            "status": "aborted_memory_limit",
                            "rss_mib": rss / 1024**2,
                            "limit_mib": args.memory_limit_mib,
                        }
                    )
                    + "\n"
                )
                print(
                    f"OCR exceeded the configured memory limit: {rss / 1024**2:.1f} MiB", flush=True
                )
                os._exit(70)

    threading.Thread(target=monitor, daemon=True).start()
    started = time.perf_counter()
    params = {}
    if args.engine == "apple":
        from ocrmac import ocrmac
    else:
        from rapidocr import EngineType, LangDet, LangRec, ModelType, OCRVersion, RapidOCR

        backend = EngineType.TORCH if args.backend == "torch" else EngineType.ONNXRUNTIME
        if args.backend == "torch":
            import torch

            torch.set_num_threads(2)
            torch.set_num_interop_threads(1)

        params = {
            "Global.log_level": "warning",
            "EngineConfig.onnxruntime.intra_op_num_threads": 2,
            "EngineConfig.onnxruntime.inter_op_num_threads": 1,
            "Det.engine_type": backend,
            "Cls.engine_type": backend,
            "Rec.engine_type": backend,
            "Det.ocr_version": OCRVersion.PPOCRV4,
            "Cls.ocr_version": OCRVersion.PPOCRV4,
            "Rec.ocr_version": OCRVersion.PPOCRV4,
            "Det.model_type": ModelType.MOBILE,
            "Cls.model_type": ModelType.MOBILE,
            "Rec.model_type": ModelType.MOBILE,
            "Rec.lang_type": LangRec.CH,
        }
        if args.engine in {"rapid-v5-latin", "rapid-v5-server-latin"}:
            params.update({"Rec.ocr_version": OCRVersion.PPOCRV5, "Rec.lang_type": LangRec.LATIN})
        if args.engine in {"rapid-v5-server", "rapid-v5-server-latin"}:
            params.update(
                {"Det.ocr_version": OCRVersion.PPOCRV5, "Det.model_type": ModelType.SERVER}
            )
        if args.engine == "rapid-v5-server":
            params.update(
                {"Rec.ocr_version": OCRVersion.PPOCRV5, "Rec.model_type": ModelType.SERVER}
            )
        if args.engine == "rapid-v6-medium":
            params.update(
                {
                    "Det.ocr_version": OCRVersion.PPOCRV6,
                    "Rec.ocr_version": OCRVersion.PPOCRV6,
                    "Det.model_type": ModelType.MEDIUM,
                    "Rec.model_type": ModelType.MEDIUM,
                    "Det.lang_type": LangDet.CH,
                    "Rec.lang_type": LangRec.CH,
                }
            )
        engine = RapidOCR(params=params)
        params = {key: getattr(value, "value", value) for key, value in params.items()}

    initialized = time.perf_counter()
    report = {
        "engine": args.engine,
        "scale": args.scale,
        "channel_order": args.channel_order,
        "backend": args.backend if args.engine != "apple" else "vision",
        "params": params
        if params
        else {"recognition_level": "accurate", "languages": ["pt-BR", "en-US"]},
        "platform": platform.platform(),
        "python": platform.python_version(),
        "versions": {},
        "memory_limit_mib": args.memory_limit_mib,
        "status": "running",
        "initialization_seconds": initialized - started,
        "images": [],
    }
    for name in ["rapidocr", "onnxruntime", "ocrmac", "pillow", "torch", "pypdfium2"]:
        try:
            report["versions"][name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            continue
    for path in args.input:
        with Image.open(path) as original:
            image = original.convert("RGB")
        if args.scale != 1:
            image = image.resize(
                (round(image.width * args.scale), round(image.height * args.scale)),
                Image.Resampling.LANCZOS,
            )
        width, height = image.size
        before = time.perf_counter()
        if args.engine == "apple":
            annotations = ocrmac.OCR(
                image, recognition_level="accurate", language_preference=["pt-BR", "en-US"]
            ).recognize()
            tokens = []
            for text, confidence, (x, y, w, h) in annotations:
                tokens.append(
                    {
                        "text": text,
                        "confidence": float(confidence),
                        "bbox": [x, 1 - y - h, x + w, 1 - y],
                    }
                )
        else:
            import numpy as np

            array = np.asarray(image)
            if args.channel_order == "bgr":
                array = array[:, :, ::-1].copy()
            result = engine(array)
            tokens = []
            if result.txts is not None:
                for text, confidence, polygon in zip(result.txts, result.scores, result.boxes):
                    xs, ys = polygon[:, 0], polygon[:, 1]
                    tokens.append(
                        {
                            "text": text,
                            "confidence": float(confidence),
                            "bbox": [
                                float(min(xs) / width),
                                float(min(ys) / height),
                                float(max(xs) / width),
                                float(max(ys) / height),
                            ],
                        }
                    )
        record = {
            "input": str(path),
            "input_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "size": [width, height],
            "seconds": time.perf_counter() - before,
            "tokens": tokens,
        }
        report["images"].append(record)
        print(
            f"{args.engine} scale={args.scale} {path.name}: {len(tokens)} tokens, {record['seconds']:.2f}s",
            flush=True,
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    stop.set()
    maxrss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    report["peak_process_rss_mib"] = (
        max(peak[0], maxrss if platform.system() == "Darwin" else maxrss * 1024) / 1024**2
    )
    report["total_seconds"] = time.perf_counter() - started
    report["status"] = "completed"
    report["inference_seconds"] = sum(row["seconds"] for row in report["images"])
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(f"Peak process RSS: {report['peak_process_rss_mib']:.1f} MiB", flush=True)


if __name__ == "__main__":
    main()
