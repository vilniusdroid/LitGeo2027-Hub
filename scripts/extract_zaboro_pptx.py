#!/usr/bin/env python3
"""
Extract slides, text, speaker notes, and embedded photos from
'PASAULIO VAIZDAI IR VIETOVĖS.pptx' into /app/images/zaboro/*.webp
and /app/data/objects/zaboro.json.
Falls back to 'objektai is zaboro skaidriu.pdf' ONLY if PPTX cannot be read.
"""
import io
import json
import re
import sys
import unicodedata
from pathlib import Path
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "sources"
IMG_DIR = ROOT / "app" / "images" / "zaboro"
OUT_JSON = ROOT / "app" / "data" / "objects" / "zaboro.json"
META_OUT = ROOT / "scripts" / "_zaboro_raw_slides.json"


def norm_str(s: str) -> str:
    return unicodedata.normalize("NFC", s or "").strip()


def find_source_pptx() -> Path | None:
    for p in SOURCES.rglob("*.pptx"):
        name_norm = norm_str(p.name).lower()
        if "pasaulio" in name_norm or "vaizdai" in name_norm or "vietov" in name_norm:
            return p
    all_pptx = list(SOURCES.rglob("*.pptx"))
    return all_pptx[0] if all_pptx else None


def find_fallback_pdf() -> Path | None:
    for p in SOURCES.rglob("*.pdf"):
        if "zaboro" in norm_str(p.name).lower():
            return p
    return None


def save_webp(img_bytes: bytes, dest: Path, max_w: int = 800, quality: int = 75) -> tuple[bool, int, int]:
    try:
        with Image.open(io.BytesIO(img_bytes)) as im:
            im = ImageOps.exif_transpose(im)
            if im.mode in ("RGBA", "LA", "P"):
                bg = Image.new("RGB", im.size, (255, 255, 255))
                if im.mode == "P":
                    im = im.convert("RGBA")
                bg.paste(im, mask=im.split()[-1] if im.mode in ("RGBA", "LA") else None)
                im = bg
            elif im.mode != "RGB":
                im = im.convert("RGB")
            w, h = im.size
            if w > max_w:
                new_h = max(1, int(h * (max_w / w)))
                im = im.resize((max_w, new_h), Image.Resampling.LANCZOS)
                w, h = im.size
            dest.parent.mkdir(parents=True, exist_ok=True)
            im.save(dest, "WEBP", quality=quality, method=4)
            return True, w, h
    except Exception:
        return False, 0, 0


def collect_shapes(shapes):
    """Recursively yield shapes including inside GroupShape."""
    for sh in shapes:
        yield sh
        if hasattr(sh, "shapes"):
            try:
                yield from collect_shapes(sh.shapes)
            except Exception:
                pass


def clean_text_lines(lines: list[str]) -> list[str]:
    out = []
    seen = set()
    for raw in lines:
        for ln in str(raw).splitlines():
            t = re.sub(r"\s+", " ", norm_str(ln)).strip()
            if not t:
                continue
            # Ignore standalone slide numbers
            if re.fullmatch(r"\d{1,3}", t):
                continue
            key = t.lower()
            if key not in seen:
                seen.add(key)
                out.append(t)
    return out


