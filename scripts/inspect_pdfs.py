#!/usr/bin/env python3
"""Inspect all PDFs in /sources/ and dump text + image counts for calibration."""
import json
import os
import sys
import unicodedata
from pathlib import Path
import fitz  # PyMuPDF

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "sources"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "scripts" / "_pdf_inspection.json"


def norm_name(s: str) -> str:
    return unicodedata.normalize("NFC", s)


def inspect_pdf(pdf_path: Path) -> dict:
    info = {
        "file": norm_name(str(pdf_path.relative_to(SOURCES))),
        "size_mb": round(pdf_path.stat().st_size / (1024 * 1024), 2),
        "pages": 0,
        "total_images": 0,
        "page_samples": [],
    }
    try:
        doc = fitz.open(pdf_path)
        info["pages"] = len(doc)
        for i, page in enumerate(doc):
            imgs = page.get_images(full=True)
            info["total_images"] += len(imgs)
            txt = (page.get_text("text") or "").strip()
            # Store full text for moderate PDFs, or first 25 pages / trimmed for huge PDFs
            max_chars = 2200 if len(doc) <= 45 else 700
            if i < 65 or len(doc) <= 65:
                info["page_samples"].append({
                    "page": i + 1,
                    "images": len(imgs),
                    "text": txt[:max_chars],
                })
        doc.close()
    except Exception as e:
        info["error"] = str(e)
    return info


def main():
    results = []
    for p in sorted(SOURCES.rglob("*.pdf")):
        if "zaboro" in p.name.lower():
            # Skip huge duplicate PDF unless needed
            results.append({
                "file": norm_name(str(p.relative_to(SOURCES))),
                "size_mb": round(p.stat().st_size / (1024 * 1024), 2),
                "skipped": "Fallback only; primary is PPTX",
            })
            continue
        print(f"Inspecting: {p.name}")
        results.append(inspect_pdf(p))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved inspection to {OUT} ({len(results)} PDFs)")


if __name__ == "__main__":
    main()
