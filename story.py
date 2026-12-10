"""Four-page birthday journeys with original writing and optional external music links."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

ASSET_DIR = Path(__file__).parent / "assets"


@dataclass(frozen=True)
class MusicTrack:
    title: str
    artist: str
    url: str
    button_label: str


@dataclass(frozen=True)
class Page:
    title: str
    description: str
    color: int
    asset: str | None = None
    video: bool = False
    chapter: str = "A BIRTHDAY NOTE"
    image_url: str | None = None
    candle_scene: bool = False
    music_tracks: tuple[MusicTrack, ...] = ()


# Small keyboard-drawn art remains as a graceful fallback until the bespoke cake art is added.
CANDLE_LIT_ART = r"""       .-=========-.
       |    | |    |
       |    | |    |
       |    | |    |
       |           |
       |    CAKE   |
       '-----------'
"""

CANDLE_BLOWN_ART = r"""          .  .  .
       .           .
       .-=========-.
       |           |
       |    CAKE   |
       '-----------'
"""


# Asset names are stable integration targets. Missing art is intentionally omitted at runtime
# instead of showing old placeholder artwork. See VISUAL_ASSET_PROMPT_V17.md.
PAGES: tuple[Page, ...] = (
    Page(
        title="[[emoji:flower]] Happy birthday, Saida.",
        chapter="[[emoji:envelope]] A LITTLE NOTE FOR YOU",
        description=(
            "Happy birthday, Saida. I wanted this to feel a little more like a small letter than a quick notification. "
            "Nothing you need to rush through—just a few pages, a little soundtrack, and the video I wanted you to have. "
            "I hope today brings you warmth, good company, and at least one moment that feels completely yours.\n\n"
            "The video button opens your original birthday video whenever you're ready."
        ),
        color=0xE9C6D9,
        asset="saida_opening_card.gif",
        video=True,
        music_tracks=(
            MusicTrack(
                title="Iktara",
                artist="Amit Trivedi, Kavita Seth & Amitabh Bhattacharya",
                url="https://open.spotify.com/track/0RJ7HhnQxJEOpGC5Htmez4",
                button_label="Listen · Iktara",
            ),
            MusicTrack(
                title="Love You Zindagi",
                artist="Amit Trivedi & Jasleen Royal",
                url="https://open.spotify.com/track/6k3XXCE1ZzwevQlxf8dNaw",
                button_label="Listen · Love You Zindagi",
            ),
        ),
    ),
    Page(
        title="Hope today has a few good surprises",
        chapter="[[emoji:star]] JUST A FEW THINGS",
        description=(
            "I hope the year ahead is kind in the quiet ways, too: a page that holds your attention, a song that finds "
            "the right mood, and a plan that finally works out. May you keep finding little reasons to be glad you "
            "showed up for your own life.\n\n"
            "May your mornings leave room to grow,\n"
            "May good things find you as you go;\n"
            "And when the days feel full or fast,\n"
            "May gentle moments be the ones that last.\n\n"
            "আজকের দিনটা নিজের মতো করে উপভোগ করো। নিজের যত্ন নিও।"
        ),
        color=0xE9DCEB,
        asset="saida_daylight_card.png",
    ),
    Page(
        title="A little note from the community",
        chapter="[[emoji:flower]] FROM STEAMER ACADEMY",
        description=(
            "From the STEAMer ACADEMY corner, thank you for the patience, time and care you put into our community. "
            "A lot of the work that makes a place welcoming happens quietly, and it deserves to be noticed. "
            "The small things you do matter.\n\n"
            "আজকে mod queue একটু অপেক্ষা করুক—আজকের দিনটা তোমার।"
        ),
        color=0xDCE9E7,
        asset="saida_community_card.png",
    ),
    Page(
        title="Okay, cake time.",
        chapter="[[emoji:candle]] MAKE A WISH",
        description=(
            "Take a breath, make a wish, and keep it to yourself. No grand speech needed. Just a small pause "
            "for something you hope the coming year brings. I hope the next chapter gives you room to grow, "
            "people who cheer you on, and plenty of ordinary days that turn out beautifully."
        ),
        color=0xF2DCE2,
        asset="saida_cake_moment.gif",
        candle_scene=True,
    ),
)


FRIEND_PAGES: tuple[Page, ...] = (
    Page(
        title="Happy birthday, Piash!",
        chapter="[[emoji:cloud]] CLOUDLINE · BIRTHDAY MODE",
        description=(
            "Happy birthday, Piash! Cloudline status: OFF DUTY. Today's patch notes: +1 level, unlimited cake "
            "privileges, and absolutely no responsibility for the mod queue. I added two tracks for the birthday "
            "route—pick one, then go enjoy your day, bhai."
        ),
        color=0xC7DDED,
        asset="cloudline_opening_card.gif",
        music_tracks=(
            MusicTrack(
                title="Sparkle - Original Version",
                artist="RADWIMPS",
                url="https://open.spotify.com/track/1HNvADmPBGAExeyIHkcJtd",
                button_label="Listen · Sparkle",
            ),
            MusicTrack(
                title="One Summer's Day",
                artist="Joe Hisaishi",
                url="https://open.spotify.com/track/5tnSl9QmQLvlaQE482DWZh",
                button_label="Listen · One Summer's Day",
            ),
        ),
    ),
    Page(
        title="Official notice: you're off duty",
        chapter="[[emoji:ticket]] CHIEF MODERATOR · OFF DUTY",
        description=(
            "Official notice: Chief Moderator is OFF DUTY. No queue to clear, no server emergency to solve, and no need "
            "to check every notification. The team can survive without you for a day. Go eat something good, draw "
            "something fun, and watch something actually worth the time.\n\n"
            "আজকে কাজ কম, মজা বেশি।"
        ),
        color=0xDCEAF2,
        asset="cloudline_offduty_card.png",
    ),
    Page(
        title="From your best friend",
        chapter="[[emoji:heart]] NO FORMAL SPEECH",
        description=(
            "Piash, I'm genuinely glad you're my best friend. Keep making art even when the first draft looks rough, "
            "keep finding anime that make you pause at the credits, and keep turning random ideas into things. "
            "You don't need to have everything figured out this year, Cloudline.\n\n"
            "More blank pages to fill.\n"
            "More skies worth staring at.\n"
            "More stories worth staying for.\n"
            "And more days when you're the one who gets to log off first.\n\n"
            "ভালো থাকিস, নিজের মতো থাকিস। সামনে আরও অনেক ভালো সময় আসুক।"
        ),
        color=0xD9E2F0,
        asset="cloudline_friend_card.png",
    ),
    Page(
        title="Cake protocol: approved.",
        chapter="[[emoji:cake]] MAKE A WISH",
        description=(
            "Cake protocol: approved. Make a wish and keep it classified. Your only task is to tap the button. "
            "Birthday privilege: cake first, responsibilities tomorrow. The mod queue can wait until the next episode."
        ),
        color=0xE9E7D9,
        asset="cloudline_cake_moment.gif",
        candle_scene=True,
    ),
)


REQUIRED_VISUAL_ASSETS: dict[str, tuple[str, ...]] = {
    "brand": ("branding/birthday_journey_app_cover.png", "branding/birthday_journey_banner.gif"),
    "her": tuple(f"assets/{p.asset}" for p in PAGES if p.asset),
    "friend": tuple(f"assets/{p.asset}" for p in FRIEND_PAGES if p.asset),
}


def pending_visual_assets(root: Path | None = None) -> list[str]:
    base = root or Path(__file__).parent
    all_paths = [path for group in REQUIRED_VISUAL_ASSETS.values() for path in group]
    return [path for path in all_paths if not (base / path).is_file()]


def validate_story() -> None:
    if len(PAGES) != 4 or len(FRIEND_PAGES) != 4:
        raise ValueError("Each profile should have exactly four simple pages")
    for key, pages in (("her", PAGES), ("friend", FRIEND_PAGES)):
        for index, page in enumerate(pages, start=1):
            if not page.title.strip() or not page.description.strip():
                raise ValueError(f"{key} page {index} is missing text")
            if len(page.description) > 1800:
                raise ValueError(f"{key} page {index} is too long")
            if page.asset and (Path(page.asset).is_absolute() or ".." in Path(page.asset).parts):
                raise ValueError(f"{key} page {index} has an unsafe asset path")
            if len(page.music_tracks) > 2:
                raise ValueError(f"{key} page {index} has too many music buttons")
            if page.music_tracks and index != 1:
                raise ValueError(f"{key} music buttons must stay on the opening page")
            for track in page.music_tracks:
                if not track.title.strip() or not track.artist.strip() or not track.button_label.strip():
                    raise ValueError(f"{key} page {index} has an incomplete music track")
                if not track.url.startswith(("https://", "http://")):
                    raise ValueError(f"{key} page {index} has an unsafe music URL")
    if not PAGES[0].video:
        raise ValueError("Saida's video must remain on the opening page")
    if not PAGES[-1].candle_scene or not FRIEND_PAGES[-1].candle_scene:
        raise ValueError("Both journeys must finish with one simple candle interaction")
