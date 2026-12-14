#!/usr/bin/env python3
"""
Fetch Wikimedia/Wikipedia photos (compressed WebP max 800px, q=75) and
exact lat/lng coordinates for all objects in /app/data/objects/*.json,
plus download lightweight Natural Earth 110m countries GeoJSON for offline blank map.

Safe for overnight unattended runs:
- Custom User-Agent
- 10s HTTP timeout + 2 retries
- 0.25s rate limit
- Resumable (skips objects that already have local images & coordinates)
"""
import argparse
import io
import json
import re
import time
import unicodedata
from pathlib import Path
from PIL import Image, ImageOps
import requests

ROOT = Path(__file__).resolve().parent.parent
OBJECTS_DIR = ROOT / "app" / "data" / "objects"
IMG_OBJ_DIR = ROOT / "app" / "images" / "objects"
GEOJSON_PATH = ROOT / "app" / "data" / "world_countries.geojson"
REPORT_PATH = ROOT / "scripts" / "_media_fetch_report.json"

HEADERS = {
    "User-Agent": "LitGeo2027StudyHub/1.0 (Educational Olympiad Study Tool; local offline archive)"
}
TIMEOUT = 10
RETRIES = 2
RATE_DELAY = 0.25

PLACEHOLDER_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 500">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#1a6b72"/>
      <stop offset="100%" stop-color="#1a1814"/>
    </linearGradient>
  </defs>
  <rect width="800" height="500" fill="url(#g)"/>
  <circle cx="400" cy="215" r="78" fill="none" stroke="#e8c97a" stroke-width="3" opacity="0.7"/>
  <ellipse cx="400" cy="215" rx="38" ry="78" fill="none" stroke="#e8c97a" stroke-width="2" opacity="0.5"/>
  <line x1="322" y1="215" x2="478" y2="215" stroke="#e8c97a" stroke-width="2" opacity="0.5"/>
  <line x1="334" y1="175" x2="466" y2="175" stroke="#e8c97a" stroke-width="1.5" opacity="0.35"/>
  <line x1="334" y1="255" x2="466" y2="255" stroke="#e8c97a" stroke-width="1.5" opacity="0.35"/>
  <text x="400" y="340" text-anchor="middle" fill="#f5f2eb" font-family="sans-serif" font-size="22" font-weight="600">LitGeo 2027 · Vaizdas nepasiekiamas</text>
  <text x="400" y="372" text-anchor="middle" fill="#e8c97a" font-family="monospace" font-size="14">Spausk „Redaguoti“ arba paleisk fetch_media_and_coords.py</text>
