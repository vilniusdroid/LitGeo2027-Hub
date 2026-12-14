#!/usr/bin/env python3
"""
Reusable CLI script for LitGeo 2027 Hub:
- Validates & deduplicates all object pack JSON files inside /app/data/objects/*.json
- Can also merge a new pack file into /app/data/objects/ with zero duplicates
- Rebuilds /app/data/objects/manifest.json automatically

Usage:
  python scripts/merge_and_dedupe.py
  python scripts/merge_and_dedupe.py --add path/to/new_pack.json --title "Naujas rinkinys" --desc "Aprašymas"
"""
import argparse
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OBJECTS_DIR = ROOT / "app" / "data" / "objects"
MANIFEST_PATH = OBJECTS_DIR / "manifest.json"

# Priority order: Zaboro & 2026 National first, then curated packs
PACK_ORDER = [
    ("salies_vaizdine_2026", "🏆 2026 m. Šalies vaizdinė užduotis", "Realus 2026 m. šalies finalo vaizdinės dalies etalonas ir analizė", "benchmark"),
    ("zaboro", "🎞️ Zaboro skaidrės (Pasaulio vaizdai)", "Ištraukta tiesiogiai iš PASAULIO VAIZDAI IR VIETOVĖS.pptx", "zaboro"),
    ("gamtos_stebuklai", "🌊 Gamtos stebuklai, upės ir kalnai", "Kriokliai, kanjonai, urvai, dykumos, ežerai, upės ir kalnynai (su Liushi Shan 7167 m pataisymu)", "physical"),
    ("ugnikalniai_salos", "🌋 Ugnikalniai ir salos / archipelagai", "Aktyvūs, užgesę ugnikalniai ir strateginės pasaulio salos", "physical"),
    ("geomorfologija_klimatas", "🪨 Geomorfologija, debesys, dirvožemiai ir palydovai", "Tepui, pingo, yardang, danxia, debesų tipai, lavos formos, dirvožemiai ir palydovinės nuotraukos", "physical"),
    ("architektura_unesco", "🏛️ Architektūra, UNESCO ir šventvietės", "Pasaulio kultūros paveldo objektai, šventyklos ir tradicinė architektūra", "cultural"),
    ("ekonomika_inzinerija", "🏗️ Ekonomika, energetika ir inžinerija", "Megaužtvankos, kanalai, kasyklos, megauostai, kosmodromai ir energetikos objektai", "economic"),
    ("miestai_regionai", "🏙️ Miestai ir geografiniai regionai", "Žymiausi ne-sostinės miestai, panoramos ir išskirtiniai pasaulio regionai", "human"),
    ("aktualijos_2025_2026", "📰 2024–2026 m. aktualijos ir židiniai", "Geopolitiniai, aplinkosauginiai ir infrastruktūriniai 2024–2026 m. taškai", "current"),
    ("lietuva_pilna", "🇱🇹 Lietuvos gamtos, paveldo ir ūkio objektai", "Išvalyti Lietuvos gamtos, UNESCO, rekordų ir energetikos objektai", "lithuania"),
]

REQUIRED_FIELDS = ["id", "name", "wiki_query", "country", "continent", "category", "pack", "lat", "lng", "image", "clue", "facts", "tags"]


def norm_key(s: str) -> str:
    s = unicodedata.normalize("NFD", str(s or "").lower())
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    s = re.sub(r"\([^)]*\)", "", s)
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    return s


def slugify(s: str) -> str:
    k = norm_key(s)
    return re.sub(r"\s+", "_", k)[:52] or "obj"


def normalize_object(obj: dict, pack_id: str, idx: int) -> dict:
    o = dict(obj)
    o["pack"] = pack_id
    o["name"] = str(o.get("name") or f"Objektas #{idx}").strip()
    o["id"] = str(o.get("id") or f"{pack_id}_{idx:03d}_{slugify(o['name'])}").strip()
    o["wiki_query"] = str(o.get("wiki_query") or "").strip()
    o["country"] = str(o.get("country") or "Nenurodyta").strip()
    o["continent"] = str(o.get("continent") or "Pasaulis").strip()
    o["category"] = str(o.get("category") or "Kita").strip()
    lat = o.get("lat")
    lng = o.get("lng")
    try:
        o["lat"] = round(float(lat), 5) if lat is not None and lat != "" else None
        o["lng"] = round(float(lng), 5) if lng is not None and lng != "" else None
    except (ValueError, TypeError):
        o["lat"], o["lng"] = None, None
    o["image"] = str(o.get("image") or "").strip()
    o["clue"] = str(o.get("clue") or "").strip()
    facts = o.get("facts")
    if not isinstance(facts, list):
        facts = [str(facts)] if facts else []
    o["facts"] = [str(f).strip() for f in facts if str(f).strip()]
    tags = o.get("tags")
    if not isinstance(tags, list):
        tags = []
    o["tags"] = [str(t).strip() for t in tags if str(t).strip()]
    return o


