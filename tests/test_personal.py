import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from personal import DEFAULTS, LEGACY_DEFAULT_MESSAGES, V17_DEFAULT_MESSAGES, V18_DEFAULT_MESSAGES, V19_DEFAULT_MESSAGES, load_personal


def test_missing_or_broken_file_is_safe(tmp_path):
    assert load_personal("her", tmp_path / "nope.json") == {}
    bad = tmp_path / "bad.json"
    bad.write_text("{oops", encoding="utf-8")
    assert load_personal("her", bad) == {}


def test_names_and_personal_notes_are_ready_by_default():
    her = load_personal("her")
    friend = load_personal("friend")
    assert her["nickname"] == "Saida Jannat" and her["alias"] == "Saida"
    assert "you mean a lot to me" in her["custom_message"].casefold()
    assert "তোমার জন্য" in her["custom_message"]
    assert friend["nickname"] == "Piash Talukdar" and friend["alias"] == "Cloudline"
    assert "best friend" in friend["custom_message"]
    assert "sketchbook" in friend["custom_message"] and "anime" in friend["custom_message"]


def test_values_are_cleaned_and_capped(tmp_path):
    f = tmp_path / "p.json"
    f.write_text(json.dumps({"her": {"nickname": "  Mimi ", "custom_message": "x" * 5000, "evil": "no"}, "friend": []}), encoding="utf-8")
    her = load_personal("her", f)
    assert her["nickname"] == "Mimi" and len(her["custom_message"]) == 900 and "evil" not in her
    assert load_personal("friend", f) == {}


def test_exact_v16_builtin_note_migrates_to_v17_default(tmp_path):
    payload = {"her": {"custom_message": LEGACY_DEFAULT_MESSAGES["her"]}}
    f = tmp_path / "legacy.json"
    f.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    import personal
    original = personal.PERSONAL_PATH
    try:
        personal.PERSONAL_PATH = f
        assert load_personal("her", f)["custom_message"] == DEFAULTS["her"]["custom_message"]
    finally:
        personal.PERSONAL_PATH = original



def test_exact_v17_default_note_migrates_to_v18_default(tmp_path):
    payload = {"her": {"custom_message": V17_DEFAULT_MESSAGES["her"]}}
    f = tmp_path / "v17.json"
    f.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    import personal
    original = personal.PERSONAL_PATH
    try:
        personal.PERSONAL_PATH = f
        assert load_personal("her", f)["custom_message"] == DEFAULTS["her"]["custom_message"]
    finally:
        personal.PERSONAL_PATH = original



def test_exact_v18_default_note_migrates_to_v20_default(tmp_path):
    payload = {"her": {"custom_message": V18_DEFAULT_MESSAGES["her"]}}
    f = tmp_path / "v18.json"
    f.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    import personal
    original = personal.PERSONAL_PATH
    try:
        personal.PERSONAL_PATH = f
        assert load_personal("her", f)["custom_message"] == DEFAULTS["her"]["custom_message"]
    finally:
        personal.PERSONAL_PATH = original



def test_exact_v19_default_note_migrates_to_v20_default(tmp_path):
    payload = {"her": {"custom_message": V19_DEFAULT_MESSAGES["her"]}}
    f = tmp_path / "v19.json"
    f.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    import personal
    original = personal.PERSONAL_PATH
    try:
        personal.PERSONAL_PATH = f
        assert load_personal("her", f)["custom_message"] == DEFAULTS["her"]["custom_message"]
    finally:
        personal.PERSONAL_PATH = original