</svg>
"""


def req_get(session: requests.Session, url: str, params: dict | None = None):
    for attempt in range(RETRIES + 1):
        try:
            r = session.get(url, params=params, headers=HEADERS, timeout=TIMEOUT)
            if r.status_code == 200:
                return r
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(1.5 * (attempt + 1))
                continue
            return r
        except Exception:
            if attempt < RETRIES:
                time.sleep(1.0 * (attempt + 1))
    return None


def save_webp(img_bytes: bytes, dest: Path, max_w: int = 800, quality: int = 75) -> bool:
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
            dest.parent.mkdir(parents=True, exist_ok=True)
            im.save(dest, "WEBP", quality=quality, method=4)
            return True
    except Exception:
        return False


def query_wiki_batch(session: requests.Session, titles: list[str], lang: str = "en") -> dict:
    """Batch query MediaWiki API for up to 20 titles at once (pageimages + coordinates)."""
    api = f"https://{lang}.wikipedia.org/w/api.php"
    params = {
        "action": "query",
        "format": "json",
        "formatversion": "2",
        "redirects": "1",
        "prop": "pageimages|coordinates",
        "piprop": "thumbnail",
        "pithumbsize": "800",
        "pilicense": "any",
        "colimit": "max",
        "titles": "|".join(titles),
    }
    r = req_get(session, api, params=params)
    if not r or r.status_code != 200:
        return {}
    try:
        data = r.json()
    except Exception:
        return {}

    q = data.get("query", {})
    norm_map = {x["from"]: x["to"] for x in q.get("normalized", [])}
    redir_map = {x["from"]: x["to"] for x in q.get("redirects", [])}
    pages_by_title = {}
    for p in q.get("pages", []):
        if p.get("missing"):
            continue
        t = p.get("title", "")
        thumb = (p.get("thumbnail") or {}).get("source")
        coords = p.get("coordinates") or []
        lat = coords[0].get("lat") if coords else None
        lng = coords[0].get("lon") if coords else None
        pages_by_title[t] = {"thumb": thumb, "lat": lat, "lng": lng, "resolved": t}

    out = {}
    for orig in titles:
        cur = norm_map.get(orig, orig)
        cur = redir_map.get(cur, cur)
        if cur in pages_by_title:
            out[orig] = pages_by_title[cur]
    return out


def search_wiki_single(session: requests.Session, query: str, lang: str = "en") -> dict | None:
    """Fallback MediaWiki search for a single query if direct title lookup missed."""
    api = f"https://{lang}.wikipedia.org/w/api.php"
    params = {
        "action": "query",
        "format": "json",
        "formatversion": "2",
        "generator": "search",
        "gsrsearch": query,
        "gsrlimit": "2",
        "prop": "pageimages|coordinates",
        "piprop": "thumbnail",
        "pithumbsize": "800",
        "pilicense": "any",
    }
    r = req_get(session, api, params=params)
    if not r or r.status_code != 200:
        return None
    try:
        pages = r.json().get("query", {}).get("pages", [])
    except Exception:
        return None
    pages.sort(key=lambda x: x.get("index", 99))
    best = {"thumb": None, "lat": None, "lng": None}
    for p in pages:
        if not best["thumb"] and (p.get("thumbnail") or {}).get("source"):
            best["thumb"] = p["thumbnail"]["source"]
        if best["lat"] is None and p.get("coordinates"):
            best["lat"] = p["coordinates"][0].get("lat")
            best["lng"] = p["coordinates"][0].get("lon")
    if best["thumb"] or best["lat"] is not None:
        return best
    return None


def ensure_world_geojson(session: requests.Session) -> bool:
    if GEOJSON_PATH.exists() and GEOJSON_PATH.stat().st_size > 50_000:
        print(f"World GeoJSON already present ({GEOJSON_PATH.stat().st_size // 1024} KB)")
        return True
    urls = [
        "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_admin_0_countries.geojson",
        "https://raw.githubusercontent.com/datasets/geo-countries/master/data/countries.geojson",
        "https://cdn.jsdelivr.net/gh/johan/world.geo.json@master/countries.geo.json",
    ]
    for url in urls:
        print(f"Downloading world GeoJSON from {url} ...")
        r = req_get(session, url)
        if r and r.status_code == 200:
            try:
                gj = r.json()
                feats = gj.get("features", [])
                if len(feats) < 100:
                    continue
                # Strip unnecessary properties to keep file lightweight (~150-250 KB)
                slim_feats = []
                for f in feats:
                    props = f.get("properties") or {}
                    name = (
                        props.get("ADMIN")
                        or props.get("NAME")
                        or props.get("name")
                        or props.get("SOVEREIGNT")
                        or ""
                    )
                    iso = props.get("ISO_A2") or props.get("ISO_A3") or props.get("id") or ""
                    # Round coordinates to 2 decimal places to drastically reduce size while staying sharp
                    geom = f.get("geometry")
                    if not geom:
                        continue
                    def round_coords(c):
                        if isinstance(c, list) and c and isinstance(c[0], (int, float)):
                            return [round(c[0], 2), round(c[1], 2)]
                        if isinstance(c, list):
                            return [round_coords(x) for x in c]
                        return c
                    slim_feats.append({
                        "type": "Feature",
                        "properties": {"n": name, "i": iso},
                        "geometry": {
                            "type": geom["type"],
                            "coordinates": round_coords(geom["coordinates"]),
                        },
                    })
                slim = {"type": "FeatureCollection", "features": slim_feats}
                GEOJSON_PATH.parent.mkdir(parents=True, exist_ok=True)
                GEOJSON_PATH.write_text(json.dumps(slim, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
                kb = GEOJSON_PATH.stat().st_size // 1024
                print(f"Saved slim world_countries.geojson ({len(slim_feats)} countries, {kb} KB)")
                return True
            except Exception as e:
                print(f"  Failed parsing GeoJSON from {url}: {e}")
    return False


def main():
    parser = argparse.ArgumentParser(description="Fetch Wikimedia images & coordinates for LitGeo packs.")
    parser.add_argument("--pack", help="Only process a single pack id (e.g. gamtos_stebuklai)")
    parser.add_argument("--coords-only", action="store_true", help="Only fetch missing coordinates, skip image downloads")
    args = parser.parse_args()

    IMG_OBJ_DIR.mkdir(parents=True, exist_ok=True)
    placeholder_file = IMG_OBJ_DIR / "placeholder.svg"
    placeholder_file.write_text(PLACEHOLDER_SVG, encoding="utf-8")

    session = requests.Session()
    ensure_world_geojson(session)

    pack_files = sorted([p for p in OBJECTS_DIR.glob("*.json") if p.name != "manifest.json"])
    if args.pack:
        pack_files = [p for p in pack_files if p.stem == args.pack]

    stats = {
        "total_objects": 0,
        "images_ok": 0,
        "images_downloaded": 0,
        "images_placeholder": 0,
        "coords_ok": 0,
        "coords_fetched": 0,
        "missing_images": [],
        "missing_coords": [],
    }

    for pf in pack_files:
        pack_id = pf.stem
        items = json.loads(pf.read_text(encoding="utf-8"))
        if not isinstance(items, list):
            continue
        print(f"\n=== Processing pack: {pack_id} ({len(items)} objects) ===")

        # Identify items needing coords or images
        need_wiki = []
        for obj in items:
            img_path = obj.get("image") or ""
            has_local_img = bool(img_path and not img_path.endswith("placeholder.svg") and (ROOT / "app" / img_path).exists())
            has_coords = (obj.get("lat") is not None and obj.get("lng") is not None)
            if (not has_local_img and not args.coords_only) or (not has_coords):
                if obj.get("wiki_query"):
                    need_wiki.append(obj)

        # Batch lookup on en.wikipedia
        wiki_results = {}
        batch_size = 20
        for i in range(0, len(need_wiki), batch_size):
            batch = need_wiki[i : i + batch_size]
            titles = list({o["wiki_query"] for o in batch if o.get("wiki_query")})
            if not titles:
                continue
            res = query_wiki_batch(session, titles, lang="en")
            wiki_results.update(res)
            time.sleep(RATE_DELAY)

        # Process each object
        modified = False
        for idx, obj in enumerate(items, start=1):
            stats["total_objects"] += 1
            wq = obj.get("wiki_query") or ""
            img_path = obj.get("image") or ""
            has_local_img = bool(img_path and not img_path.endswith("placeholder.svg") and (ROOT / "app" / img_path).exists())
            has_coords = (obj.get("lat") is not None and obj.get("lng") is not None)

            info = wiki_results.get(wq)

            # Fallback single search if needed (en then lt)
            if wq and ((not has_local_img and not args.coords_only and (not info or not info.get("thumb"))) or (not has_coords and (not info or info.get("lat") is None))):
                fb = search_wiki_single(session, wq, lang="en")
                time.sleep(RATE_DELAY)
                if fb:
                    if not info:
                        info = fb
                    else:
                        if not info.get("thumb") and fb.get("thumb"):
                            info["thumb"] = fb["thumb"]
                        if info.get("lat") is None and fb.get("lat") is not None:
                            info["lat"], info["lng"] = fb["lat"], fb["lng"]
                # Try Lithuanian Wikipedia for Lithuanian objects
                if pack_id == "lietuva_pilna" and (not info or not info.get("thumb") or info.get("lat") is None):
                    fb_lt = search_wiki_single(session, obj.get("name", wq), lang="lt")
                    time.sleep(RATE_DELAY)
                    if fb_lt:
                        if not info:
                            info = fb_lt
                        else:
                            if not info.get("thumb") and fb_lt.get("thumb"):
                                info["thumb"] = fb_lt["thumb"]
                            if info.get("lat") is None and fb_lt.get("lat") is not None:
                                info["lat"], info["lng"] = fb_lt["lat"], fb_lt["lng"]

            # Update coordinates
            if not has_coords and info and info.get("lat") is not None and info.get("lng") is not None:
                obj["lat"] = round(float(info["lat"]), 5)
                obj["lng"] = round(float(info["lng"]), 5)
                has_coords = True
                stats["coords_fetched"] += 1
                modified = True

            # Download image if missing
            if not has_local_img and not args.coords_only:
                thumb_url = info.get("thumb") if info else None
                if thumb_url:
                    fname = f"{obj['id']}.webp"
                    dest = IMG_OBJ_DIR / fname
                    r = req_get(session, thumb_url)
                    time.sleep(RATE_DELAY)
                    if r and r.status_code == 200 and save_webp(r.content, dest):
                        obj["image"] = f"images/objects/{fname}"
                        has_local_img = True
                        stats["images_downloaded"] += 1
                        modified = True

            if not has_local_img:
                if not obj.get("image"):
                    obj["image"] = "images/objects/placeholder.svg"
                    modified = True
                stats["images_placeholder"] += 1
                stats["missing_images"].append(f"{pack_id}:{obj['id']} ({obj['name']})")
            else:
                stats["images_ok"] += 1

            if has_coords:
                stats["coords_ok"] += 1
            else:
                stats["missing_coords"].append(f"{pack_id}:{obj['id']} ({obj['name']})")

            if idx % 25 == 0 or idx == len(items):
                print(f"  [{pack_id}] {idx}/{len(items)} | img_ok={stats['images_ok']} dl={stats['images_downloaded']} coords_ok={stats['coords_ok']}")

        if modified:
            pf.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")

    REPORT_PATH.write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n=== MEDIA & COORDS SUMMARY ===")
    print(f"Total objects:      {stats['total_objects']}")
    print(f"Real local images:  {stats['images_ok']} (newly downloaded: {stats['images_downloaded']})")
    print(f"Placeholders:       {stats['images_placeholder']}")
    print(f"Valid coordinates:  {stats['coords_ok']} (newly fetched: {stats['coords_fetched']})")


if __name__ == "__main__":
    main()
