"""Reproduce Docling 2.95 OCR image preparation without importing Docling.

Uses PDFium image bounds as a proxy for docling-parse bitmap bounds. The
selection/dilation and render/resize operations follow Docling 2.95 source:
docling/models/base_ocr_model.py and backend/docling_parse_backend.py.
This is a controlled approximation, not a complete production reproduction.
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pypdfium2 as pdfium
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation, find_objects, label


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--scale", type=float, default=3)
    parser.add_argument("--page", type=int, action="append", help="1-based page, repeatable; default: 7 and 8")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    document = pdfium.PdfDocument(args.pdf)
    manifest = []
    for page_number in args.page or (7, 8):
        page = document[page_number - 1]
        width, height = page.get_size()
        mask = Image.new("1", (round(width), round(height)))
        draw = ImageDraw.Draw(mask)
        images = []
        for obj in page.get_objects():
            if obj.type != pdfium.raw.FPDF_PAGEOBJ_IMAGE:
                continue
            left, bottom, right, top = obj.get_bounds()
            bbox = [left, height - top, right, height - bottom]
            images.append(bbox)
            draw.rectangle(tuple(round(v) for v in bbox), fill=1)
        dilated = binary_dilation(np.array(mask) > 0, structure=np.ones((20, 20)))
        coverage = float(np.sum(dilated) / (width * height))
        components, _ = label(dilated)
        boxes = [
            [s[1].start, s[0].start, s[1].stop - 1, s[0].stop - 1] for s in find_objects(components)
        ]
        if coverage > 0.75:
            boxes = [[0, 0, width, height]]
        elif coverage <= 0.05:
            boxes = []
        for index, (left, top, right, bottom) in enumerate(boxes):
            pad = (left, height - bottom, width - right, top)
            bitmap = page.render(scale=args.scale * 1.5, rotation=0, crop=pad)
            image = bitmap.to_pil().copy()
            bitmap.close()
            image = image.resize(
                (round((right - left) * args.scale), round((bottom - top) * args.scale))
            )
            path = (
                args.output
                / f"{args.pdf.stem}-p{page_number}-region{index}-scale{args.scale:g}.png"
            )
            image.save(path)
            manifest.append(
                {
                    "image": str(path),
                    "pdf": str(args.pdf),
                    "page": page_number,
                    "scale": args.scale,
                    "coverage": coverage,
                    "page_size": [width, height],
                    "crop": [left, top, right, bottom],
                    "bitmap_boxes": images,
                }
            )
        page.close()
    document.close()
    (args.output / f"{args.pdf.stem}-scale{args.scale:g}.json").write_text(
        json.dumps(manifest, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
