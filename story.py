"""Short, personal birthday journeys; finished V17 artwork is added later from the asset brief."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

ASSET_DIR = Path(__file__).parent / "assets"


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
            "Happy birthday, Saida. I wanted to make you something a little more personal than a quick message. "
            "I've put a few small things together here for you. I hope today feels happy, calm and properly yours.\n\n"
            "Your video is here too—watch it whenever you have a quiet moment."
        ),
        color=0xE9C6D9,
        asset="saida_opening_card.gif",
        video=True,
    ),
    Page(
        title="Hope today has a few good surprises",
        chapter="[[emoji:star]] JUST A FEW THINGS",
        description=(
            "I hope you get time for the things you enjoy, people who make you laugh, and at least one moment "
            "you'll want to remember. No big speech. Just wishing you a really good year ahead.\n\n"
            "আজকের দিনটা নিজের মতো করে উপভোগ করো। নিজের যত্ন নিও।"
        ),
        color=0xE9DCEB,
        asset="saida_daylight_card.png",
    ),
    Page(
        title="A little note from the community",
        chapter="[[emoji:flower]] FROM STEAMER ACADEMY",
        description=(
            "And from the STEAMer ACADEMY side: thank you for the time and care you give to the community. "
            "The small things you do matter too.\n\n"
            "আজকে mod queue একটু অপেক্ষা করুক—এবার তোমার দিন।"
        ),
        color=0xDCE9E7,
        asset="saida_community_card.png",
    ),
    Page(
        title="Okay, cake time.",
        chapter="[[emoji:candle]] MAKE A WISH",
        description=(
            "You don't have to tell anyone what you wished for. Just tap the button when you're ready. "
            "Hope it brings you something good."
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
            "Happy birthday, bro. Cloudline status for today: OFF DUTY. Your only assignment is to enjoy the day, "
            "get something good to eat and stay away from the mod queue for a bit."
        ),
        color=0xC7DDED,
        asset="cloudline_opening_card.gif",
    ),
    Page(
        title="Official notice: you're off duty",
        chapter="[[emoji:ticket]] CHIEF MODERATOR · OFF DUTY",
        description=(
            "Chief Moderator is OFF DUTY. No queue to clear, no server emergency to solve, no need to check every notification. "
            "We'll manage. Go enjoy your birthday, bhai.\n\n"
            "আজকে কাজ কম, মজা বেশি।"
        ),
        color=0xDCEAF2,
        asset="cloudline_offduty_card.png",
    ),
    Page(
        title="From your best friend",
        chapter="[[emoji:heart]] NO FORMAL SPEECH",
        description=(
            "Piash, I'm glad you're my best friend, bro. Hope this year brings you good art, a few anime that are actually "
            "worth the time, new things to make, and plenty of reasons to laugh. Cloudline deserves a good year.\n\n"
            "ভালো থাকিস, নিজের মতো থাকিস। সামনে আরও অনেক ভালো সময় আসুক।"
        ),
        color=0xD9E2F0,
        asset="cloudline_friend_card.png",
    ),
    Page(
        title="Cake protocol: approved.",
        chapter="[[emoji:cake]] MAKE A WISH",
        description=(
            "Make a wish and keep it classified. Tap the button when you're ready. "
            "Birthday privilege: cake first, responsibilities tomorrow."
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
    if not PAGES[0].video:
        raise ValueError("Saida's video must remain on the opening page")
    if not PAGES[-1].candle_scene or not FRIEND_PAGES[-1].candle_scene:
        raise ValueError("Both journeys must finish with one simple candle interaction")
