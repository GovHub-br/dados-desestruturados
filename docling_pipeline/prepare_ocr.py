"""Download and load OCR checkpoints without loading the PDF pipeline."""

import argparse
import json

from .ocr import OCR_PROFILES, prepare_ocr, selected_ocr_profile


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=OCR_PROFILES, default=selected_ocr_profile())
    args = parser.parse_args()
    print(json.dumps(prepare_ocr(args.profile), ensure_ascii=False))


if __name__ == "__main__":
    main()
