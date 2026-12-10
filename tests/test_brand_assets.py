import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import brand_emojis
from upload_app_emojis import load_manifest, validate_files


def test_v17_emoji_manifest_has_original_explicit_names_and_no_legacy_files():
    manifest = load_manifest()
    items = manifest["items"]
    assert len(items) == 19
    assert sum(not item["animated"] for item in items) == 14
    assert sum(item["animated"] for item in items) == 5
    assert all(item["name"].startswith("bjv17_") for item in items)
    assert len({item["name"] for item in items}) == len(items)
    assert len(list((ROOT / "emoji_pack").rglob("*.png"))) == 14
    assert len(list((ROOT / "emoji_pack").rglob("*.gif"))) == 5


def test_generated_visual_pack_is_complete_and_uploadable():
    manifest = load_manifest()
    validate_files(manifest)


def test_app_emoji_text_uses_custom_markup_or_typographic_fallback(monkeypatch):
    monkeypatch.setattr(brand_emojis, "EMOJI_MAP", {})
    assert brand_emojis.render_brand_text("[[emoji:cake]] happy birthday") == "◇ happy birthday"
    monkeypatch.setattr(brand_emojis, "EMOJI_MAP", {"cake": {"id": "123", "name": "bjv17_birthday_cake", "animated": False}})
    assert brand_emojis.render_brand_text("[[emoji:cake]]") == "<:bjv17_birthday_cake:123>"


def test_emoji_manifest_is_not_bundled_with_credentials():
    assert not (ROOT / "app_emojis.json").exists()
    env_example = (ROOT / ".env.example").read_text(encoding="utf-8")
    assert "APPLICATION_ID=" in env_example
    assert "DISCORD_TOKEN=" in env_example
    assert "PUT_YOUR_BOT_TOKEN_HERE" in env_example
