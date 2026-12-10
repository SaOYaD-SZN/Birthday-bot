import io
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import cards  # noqa: E402

pytestmark = pytest.mark.skipif(not cards.PIL_AVAILABLE, reason="Pillow not installed")


def _avatar() -> bytes:
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (128, 128), (200, 100, 80)).save(buf, "PNG")
    return buf.getvalue()


@pytest.mark.parametrize("key", ["her", "friend"])
def test_keepsake_is_a_valid_png_with_and_without_avatar(key):
    from PIL import Image

    for avatar in (_avatar(), None, b"definitely not an image"):
        png = cards.render_keepsake(key, name="Test Person", alias="Tester", date_text="1 January 2027", avatar_bytes=avatar, user_id=42)
        assert png and png[:8] == b"\x89PNG\r\n\x1a\n"
        assert Image.open(io.BytesIO(png)).size == (cards.W, cards.H)


def test_very_long_names_do_not_crash():
    png = cards.render_keepsake("friend", name="A" * 80, alias="B" * 60, date_text="17 December 2026")
    assert png


def test_render_failures_return_none(monkeypatch):
    monkeypatch.setattr(cards, "_render", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom")))
    assert cards.render_keepsake("friend", name="x") is None
