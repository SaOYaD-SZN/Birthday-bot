"""Report V17 visual readiness and validate dimensions/frame properties when files exist."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check the V17 visual asset manifest.")
    parser.add_argument("--strict", action="store_true", help="Return exit code 1 while any planned art is missing")
    args = parser.parse_args(argv)

    from story import REQUIRED_VISUAL_ASSETS, pending_visual_assets

    manifest = json.loads((ROOT / "ASSET_MANIFEST_V17.json").read_text(encoding="utf-8"))
    pending = pending_visual_assets(ROOT)
    print("Birthday Journey V17 visual asset report")
    print(f"Story/brand assets: {len(pending)} pending / {sum(len(v) for v in REQUIRED_VISUAL_ASSETS.values())} planned")
    for path in pending:
        print(f"  PENDING  {path}")

    emoji_items = json.loads((ROOT / "emoji_pack" / "manifest.json").read_text(encoding="utf-8")).get("items", [])
    emoji_missing = [item for item in emoji_items if not (ROOT / item["path"]).is_file()]
    print(f"Custom emojis: {len(emoji_missing)} pending / {len(emoji_items)} planned")
    for item in emoji_missing:
        print(f"  PENDING  {item['name']} ({item['path']})")

    try:
        from PIL import Image
    except ImportError:
        print("Pillow is unavailable; dimensions were not checked.")
        return 1 if args.strict and (pending or emoji_missing) else 0

    expected = {}
    for item in manifest.get("branding", []):
        expected[item["path"]] = (item["format"], tuple(int(x) for x in item["size"].split("x")))
    for item in manifest.get("story_art", []):
        expected[item["path"]] = (item["format"], tuple(int(x) for x in item["size"].split("x")))

    errors = []
    for rel_path, (expected_format, expected_size) in expected.items():
        path = ROOT / rel_path
        if not path.is_file():
            continue
        try:
            with Image.open(path) as image:
                frames = getattr(image, "n_frames", 1)
                if image.format != expected_format:
                    errors.append(f"{rel_path}: expected {expected_format}, got {image.format}")
                if image.size != expected_size:
                    errors.append(f"{rel_path}: expected {expected_size}, got {image.size}")
                if expected_format == "GIF" and (frames < 2 or image.info.get("loop") != 0):
                    errors.append(f"{rel_path}: GIF must animate and loop forever (loop=0)")
                print(f"  {'OK' if not errors else 'CHECK'}       {rel_path}  {image.format} {image.width}x{image.height} frames={frames} bytes={path.stat().st_size}")
        except Exception as exc:
            errors.append(f"{rel_path}: invalid image ({exc})")

    if errors:
        print("Asset validation errors:\n - " + "\n - ".join(errors))
        return 2
    if pending or emoji_missing:
        print("Visual production is pending by design. V17 remains usable without the optional art.")
        return 1 if args.strict else 0
    print("All listed visual assets are present. Run upload_app_emojis.py --dry-run for emoji-specific checks.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
