"""Birthday journey profiles and their independent schedules."""
from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

from story import FRIEND_PAGES, PAGES, Page

BDT = ZoneInfo("Asia/Dhaka")


def read_int_env(name: str, default: str = "0") -> int:
    raw = os.getenv(name, default).strip()
    try:
        value = int(raw)
    except ValueError as exc:
        raise RuntimeError(f"{name} must be a numeric Discord user ID") from exc
    if value <= 0:
        raise RuntimeError(f"{name} must be a positive Discord user ID")
    return value


def read_schedule(name: str, default: str) -> datetime:
    raw = os.getenv(name, default).strip()
    # V9 shipped with an incorrect friend-year default (2027). Migrate only that
    # exact old default so an existing .env created from V9 is corrected safely.
    old_friend_default = "2027-12-17T00:01:00+06:00"
    corrected_friend_default = "2026-12-17T00:01:00+06:00"
    if name == "FRIEND_BIRTHDAY_AT" and raw == old_friend_default:
        raw = corrected_friend_default
    try:
        value = datetime.fromisoformat(raw)
    except ValueError as exc:
        raise RuntimeError(f"{name} must be ISO date/time, e.g. 2027-01-25T00:01:00+06:00") from exc
    if value.tzinfo is None:
        value = value.replace(tzinfo=BDT)
    return value.astimezone(BDT)


@dataclass(frozen=True)
class JourneyProfile:
    key: str
    label: str
    recipient_id: int
    scheduled_at: datetime
    pages: tuple[Page, ...]
    video_url: str = ""
    greeting_label: str = "BIRTHDAY EDITION"
    final_note_style: str = "birthday"


def active_pages(profile_key: str, pages: tuple[Page, ...]) -> tuple[Page, ...]:
    """Return the short, fixed four-page story; there are no hidden media-only chapters."""
    return pages


# Her existing January profile keeps its original recipient, story and video.
HER_RECIPIENT_ID = read_int_env(
    "HER_BIRTHDAY_USER_ID",
    os.getenv("BIRTHDAY_USER_ID", "1238018741506150442"),
)
HER_SCHEDULE = read_schedule(
    "HER_BIRTHDAY_AT",
    os.getenv("BIRTHDAY_AT", "2027-01-25T00:01:00+06:00"),
)
DEFAULT_HER_VIDEO_URL = (
    "https://videotourl.com/videos/1796284290027-3c801929-6df4-40d7-ac64-9226b41973d9.mp4"
)
# An empty HER_VIDEO_URL in an older .env must not silently hide the organiser's
# original video. Set HER_VIDEO_URL=off only when intentionally disabling it.
def resolve_video_url(primary: str | None, legacy: str | None, default: str) -> str:
    """Resolve the configured video URL; blank config means use the supplied default."""
    raw = (primary or "").strip() or (legacy or "").strip() or default.strip()
    return "" if raw.casefold() in {"off", "none", "disabled"} else raw


HER_VIDEO_URL = resolve_video_url(
    os.getenv("HER_VIDEO_URL"), os.getenv("VIDEO_URL"), DEFAULT_HER_VIDEO_URL
)

# The new December profile is a friendship-first journey for the Chief Moderator.
FRIEND_RECIPIENT_ID = read_int_env(
    "FRIEND_BIRTHDAY_USER_ID", "1014142376995991663"
)
FRIEND_SCHEDULE = read_schedule(
    "FRIEND_BIRTHDAY_AT", "2026-12-17T00:01:00+06:00"
)
FRIEND_VIDEO_URL = os.getenv("FRIEND_VIDEO_URL", "").strip()

PROFILES: dict[str, JourneyProfile] = {
    "her": JourneyProfile(
        key="her",
        label="Saida · birthday",
        recipient_id=HER_RECIPIENT_ID,
        scheduled_at=HER_SCHEDULE,
        pages=active_pages("her", PAGES),
        video_url=HER_VIDEO_URL,
        greeting_label="SAIDA · BIRTHDAY NOTE",
        final_note_style="personal",
    ),
    "friend": JourneyProfile(
        key="friend",
        label="Piash · Cloudline",
        recipient_id=FRIEND_RECIPIENT_ID,
        scheduled_at=FRIEND_SCHEDULE,
        pages=active_pages("friend", FRIEND_PAGES),
        video_url=FRIEND_VIDEO_URL,
        greeting_label="CLOUDLINE · OFF-DUTY EDITION",
        final_note_style="friendship",
    ),
}

if len({profile.recipient_id for profile in PROFILES.values()}) != len(PROFILES):
    raise RuntimeError("Each birthday profile must have a different recipient ID")
for profile in PROFILES.values():
    if profile.video_url and not profile.video_url.startswith(("https://", "http://")):
        raise RuntimeError(f"The video URL for profile '{profile.key}' must be http(s)")


def get_profile(name: str) -> JourneyProfile:
    key = name.strip().casefold()
    aliases = {"her": "her", "january": "her", "friend": "friend", "bestfriend": "friend", "best-friend": "friend"}
    key = aliases.get(key, key)
    try:
        return PROFILES[key]
    except KeyError as exc:
        raise ValueError("Choose a profile: `her` or `friend`.") from exc
