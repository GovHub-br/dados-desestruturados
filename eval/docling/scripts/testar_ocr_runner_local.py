"""Send a local PDF sample through the project client; keep all results local.

No Airflow/MinIO/RustFS writes or downstream DAGs. The manifest contains PDF
paths relative to itself, plus SHA256. Run one remote extraction at a time.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from document_processing.infrastructure.docling.docling_gateway import DoclingPipelineClient  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifesto", type=Path, required=True)
    parser.add_argument("--saida", type=Path, required=True)
    parser.add_argument("--runner", required=True)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--timeout", type=int, default=1800)
    parser.add_argument("--chart-extraction", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument(
        "--llm-text-extraction", action=argparse.BooleanOptionalAction, default=True
    )
    args = parser.parse_args()
    os.environ["DOCLING_RUNNER_BASE_URL"] = args.runner
    os.environ["DOCLING_RUNNER_EXECUTION_TIMEOUT_SECONDS"] = str(args.timeout)
    os.environ["DOCLING_RUNNER_TIMEOUT_SECONDS"] = str(args.timeout + 120)
    client = DoclingPipelineClient()
    with urlopen(args.runner.rstrip("/") + "/healthz", timeout=12) as response:
        print("Runner health:", response.read().decode(), flush=True)
    sample = json.loads(args.manifesto.read_text())
    flags = {
        "do_ocr": True,
        "do_chart_extraction": args.chart_extraction,
        "enable_llm_text_extraction": args.llm_text_extraction,
    }
    print("Flags:", flags, flush=True)
    failures = []
    for index, item in enumerate(sample, start=1):
        pdf = args.manifesto.parent / item["pdf"]
        if hashlib.sha256(pdf.read_bytes()).hexdigest() != item["sha256"]:
            raise ValueError(f"PDF SHA256 mismatch: {pdf}")
        destination = args.saida / item["slug"]
        meta_path = destination / "meta.json"
        if args.dry_run:
            print(f"[{index}/{len(sample)}] {item['slug']} {item['bytes']} bytes", flush=True)
            continue
        if meta_path.exists() and json.loads(meta_path.read_text()).get("status") == "success":
            print(f"[{index}/{len(sample)}] {item['slug']}: previous success, skipped", flush=True)
            continue
        meta = {
            **item,
            "runner": args.runner,
            "flags": flags,
            "started_at": datetime.now(UTC).isoformat(),
            "status": "running",
            "execution_id": f"teste-ocr-v5-{item['slug']}-{datetime.now(UTC):%Y%m%dT%H%M%SZ}",
        }
        destination.mkdir(parents=True, exist_ok=True)
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2))
        print(f"[{index}/{len(sample)}] START {item['slug']} {meta['execution_id']}", flush=True)
        started = time.monotonic()
        try:
            meta["result"] = client.run_extract_file_command(
                input_path=str(pdf),
                output_dir=str(destination / "extraction"),
                execution_id=meta["execution_id"],
                **flags,
            )
            meta["status"] = "success"
        except Exception as error:
            meta["status"] = "failed"
            meta["error"] = str(error)[:5000]
            failures.append(item["slug"])
        meta["seconds"] = round(time.monotonic() - started, 2)
        meta["finished_at"] = datetime.now(UTC).isoformat()
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2))
        print(
            f"[{index}/{len(sample)}] {meta['status'].upper()} {item['slug']} {meta['seconds']}s",
            flush=True,
        )
    if failures:
        raise SystemExit(f"Failed PDFs: {failures}")


if __name__ == "__main__":
    main()