def main():
    parser = argparse.ArgumentParser(description="Merge, deduplicate, and rebuild LitGeo object packs manifest.")
    parser.add_argument("--add", help="Path to a new JSON pack file to copy/merge into app/data/objects/")
    parser.add_argument("--title", help="Display title for the added pack")
    parser.add_argument("--desc", help="Short description for the added pack")
    args = parser.parse_args()

    OBJECTS_DIR.mkdir(parents=True, exist_ok=True)

    # Load existing manifest metadata if present
    existing_meta = {}
    if MANIFEST_PATH.exists():
        try:
            m = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
            for p in m.get("packs", []):
                existing_meta[p["id"]] = p
        except Exception:
            pass

    if args.add:
        src = Path(args.add)
        if not src.exists():
            raise SystemExit(f"File not found: {src}")
        pack_id = slugify(src.stem)
        dest = OBJECTS_DIR / f"{pack_id}.json"
        data = json.loads(src.read_text(encoding="utf-8"))
        if isinstance(data, dict) and "objects" in data:
            items = data["objects"]
        elif isinstance(data, list):
            items = data
        else:
            raise SystemExit("Added JSON must be a list of objects or {objects: [...]}")
        dest.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
        existing_meta[pack_id] = {
            "id": pack_id,
            "file": f"{pack_id}.json",
            "title": args.title or pack_id.replace("_", " ").title(),
            "description": args.desc or "Papildomas objektų rinkinys",
            "group": "custom",
        }
        print(f"Added pack '{pack_id}' ({len(items)} raw items)")

    known_order = {p[0]: (i, p[1], p[2], p[3]) for i, p in enumerate(PACK_ORDER)}
    pack_files = sorted(
        [p for p in OBJECTS_DIR.glob("*.json") if p.name != "manifest.json"],
        key=lambda p: (known_order.get(p.stem, (999, "", "", ""))[0], p.stem),
    )

    seen_names = set()
    seen_wiki = set()
    seen_ids = set()
    manifest_packs = []
    total_objects = 0
    total_removed = 0

    for pf in pack_files:
        pack_id = pf.stem
        raw = json.loads(pf.read_text(encoding="utf-8"))
        items = raw["objects"] if isinstance(raw, dict) and "objects" in raw else raw
        if not isinstance(items, list):
            continue

        # Benchmark 2026 National pack is kept intact as a standalone exam benchmark
        is_benchmark = (pack_id == "salies_vaizdine_2026")
        cleaned = []
        removed = 0

        for idx, item in enumerate(items, start=1):
            obj = normalize_object(item, pack_id, idx)
            # Ensure unique ID
            base_id = obj["id"]
            suffix = 2
            while obj["id"] in seen_ids:
                obj["id"] = f"{base_id}_{suffix}"
                suffix += 1

            nk = norm_key(obj["name"])
            wk = norm_key(obj["wiki_query"]) if obj["wiki_query"] else ""
            is_unnamed = nk.startswith("skaidre") or nk.startswith("objektas") or len(nk) < 3

            if not is_benchmark and not is_unnamed:
                if nk in seen_names or (wk and len(wk) >= 4 and wk in seen_wiki):
                    removed += 1
                    continue
                seen_names.add(nk)
                if wk and len(wk) >= 4:
                    seen_wiki.add(wk)

            seen_ids.add(obj["id"])
            cleaned.append(obj)

        pf.write_text(json.dumps(cleaned, ensure_ascii=False, indent=2), encoding="utf-8")
        total_objects += len(cleaned)
        total_removed += removed

        if pack_id in known_order:
            _, title, desc, grp = known_order[pack_id]
        elif pack_id in existing_meta:
            title = existing_meta[pack_id].get("title", pack_id)
            desc = existing_meta[pack_id].get("description", "")
            grp = existing_meta[pack_id].get("group", "custom")
        else:
            title = pack_id.replace("_", " ").title()
            desc = "Papildomas rinkinys"
            grp = "custom"

        manifest_packs.append({
            "id": pack_id,
            "file": pf.name,
            "title": title,
            "description": desc,
            "group": grp,
            "count": len(cleaned),
        })
        print(f"  Pack {pack_id:26s}: {len(cleaned):4d} kept (deduped {removed})")

    manifest = {
        "version": 1,
        "total_objects": total_objects,
        "packs": manifest_packs,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Manifest written: {len(manifest_packs)} packs, {total_objects} total objects ({total_removed} duplicates removed).")


if __name__ == "__main__":
    main()
