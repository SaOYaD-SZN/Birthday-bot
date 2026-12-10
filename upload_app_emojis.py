"""Validate and upload only the explicitly listed V17 application-owned emojis.

Generate the actual files first using VISUAL_ASSET_PROMPT_V17.md. Then set
APPLICATION_ID and DISCORD_TOKEN in .env and run:
    python upload_app_emojis.py --dry-run
    python upload_app_emojis.py
The script never uploads legacy V15/V16 emoji files or unlisted assets.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "emoji_pack" / "manifest.json"
MAX_BYTES = 256 * 1024
API = "https://discord.com/api/v10"
NAME_RE = re.compile(r"^[a-z0-9_]{2,32}$")


def load_manifest() -> dict:
    try:
        payload = json.loads(MANIFEST.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RuntimeError(f"Could not read emoji manifest: {exc}") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("items"), list):
        raise RuntimeError("emoji_pack/manifest.json has an invalid structure")
    return payload


def validate_files(payload: dict) -> list[tuple[dict, Path, bytes]]:
    try:
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError("Pillow is required to validate emoji files. Install requirements.txt.") from exc

    items = payload["items"]
    keys, names, paths = set(), set(), set()
    ready: list[tuple[dict, Path, bytes]] = []
    errors: list[str] = []

    for item in items:
        if not isinstance(item, dict):
            errors.append("Manifest contains a non-object item")
            continue
        key = str(item.get("key", ""))
        name = str(item.get("name", ""))
        relative = str(item.get("path", ""))
        animated = bool(item.get("animated"))
        path = (ROOT / relative).resolve()
        if key in keys or name in names or relative in paths:
            errors.append(f"Duplicate key/name/path: {key} / {name} / {relative}")
            continue
        keys.add(key); names.add(name); paths.add(relative)
        if not NAME_RE.fullmatch(name):
            errors.append(f"{name}: invalid Discord emoji name (2-32 lowercase letters, digits or underscores)")
            continue
        if not relative or ROOT not in path.parents:
            errors.append(f"{name}: unsafe or missing relative path")
            continue
        if animated != (path.suffix.lower() == ".gif"):
            errors.append(f"{name}: file extension does not match animated={animated}")
            continue
        if not path.is_file():
            errors.append(f"{name}: missing file {relative}")
            continue
        raw = path.read_bytes()
        if len(raw) >= MAX_BYTES:
            errors.append(f"{name}: {len(raw)} bytes; must be smaller than 256 KiB")
            continue
        try:
            with Image.open(path) as image:
                if image.size != (128, 128):
                    errors.append(f"{name}: expected 128x128, got {image.width}x{image.height}")
                    continue
                if "A" not in image.getbands() and "transparency" not in image.info:
                    errors.append(f"{name}: transparent background/alpha is required")
                    continue
                if animated and (getattr(image, "n_frames", 1) < 2 or image.info.get("loop") != 0):
                    errors.append(f"{name}: GIF must have at least 2 frames and loop=0")
                    continue
        except Exception as exc:
            errors.append(f"{name}: invalid image ({exc})")
            continue
        ready.append((item, path, raw))

    if errors:
        raise RuntimeError("Emoji pack is not ready:\n - " + "\n - ".join(errors))
    return ready


def request(token: str, method: str, path: str, body: dict | None = None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        API + path,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bot {token}",
            "Content-Type": "application/json",
            "User-Agent": "BirthdayJourneyV17/1.0 (Discord application emoji uploader)",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            raw = response.read()
            return json.loads(raw.decode("utf-8")) if raw else None
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        raise RuntimeError(f"Discord API {exc.code}: {detail}") from exc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Upload the approved V17 emoji manifest to your Discord application.")
    parser.add_argument("--dry-run", action="store_true", help="Validate all files but do not contact Discord")
    args = parser.parse_args(argv)

    payload = load_manifest()
    ready = validate_files(payload)
    print(f"Validated {len(ready)} V17 emoji files (128x128, transparent, under 256 KiB).")
    if args.dry_run:
        for item, path, raw in ready:
            print(f"READY  {item['name']:<28} {len(raw):>7} bytes  {path.relative_to(ROOT)}")
        print("Dry run only. No Discord API request was made.")
        return 0

    load_dotenv(ROOT / ".env")
    token = os.getenv("DISCORD_TOKEN", "").strip()
    app_id = os.getenv("APPLICATION_ID", "").strip()
    if not token or token in {"PUT_YOUR_BOT_TOKEN_HERE", "YOUR_BOT_TOKEN"}:
        raise RuntimeError("Missing DISCORD_TOKEN in .env. Never paste your token into chat.")
    if not app_id.isdigit():
        raise RuntimeError("Set APPLICATION_ID in .env using Developer Portal → General Information.")

    listing = request(token, "GET", f"/applications/{app_id}/emojis") or {}
    existing = {entry.get("name"): entry for entry in listing.get("items", []) if entry.get("name")}
    emoji_map: dict[str, dict] = {}
    failures: list[str] = []

    for item, _path, raw in ready:
        name = item["name"]
        emoji = existing.get(name)
        if emoji:
            print(f"KEEP   {name} (already uploaded; existing artwork is not overwritten)")
        else:
            mime = "image/gif" if item["animated"] else "image/png"
            encoded = base64.b64encode(raw).decode("ascii")
            try:
                emoji = request(
                    token,
                    "POST",
                    f"/applications/{app_id}/emojis",
                    {"name": name, "image": f"data:{mime};base64,{encoded}"},
                )
                print(f"UPLOAD {name} → {emoji.get('id')}")
                time.sleep(0.6)
            except Exception as exc:
                failures.append(f"{name}: {exc}")
                continue
        emoji_map[item["key"]] = {
            "id": str(emoji["id"]),
            "name": emoji["name"],
            "animated": bool(emoji.get("animated", item["animated"])),
        }

    out = ROOT / "app_emojis.json"
    out.write_text(json.dumps(emoji_map, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Saved {len(emoji_map)} uploaded emoji mappings to {out.name}.")
    if failures:
        print("Some uploads failed; rerun after checking the messages:\n - " + "\n - ".join(failures), file=sys.stderr)
        return 1
    print("Restart the bot so it loads the new emoji IDs.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"Emoji upload stopped: {exc}", file=sys.stderr)
        raise SystemExit(1)
