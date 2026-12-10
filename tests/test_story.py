import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from story import PAGES, FRIEND_PAGES, REQUIRED_VISUAL_ASSETS, pending_visual_assets, validate_story
from profiles import PROFILES


def test_each_profile_has_four_short_pages_and_safe_asset_targets():
    validate_story()
    assert len(PAGES) == len(FRIEND_PAGES) == 4
    for page in (*PAGES, *FRIEND_PAGES):
        assert page.title.strip() and page.description.strip()
        assert len(page.description) < 900
        assert page.asset and not Path(page.asset).is_absolute() and ".." not in Path(page.asset).parts
    assert PAGES[0].video is True
    assert PAGES[-1].candle_scene and FRIEND_PAGES[-1].candle_scene
    assert len(PROFILES["her"].pages) == len(PROFILES["friend"].pages) == 4


def test_story_is_short_and_conversational_not_poem_song_chapters():
    all_text = "\n".join(p.title + "\n" + p.description for p in (*PAGES, *FRIEND_PAGES))
    assert "Saida" in all_text and "Piash" in all_text and "Cloudline" in all_text
    assert "STEAMer ACADEMY" in all_text
    assert "Chief Moderator" in all_text
    assert "Some people bring a little light" in PAGES[1].description
    assert "More little adventures" in FRIEND_PAGES[1].description
    assert "random word" not in all_text.casefold()
    assert "type `blow`" not in all_text.casefold()
    assert "verse" not in all_text.casefold() and "chorus" not in all_text.casefold()


def test_video_and_birthdays_are_correct():
    from profiles import DEFAULT_HER_VIDEO_URL
    assert PROFILES["her"].scheduled_at.isoformat() == "2027-01-25T00:01:00+06:00"
    assert PROFILES["friend"].scheduled_at.isoformat() == "2026-12-17T00:01:00+06:00"
    assert PROFILES["her"].video_url == DEFAULT_HER_VIDEO_URL
    assert PAGES[0].video and not any(page.video for page in PAGES[1:])


def test_generated_visual_assets_are_all_present():
    pending = pending_visual_assets(ROOT)
    assert len(REQUIRED_VISUAL_ASSETS["brand"]) == 2
    assert len(REQUIRED_VISUAL_ASSETS["her"]) == 4
    assert len(REQUIRED_VISUAL_ASSETS["friend"]) == 4
    assert pending == []



def test_each_journey_has_two_curated_track_links_on_its_opening_card():
    assert [track.title for track in PAGES[0].music_tracks] == [
        "Hasi (Female Version)",
        "Khaabon Ke Parinday",
    ]
    assert [track.title for track in FRIEND_PAGES[0].music_tracks] == [
        "Tera Yaar Hoon Main",
        "Blue Bird",
    ]
    assert PAGES[0].music_tracks[0].url == "https://www.youtube.com/watch?v=Zvp-VBmoPmI"
    assert FRIEND_PAGES[0].music_tracks[0].url == "https://www.youtube.com/watch?v=pUh-rdWlIcY"
    allowed_hosts = ("https://open.spotify.com/track/", "https://www.youtube.com/watch?v=")
    for page in (*PAGES, *FRIEND_PAGES):
        for track in page.music_tracks:
            assert track.url.startswith(allowed_hosts)
            assert track.button_label.startswith(("Listen · ", "Watch · "))
    assert not any(page.music_tracks for page in (*PAGES[1:], *FRIEND_PAGES[1:]))
