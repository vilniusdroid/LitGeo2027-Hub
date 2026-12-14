#!/usr/bin/env python3
"""
One-command pack expansion for LitGeo 2027 Hub:
Adds a new JSON object pack, deduplicates against all existing packs,
rebuilds manifest.json, and fetches Wikimedia photos + coordinates.

Example:
  python scripts/add_pack.py path/to/naujas_rinkinys.json --title "Naujas rinkinys"
"""
import argparse
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description="Add a new object pack with zero duplicates + auto Wikimedia media/coords.")
    parser.add_argument("pack_json", help="Path to new pack JSON file")
    parser.add_argument("--title", default="", help="Display title for the pack")
    parser.add_argument("--desc", default="", help="Description for the pack")
    args = parser.parse_args()

    py = sys.executable
    cmd1 = [py, str(SCRIPTS / "merge_and_dedupe.py"), "--add", args.pack_json]
    if args.title:
        cmd1 += ["--title", args.title]
    if args.desc:
        cmd1 += ["--desc", args.desc]

    print("Step 1/2: Merging, deduplicating, and updating manifest.json...")
    subprocess.run(cmd1, check=True)

    print("Step 2/2: Fetching Wikimedia WebP photos and coordinates...")
    cmd2 = [py, str(SCRIPTS / "fetch_media_and_coords.py")]
    subprocess.run(cmd2, check=True)
    print("Done! Reload LitGeo 2027 Hub to study your new pack.")


if __name__ == "__main__":
    main()
