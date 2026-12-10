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
            "Happy birthday, Saida. Think of this as a little letter tucked between the pages of a book—"
            "something you can open slowly, not another notification to rush past. I put together a few words, "
            "two songs, and the video I wanted you to have. I hope today feels bright, peaceful, and completely yours.\n\n"
            "Your original birthday video is waiting in the button below."
        ),
        color=0xE9C6D9,
        asset="saida_opening_card.gif",
        video=True,
        music_tracks=(
            MusicTrack(
                title="Hasi (Female Version)",
                artist="Shreya Ghoshal · Ami Mishra",
                url="https://www.youtube.com/watch?v=Zvp-VBmoPmI",
                button_label="Watch · Hasi (Female Version)",
            ),
            MusicTrack(
                title="Khaabon Ke Parinday",
                artist="Alyssa Mendonsa & Mohit Chauhan",
                url="https://open.spotify.com/track/14eotumM24MhIgzidgN3Jx",
                button_label="Listen · Khaabon Ke Parinday",
            ),
        ),
    ),
    Page(
        title="Hope today has a few good surprises",
        chapter="[[emoji:star]] JUST A FEW THINGS",
        description=(
            "I hope the year ahead brings you new things to look forward to: a book you cannot put down, "
            "a song that becomes a favourite, a plan that finally works out, and people who make ordinary days lighter.\n\n"
            "May there be pages you lose time in,\n"
            "And melodies that stay;\n"
            "New paths waiting past the rain,\n"
            "And small joys along the way.\n\n"
            "Some people bring a little light wherever they go,\n"
            "In ways they may never even know.\n"
            "May this year bring you reasons to smile,\n"
            "And beautiful moments worth keeping awhile.\n\n"
            "নতুন বছরটা তোমার জন্য সুন্দর হোক। নিজের স্বপ্নগুলোকে সময় দিও, আর নিজের যত্ন নিতে ভুলো না।"
        ),
        color=0xE9DCEB,
        asset="saida_daylight_card.png",
    ),
    Page(
        title="A little note from the community",
        chapter="[[emoji:flower]] FROM STEAMER ACADEMY",
        description=(
            "A community does not become welcoming by accident. It happens because people give their time, "
            "show patience, and care about the little things. Thank you for the part you play in making "
            "STEAMer ACADEMY a place people enjoy being part of. That quiet effort matters.\n\n"
            "আজকে mod queue একটু অপেক্ষা করুক—আজকের দিনটা তোমার।"
        ),
        color=0xDCE9E7,
        asset="saida_community_card.png",
    ),
    Page(
        title="Okay, cake time.",
        chapter="[[emoji:candle]] MAKE A WISH",
        description=(
            "Before the candles go out, take one quiet moment for a wish that belongs only to you. "
            "I hope the year gives you the time, courage, and good surprises to move towards it, "
            "one small step at a time."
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
            "privileges, and zero responsibility for the mod queue. I picked one friendship anthem and one anime "
            "opening for your soundtrack. Choose your entrance music, bhai, then enjoy the day."
        ),
        color=0xC7DDED,
        asset="cloudline_opening_card.gif",
        music_tracks=(
            MusicTrack(
                title="Tera Yaar Hoon Main",
                artist="Arijit Singh · Rochak Kohli",
                url="https://www.youtube.com/watch?v=pUh-rdWlIcY",
                button_label="Watch · Tera Yaar Hoon Main",
            ),
            MusicTrack(
                title="Blue Bird",
                artist="Ikimonogakari",
                url="https://open.spotify.com/track/1WdkBwAsdznWw9xM69KmvR",
                button_label="Listen · Blue Bird",
            ),
        ),
    ),
    Page(
        title="Official notice: you're off duty",
        chapter="[[emoji:ticket]] CHIEF MODERATOR · OFF DUTY",
        description=(
            "OFFICIAL NOTICE: Chief Moderator is OFF DUTY. No queue to clear, no server emergency to solve, "
            "and no checking every notification. The team will manage. Your only tasks today are to eat something "
            "good, make something just for fun, and watch an anime episode without multitasking.\n\n"
            "আজকে কাজ কম, মজা বেশি—আজকে নিজের জন্য সময় রাখ।\n\n"
            "More little adventures, more stories to tell,\n"
            "More ridiculous jokes that somehow land well.\n"
            "New worlds to explore, new dreams to pursue,\n"
            "And countless good memories still waiting for you."
        ),
        color=0xDCEAF2,
        asset="cloudline_offduty_card.png",
    ),
    Page(
        title="From your best friend",
        chapter="[[emoji:heart]] NO FORMAL SPEECH",
        description=(
            "Piash, best-friend update: more sketchbook pages, more anime openings you never skip, "
            "more ideas that begin as jokes and somehow become projects, and more conversations that wander "
            "far away from their original topic. You're a genuinely good friend, Cloudline, and I'm glad you're my best friend.\n\n"
            "সামনে আরও অনেক গল্প, হাসি আর নতুন কাজ বাকি। নিজের মতো থাকিস, ভালো থাকিস, bro."
        ),
        color=0xD9E2F0,
        asset="cloudline_friend_card.png",
    ),
    Page(
        title="Cake protocol: approved.",
        chapter="[[emoji:cake]] MAKE A WISH",
        description=(
            "Cake protocol: APPROVED. Make a wish and keep it classified. Your only task is to tap the button. "
            "Birthday privilege: cake first, responsibilities tomorrow. The mod queue can wait for the next episode."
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
