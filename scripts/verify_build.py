#!/usr/bin/env python3
"""Automated verification suite for LitGeo 2027 Hub."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP_DIR = ROOT / "app"
DATA_DIR = APP_DIR / "data"
OBJ_DIR = DATA_DIR / "objects"
REPORT_OUT = ROOT / "scripts" / "_verify_report.json"


def dir_size_mb(p: Path) -> float:
    total = sum(f.stat().st_size for f in p.rglob("*") if f.is_file())
    return round(total / (1024 * 1024), 2)


def main():
    errors = []
    warnings = []

    # 1. Forbidden raw files inside /app/
    forbidden = list(APP_DIR.rglob("*.pptx")) + list(APP_DIR.rglob("*.pdf"))
    if forbidden:
        errors.append(f"Forbidden raw files inside /app/: {[str(x) for x in forbidden]}")

    # 2. Check .gitignore includes sources
    gi = ROOT / ".gitignore"
    if not gi.exists() or "sources" not in gi.read_text(encoding="utf-8"):
        errors.append(".gitignore missing /sources/ entry")

    # 3. Validate all JSON + GeoJSON files
    json_files = sorted(list(DATA_DIR.rglob("*.json")) + list(DATA_DIR.rglob("*.geojson")) + [APP_DIR / "manifest.json"])
    parsed_count = 0
    for jf in json_files:
        try:
            json.loads(jf.read_text(encoding="utf-8"))
            parsed_count += 1
        except Exception as e:
            errors.append(f"Invalid JSON {jf}: {e}")

    # 4. World GeoJSON check
    gj_path = DATA_DIR / "world_countries.geojson"
    gj_feats = 0
    gj_kb = 0
    if gj_path.exists():
        gj = json.loads(gj_path.read_text(encoding="utf-8"))
        gj_feats = len(gj.get("features", []))
        gj_kb = round(gj_path.stat().st_size / 1024, 1)
        if gj_feats < 100:
            errors.append(f"world_countries.geojson has too few features: {gj_feats}")
    else:
        errors.append("Missing world_countries.geojson")

    # 5. Validate object packs, images, and coordinates
    manifest = json.loads((OBJ_DIR / "manifest.json").read_text(encoding="utf-8"))
    pack_stats = []
    total_obj = 0
    total_real_img = 0
    total_placeholder = 0
    total_missing_img = 0
    total_coords = 0
    total_named = 0
    total_unnamed = 0

    for pinfo in manifest.get("packs", []):
        pf = OBJ_DIR / pinfo["file"]
        items = json.loads(pf.read_text(encoding="utf-8"))
        p_real = p_ph = p_miss = p_coord = p_un = 0
        for o in items:
            total_obj += 1
            if "be_teksto" in (o.get("tags") or []):
                p_un += 1
                total_unnamed += 1
            else:
                total_named += 1

            img = o.get("image") or ""
            if not img:
                p_miss += 1
                total_missing_img += 1
                errors.append(f"Empty image path in {pinfo['id']}:{o.get('id')}")
            else:
                fp = APP_DIR / img
                if not fp.exists():
                    p_miss += 1
                    total_missing_img += 1
                    errors.append(f"Missing image file on disk: {img} ({pinfo['id']}:{o.get('id')})")
                elif img.endswith("placeholder.svg"):
                    p_ph += 1
                    total_placeholder += 1
                else:
                    p_real += 1
                    total_real_img += 1

            lat, lng = o.get("lat"), o.get("lng")
            if isinstance(lat, (int, float)) and isinstance(lng, (int, float)):
                p_coord += 1
                total_coords += 1

        pack_stats.append({
            "id": pinfo["id"],
            "title": pinfo["title"],
            "count": len(items),
            "real_images": p_real,
            "placeholders": p_ph,
            "missing_on_disk": p_miss,
            "with_coords": p_coord,
            "unnamed": p_un,
        })

    # 6. Verify Kunlun fix & no amusement filler in lietuva_pilna
    gamtos_txt = (OBJ_DIR / "gamtos_stebuklai.json").read_text(encoding="utf-8")
    if "Liushi Shan" not in gamtos_txt:
        errors.append("Missing Kunlun Liushi Shan fix in gamtos_stebuklai.json")
    lt_txt = (OBJ_DIR / "lietuva_pilna.json").read_text(encoding="utf-8").lower()
    for bad in ["triušiukų slėnis", "energetinių labirintų", "poezijos parkas"]:
        if bad in lt_txt:
            errors.append(f"Amusement filler '{bad}' still found in lietuva_pilna.json")

    # 7. Capitals count
    caps = json.loads((DATA_DIR / "capitals.json").read_text(encoding="utf-8"))
    cap_counts = {k: len(v["cards"]) for k, v in caps["decks"].items()}
    world_cap_total = sum(v for k, v in cap_counts.items() if k != "cap_traps")

    # 8. Plan & Exams check
    plan = json.loads((DATA_DIR / "plan.json").read_text(encoding="utf-8"))
    exams = json.loads((DATA_DIR / "exams.json").read_text(encoding="utf-8"))

    report = {
        "errors": errors,
        "warnings": warnings,
        "json_files_valid": parsed_count,
        "world_geojson": {"features": gj_feats, "size_kb": gj_kb},
        "plan_stages": len(plan["stages"]),
        "plan_tasks": len(plan["tasks"]),
        "schemas_count": len(exams["schemas"]),
        "benchmarks_count": len(exams["benchmarks"]),
        "world_capitals_total": world_cap_total,
        "capitals_by_deck": cap_counts,
        "objects_summary": {
            "total": total_obj,
            "named": total_named,
            "unnamed_zaboro": total_unnamed,
            "real_images": total_real_img,
            "real_images_pct": round(total_real_img / max(1, total_obj) * 100, 1),
            "placeholders": total_placeholder,
            "missing_on_disk": total_missing_img,
            "with_coords": total_coords,
            "coords_pct_all": round(total_coords / max(1, total_obj) * 100, 1),
            "coords_pct_named": round(total_coords / max(1, total_named) * 100, 1),
        },
        "packs": pack_stats,
        "sizes_mb": {
            "app_total": dir_size_mb(APP_DIR),
            "images_zaboro": dir_size_mb(APP_DIR / "images" / "zaboro"),
            "images_objects": dir_size_mb(APP_DIR / "images" / "objects"),
            "images_salies2026": dir_size_mb(APP_DIR / "images" / "salies2026"),
            "data": dir_size_mb(DATA_DIR),
        },
    }

    REPORT_OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
