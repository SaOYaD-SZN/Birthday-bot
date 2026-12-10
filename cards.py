"""Quiet, saveable keepsake cards with no invented stats or fake personal facts."""
from __future__ import annotations

import io

try:
    from PIL import Image, ImageDraw, ImageFont
    PIL_AVAILABLE = True
except ImportError:  # pragma: no cover
    PIL_AVAILABLE = False

W, H = 1200, 675


def _font(size: int, *, serif: bool = False, italic: bool = False, bold: bool = False):
    candidates = []
    if serif:
        candidates.extend(["DejaVuSerif-Italic.ttf" if italic else "DejaVuSerif-Bold.ttf" if bold else "DejaVuSerif.ttf"])
    else:
        candidates.extend(["DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"])
    for name in candidates:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _fit(draw, text: str, size: int, max_width: int, *, serif=False, bold=False):
    current = size
    while current > 24:
        font = _font(current, serif=serif, bold=bold)
        if draw.textlength(text, font=font) <= max_width:
            return font
        current -= 2
    return _font(24, serif=serif, bold=bold)


def _avatar(avatar_bytes: bytes | None, initials: str, size: int, bg: tuple[int, int, int]):
    base = None
    if avatar_bytes:
        try:
            base = Image.open(io.BytesIO(avatar_bytes)).convert("RGB")
            base.thumbnail((size, size), Image.Resampling.LANCZOS)
            canvas = Image.new("RGB", (size, size), bg)
            canvas.paste(base, ((size - base.width) // 2, (size - base.height) // 2))
            base = canvas
        except Exception:
            base = None
    if base is None:
        base = Image.new("RGB", (size, size), bg)
        d = ImageDraw.Draw(base)
        f = _font(size // 2, serif=True, bold=True)
        label = (initials or "*")[:1].upper()
        box = d.textbbox((0, 0), label, font=f)
        d.text(((size - (box[2] - box[0])) / 2, (size - (box[3] - box[1])) / 2 - box[1]), label, font=f, fill=(255, 255, 255))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(base.convert("RGBA"), (0, 0), mask)
    return out


def _line(draw, xy, fill, width=2):
    draw.line(xy, fill=fill, width=width)


def _base(profile_key: str):
    if profile_key == "friend":
        bg = (239, 246, 249)
        paper = (252, 253, 252)
        accent = (116, 159, 190)
        ink = (43, 61, 78)
        soft = (103, 124, 141)
    else:
        bg = (248, 241, 246)
        paper = (255, 252, 248)
        accent = (184, 139, 166)
        ink = (68, 54, 69)
        soft = (130, 108, 126)
    img = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(img)
    # A quiet paper panel, a thin double rule and two small corner marks.
    d.rounded_rectangle((36, 36, W - 36, H - 36), radius=30, fill=paper, outline=accent, width=3)
    d.rounded_rectangle((52, 52, W - 52, H - 52), radius=24, outline=(220, 211, 218), width=1)
    d.ellipse((W - 158, 76, W - 116, 118), outline=accent, width=2)
    d.ellipse((W - 145, 89, W - 129, 105), fill=accent)
    d.arc((74, H - 154, 170, H - 58), 190, 345, fill=accent, width=3)
    return img, d, accent, ink, soft


def _render(profile_key: str, name: str, alias: str, date_text: str, avatar_bytes: bytes | None) -> bytes:
    img, d, accent, ink, soft = _base(profile_key)
    friend = profile_key == "friend"
    label = "A BIRTHDAY KEEPSAKE" if not friend else "A LITTLE CLOUDLINE KEEPSAKE"
    subtitle = "A few words to keep." if not friend else "For another year of good stories."
    d.text((96, 100), label, font=_font(21, bold=True), fill=accent)
    d.text((96, 158), name or alias or "A friend", font=_fit(d, name or alias or "A friend", 58, 760, serif=True), fill=ink)
    if alias and alias.casefold() not in (name or "").casefold():
        d.text((100, 242), alias, font=_font(25, serif=True, italic=True), fill=soft)
    else:
        d.text((100, 242), subtitle, font=_font(26, serif=True, italic=True), fill=soft)
    _line(d, (98, 304, 720, 304), accent, 2)
    d.text((100, 342), subtitle, font=_font(30, serif=True), fill=ink)
    d.text((100, 408), date_text or "A day worth celebrating", font=_font(22), fill=soft)
    d.text((100, 552), "Birthday Journey", font=_font(19, bold=True), fill=accent)
    d.text((100, 580), "made with care", font=_font(17, serif=True, italic=True), fill=soft)

    avatar = _avatar(avatar_bytes, name or alias, 250, accent)
    ax, ay = 820, 200
    # Slightly offset paper-shadow disc and a single ring keep the avatar understated.
    d.ellipse((ax - 15, ay - 15, ax + 265, ay + 265), fill=(241, 233, 238) if not friend else (226, 237, 243))
    img.paste(avatar, (ax, ay), avatar)
    d = ImageDraw.Draw(img)
    d.ellipse((ax - 4, ay - 4, ax + 254, ay + 254), outline=accent, width=4)
    d.text((ax + 5, ay + 278), "FOR YOU", font=_font(16, bold=True), fill=soft)

    output = io.BytesIO()
    img.save(output, format="PNG", optimize=True)
    return output.getvalue()


def render_keepsake(
    profile_key: str,
    *,
    name: str,
    alias: str = "",
    date_text: str = "",
    avatar_bytes: bytes | None = None,
    user_id: int = 0,  # kept for API compatibility; deliberately not used as invented card content
) -> bytes | None:
    """Return a clean personal postcard PNG, or None if Pillow/rendering is unavailable."""
    if not PIL_AVAILABLE:
        return None
    try:
        return _render("friend" if profile_key == "friend" else "her", name, alias, date_text, avatar_bytes)
    except Exception:
        return None
