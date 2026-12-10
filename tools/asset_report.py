"""Validate the bundled story, branding and application-emoji assets."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check the Birthday Journey visual assets.")
    parser.add_argument("--strict", action="store_true", help="Return non-zero if any planned asset is missing")
    args = parser.parse_args(argv)

    from story import REQUIRED_VISUAL_ASSETS, pending_visual_assets

    manifest = json.loads((ROOT / "ASSET_MANIFEST_V17.json").read_text(encoding="utf-8"))
    pending = pending_visual_assets(ROOT)
    planned = sum(len(paths) for paths in REQUIRED_VISUAL_ASSETS.values())
    print("Birthday Journey V17 visual asset report")
    print(f"Story/brand assets: {planned - len(pending)}/{planned} present")
    for path in pending:
        print(f"  MISSING  {path}")

    emoji_manifest = json.loads((ROOT / "emoji_pack" / "manifest.json").read_text(encoding="utf-8"))
    emoji_items = emoji_manifest.get("items", [])
    emoji_missing = [item for item in emoji_items if not (ROOT / item["path"]).is_file()]
    print(f"Custom emoji files: {len(emoji_items) - len(emoji_missing)}/{len(emoji_items)} present")
    for item in emoji_missing:
        print(f"  MISSING  {item['name']} ({item['path']})")

    try:
        from PIL import Image
    except ImportError:
        print("Pillow is unavailable; image dimensions and animation were not checked.")
        return 1 if args.strict else 0

    expected: dict[str, tuple[str, tuple[int, int], int | None]] = {}
    for item in manifest.get("branding", []) + manifest.get("story_art", []):
        expected[item["path"]] = (
            item["format"],
            tuple(int(value) for value in item["size"].split("x")),
            item.get("frames"),
        )

    errors: list[str] = []
    for rel_path, (expected_format, expected_size, expected_frames) in expected.items():
        path = ROOT / rel_path
        if not path.is_file():
            continue
        before = len(errors)
        try:
            with Image.open(path) as image:
                frames = getattr(image, "n_frames", 1)
                if image.format != expected_format:
                    errors.append(f"{rel_path}: expected {expected_format}, got {image.format}")
                if image.size != expected_size:
                    errors.append(f"{rel_path}: expected {expected_size}, got {image.size}")
                if expected_format == "GIF":
                    if frames < 2 or image.info.get("loop") != 0:
                        errors.append(f"{rel_path}: GIF must animate and loop forever (loop=0)")
                    if expected_frames is not None and frames != expected_frames:
                        errors.append(f"{rel_path}: expected {expected_frames} frames, got {frames}")
                status = "ERROR" if len(errors) > before else "OK"
                print(f"  {status:5}  {rel_path}  {image.format} {image.width}x{image.height} frames={frames} bytes={path.stat().st_size:,}")
        except Exception as exc:
            errors.append(f"{rel_path}: invalid image ({exc})")
            print(f"  ERROR  {rel_path}: {exc}")

    if not emoji_missing:
        try:
            from upload_app_emojis import load_manifest, validate_files
            ready = validate_files(load_manifest())
            print(f"Emoji validation: {len(ready)}/{len(emoji_items)} files passed (128×128, transparent, looping GIFs, under 256 KiB).")
        except Exception as exc:
            errors.append(f"emoji validation failed: {exc}")
    elif not errors:
        print("Emoji validation skipped because one or more files are missing.")

    if errors:
        print("Validation errors:\n - " + "\n - ".join(errors))
        return 2
    if pending or emoji_missing:
        print("Some planned assets are missing; the bot can still run with available artwork.")
        return 1 if args.strict else 0
    print("All bundled visual assets passed validation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