def extract_from_pptx(pptx_path: Path) -> list[dict]:
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE_TYPE

    print(f"Opening PPTX: {pptx_path} ({pptx_path.stat().st_size / (1024*1024):.1f} MB)")
    prs = Presentation(str(pptx_path))
    print(f"Total slides in PPTX: {len(prs.slides)}")

    IMG_DIR.mkdir(parents=True, exist_ok=True)
    slides_data = []

    for idx, slide in enumerate(prs.slides, start=1):
        texts = []
        notes_texts = []
        best_img = None
        best_area = 0
        img_count = 0

        for sh in collect_shapes(slide.shapes):
            # Extract text
            try:
                if sh.has_text_frame:
                    for p in sh.text_frame.paragraphs:
                        txt = "".join(r.text for r in p.runs) or p.text
                        if txt and txt.strip():
                            texts.append(txt.strip())
                if sh.has_table:
                    for row in sh.table.rows:
                        row_t = " | ".join(c.text.strip() for c in row.cells if c.text.strip())
                        if row_t:
                            texts.append(row_t)
            except Exception:
                pass

            # Extract embedded picture
            try:
                if sh.shape_type == MSO_SHAPE_TYPE.PICTURE or hasattr(sh, "image"):
                    blob = sh.image.blob
                    if blob:
                        img_count += 1
                        # Measure pixel dimensions to pick the main photo (skip tiny icons/logos)
                        try:
                            with Image.open(io.BytesIO(blob)) as probe:
                                area = probe.size[0] * probe.size[1]
                        except Exception:
                            area = len(blob)
                        if area > best_area:
                            best_area = area
                            best_img = blob
            except Exception:
                pass

        # Extract speaker notes
        try:
            if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
                nt = slide.notes_slide.notes_text_frame.text
                if nt and nt.strip():
                    notes_texts.append(nt.strip())
        except Exception:
            pass

        clean_texts = clean_text_lines(texts)
        clean_notes = clean_text_lines(notes_texts)

        img_rel = ""
        if best_img:
            fname = f"zaboro_{idx:03d}.webp"
            ok, w, h = save_webp(best_img, IMG_DIR / fname)
            if ok:
                img_rel = f"images/zaboro/{fname}"

        slides_data.append({
            "slide_num": idx,
            "texts": clean_texts,
            "notes": clean_notes,
            "image": img_rel,
            "image_count": img_count,
        })

        if idx % 25 == 0 or idx == len(prs.slides):
            print(f"  Processed slide {idx}/{len(prs.slides)} (img={bool(img_rel)}, texts={len(clean_texts)})")

    return slides_data


def extract_from_pdf_fallback(pdf_path: Path) -> list[dict]:
    import fitz

    print(f"FALLBACK: Opening PDF {pdf_path}")
    doc = fitz.open(str(pdf_path))
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    slides_data = []

    for idx, page in enumerate(doc, start=1):
        txt = clean_text_lines([page.get_text("text") or ""])
        fname = f"zaboro_{idx:03d}.webp"
        # Render page at reasonable zoom
        pix = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5))
        img_bytes = pix.tobytes("png")
        ok, w, h = save_webp(img_bytes, IMG_DIR / fname)
        slides_data.append({
            "slide_num": idx,
            "texts": txt,
            "notes": [],
            "image": f"images/zaboro/{fname}" if ok else "",
            "image_count": 1 if ok else 0,
        })
    doc.close()
    return slides_data


def main():
    pptx_path = find_source_pptx()
    slides = []
    source_used = "pptx"

    if pptx_path and pptx_path.exists():
        try:
            slides = extract_from_pptx(pptx_path)
        except Exception as e:
            print(f"ERROR reading PPTX: {e}")
            source_used = "pdf_fallback"
            fb = find_fallback_pdf()
            if fb:
                slides = extract_from_pdf_fallback(fb)
    else:
        source_used = "pdf_fallback"
        fb = find_fallback_pdf()
        if fb:
            slides = extract_from_pdf_fallback(fb)

    META_OUT.parent.mkdir(parents=True, exist_ok=True)
    META_OUT.write_text(json.dumps({
        "source_used": source_used,
        "total_slides": len(slides),
        "with_text": sum(1 for s in slides if s["texts"] or s["notes"]),
        "with_image": sum(1 for s in slides if s["image"]),
        "slides": slides,
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    print(
        f"DONE ({source_used}): {len(slides)} slides | "
        f"{sum(1 for s in slides if s['texts'] or s['notes'])} with text | "
        f"{sum(1 for s in slides if s['image'])} with images."
    )


if __name__ == "__main__":
    main()
