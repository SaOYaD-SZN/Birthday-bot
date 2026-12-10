"""V17 app-owned emoji aliases, with small typographic fallbacks before upload."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).parent
MAP_PATH = ROOT / "app_emojis.json"

FALLBACKS = {
    "cake": "◇", "bow": "♡", "star": "✧", "cloud": "∿", "envelope": "✉",
    "gift": "□", "candle": "│", "heart": "♡", "ticket": "▤", "sparkle": "✦",
    "flower": "❀", "back": "←", "next": "→", "check": "✓", "butterfly": "⟡",
    "swirl": "∿", "twinkle": "✧", "loop": "· · ·", "bunny_heart": "♡",
}


def _load() -> dict[str, dict]:
    """Load only V17 mappings; never reuse retired V15/V16 emoji IDs by accident."""
    try:
        payload = json.loads(MAP_PATH.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            return {}
        return {
            key: item for key, item in payload.items()
            if key in FALLBACKS
            and isinstance(item, dict)
            and str(item.get("name", "")).startswith("bjv17_")
            and str(item.get("id", "")).isdigit()
        }
    except (OSError, ValueError):
        return {}


EMOJI_MAP = _load()


def emoji_markup(key: str) -> str:
    item = EMOJI_MAP.get(key, {})
    emoji_id = item.get("id")
    name = item.get("name") or f"bjv17_{key}"
    if emoji_id:
        prefix = "a" if item.get("animated") else ""
        return f"<{prefix}:{name}:{emoji_id}>"
    return FALLBACKS.get(key, "·")


def render_brand_text(text: str) -> str:
    return re.sub(r"\[\[emoji:([a-z0-9_]+)\]\]", lambda m: emoji_markup(m.group(1)), text)


def button_emoji(key: str):
    item = EMOJI_MAP.get(key, {})
    emoji_id = item.get("id")
    if not emoji_id:
        return None
    try:
        import discord
    except ImportError:
        return None
    return discord.PartialEmoji(
        name=item.get("name") or f"bjv17_{key}",
        id=int(emoji_id),
        animated=bool(item.get("animated")),
    )


def loaded_emoji_count() -> int:
    return sum(bool(value.get("id")) for value in EMOJI_MAP.values())
