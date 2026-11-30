"""Compare OCR tokens with independently transcribed, spatially located cells.

Whitespace and thousands separators are ignored for numeric comparison.
No OCR substitutions (O/0, I/1 etc.) or month inference are performed.
"""

import argparse
import json
import re
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path


def normalized_number(text):
    compact = re.sub(r"\s+", "", text).replace("−", "-")
    if compact in {"-", "—", "–"}:
        return "dash"
    try:
        return Decimal(compact.replace(".", "").replace(",", "."))
    except InvalidOperation:
        return None


def evaluate(result, reference, manifests):
    if result.get("status") not in {None, "completed"}:
        raise ValueError(f"Cannot evaluate incomplete run: {result.get('status')}")
    images = {Path(im["input"]).name: im for im in result["images"]}
    failures = []
    counts = Counter()
    for check in reference["checks"]:
        native = check["image"]
        region = check["region"]
        image = images.get(native)
        if image is None:
            # Map native-image coordinates through the PDF bitmap rectangle
            # into the rendered OCR crop. Rendering need not preserve pixels.
            native_index = int(native.rsplit("-", 1)[1].split(".")[0])
            page_number = 7 if native_index == 0 else 8
            bitmap_index = 0 if page_number == 7 else native_index - 1
            choices = [m for m in manifests if m["page"] == page_number and "2026-08" in m["pdf"]]
            for m in choices:
                left, top, right, bottom = m["bitmap_boxes"][bitmap_index]
                x0, y0, x1, y1 = region
                absolute = [
                    left + x0 * (right - left),
                    top + y0 * (bottom - top),
                    left + x1 * (right - left),
                    top + y1 * (bottom - top),
                ]
                cl, ct, cr, cb = m["crop"]
                if (
                    cl <= absolute[0]
                    and absolute[2] <= cr
                    and ct <= absolute[1]
                    and absolute[3] <= cb
                ):
                    region = [
                        (absolute[0] - cl) / (cr - cl),
                        (absolute[1] - ct) / (cb - ct),
                        (absolute[2] - cl) / (cr - cl),
                        (absolute[3] - ct) / (cb - ct),
                    ]
                    image = images.get(Path(m["image"]).name)
                    break
        if image is None:
            raise ValueError(f"Missing input image for {native}")
        left, top, right, bottom = region
        candidates = []
        for token in image["tokens"]:
            x0, y0, x1, y1 = token["bbox"]
            if left <= (x0 + x1) / 2 <= right and top <= (y0 + y1) / 2 <= bottom:
                candidates.append(token["text"])
        if check["kind"] in {"month_exact", "percentage_exact"}:
            ok = any(
                re.sub(r"\s+", "", check["expected"]) == re.sub(r"\s+", "", text)
                for text in candidates
            )
        elif check["kind"] == "label":
            ok = any(
                check["expected"] == text.strip()
                if check["expected"] == "Jul"
                else check["expected"] in re.sub(r"\s+", "", text)
                for text in candidates
            )
        else:
            expected = "dash" if check["kind"] == "dash" else normalized_number(check["expected"])
            ok = any(normalized_number(text) == expected for text in candidates)
        kind = check["kind"]
        counts[kind + "_total"] += 1
        counts[kind + "_correct"] += int(ok)
        if kind == "number":
            # Separate changed/missing digits from punctuation differences.
            # This metric does not claim that changing a separator preserves
            # the numeric value interpreted by the downstream pipeline.
            digits = re.sub(r"[\s.,]", "", check["expected"])
            same_digits = any(re.sub(r"[\s.,]", "", text) == digits for text in candidates)
            counts["number_digits_preserved"] += int(same_digits)
            counts["number_separator_only_mismatch"] += int(same_digits and not ok)
        if not ok:
            failures.append({**check, "observed": candidates})
    return {
        "engine": result["engine"],
        "scale": result["scale"],
        "channel_order": result.get("channel_order", "bgr"),
        "backend": result.get(
            "backend", "vision" if result["engine"] == "apple" else "onnxruntime"
        ),
        "versions": result.get("versions", {}),
        "memory_limit_mib": result.get("memory_limit_mib"),
        "counts": dict(counts),
        "peak_process_rss_mib": result["peak_process_rss_mib"],
        "inference_seconds": result["inference_seconds"],
        "failures": failures,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", nargs="+", type=Path)
    parser.add_argument(
        "--reference", type=Path, default=Path(__file__).with_name("reference_august.json")
    )
    parser.add_argument("--render-manifest", action="append", type=Path, default=[])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    reference = json.loads(args.reference.read_text())
    manifests = [m for path in args.render_manifest for m in json.loads(path.read_text())]
    summaries = []
    for path in args.results:
        summary = evaluate(json.loads(path.read_text()), reference, manifests)
        summary["result_file"] = path.name
        summaries.append(summary)
        print(path.name, summary["counts"], "failures", len(summary["failures"]))
    args.output.write_text(json.dumps(summaries, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
