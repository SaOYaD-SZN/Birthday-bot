import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from profiles import DEFAULT_HER_VIDEO_URL, PROFILES, get_profile, read_schedule, resolve_video_url  # noqa: E402


def test_profiles_have_separate_recipients_and_schedule():
    her = get_profile("her")
    friend = get_profile("friend")
    assert her.recipient_id == 1238018741506150442
    assert friend.recipient_id == 1014142376995991663
    assert her.recipient_id != friend.recipient_id
    assert her.scheduled_at == datetime(2027, 1, 25, 0, 1, tzinfo=ZoneInfo("Asia/Dhaka"))
    assert friend.scheduled_at == datetime(2026, 12, 17, 0, 1, tzinfo=ZoneInfo("Asia/Dhaka"))
    assert set(PROFILES) == {"her", "friend"}


def test_profile_aliases_and_invalid_names():
    assert get_profile("january").key == "her"
    assert get_profile("bestfriend").key == "friend"
    try:
        get_profile("unknown")
    except ValueError as exc:
        assert "her" in str(exc) and "friend" in str(exc)
    else:
        raise AssertionError("Unknown profile should be rejected")


def test_old_v9_friend_default_is_migrated(monkeypatch):
    monkeypatch.setenv("FRIEND_BIRTHDAY_AT", "2027-12-17T00:01:00+06:00")
    result = read_schedule("FRIEND_BIRTHDAY_AT", "2026-12-17T00:01:00+06:00")
    assert result == datetime(2026, 12, 17, 0, 1, tzinfo=ZoneInfo("Asia/Dhaka"))


def test_custom_friend_schedule_is_preserved(monkeypatch):
    monkeypatch.setenv("FRIEND_BIRTHDAY_AT", "2026-12-18T01:15:00+06:00")
    result = read_schedule("FRIEND_BIRTHDAY_AT", "2026-12-17T00:01:00+06:00")
    assert result == datetime(2026, 12, 18, 1, 15, tzinfo=ZoneInfo("Asia/Dhaka"))


def test_saida_video_defaults_when_env_value_is_blank():
    assert resolve_video_url("", "", DEFAULT_HER_VIDEO_URL) == (
        "https://videotourl.com/videos/1796284290027-3c801929-6df4-40d7-ac64-9226b41973d9.mp4"
    )


def test_saida_video_can_be_disabled_intentionally():
    assert resolve_video_url("off", "", DEFAULT_HER_VIDEO_URL) == ""


def test_saida_video_keeps_explicit_custom_url():
    assert resolve_video_url("https://example.com/custom.mp4", "", DEFAULT_HER_VIDEO_URL) == (
        "https://example.com/custom.mp4"
    )
