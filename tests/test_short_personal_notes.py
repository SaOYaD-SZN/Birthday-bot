import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from story import PAGES, FRIEND_PAGES
from personal import load_personal


def test_saida_gets_a_short_warm_personal_note():
    assert "Saida" in PAGES[0].title
    note = load_personal("her")["custom_message"]
    assert "you mean a lot to me" in note.casefold()
    assert "you mean a lot to me" in note.casefold()
    assert "thought you put into your words" in note
    assert "নিজের যত্ন নিও" in note
    assert len(note) < 900


def test_cloudline_gets_a_natural_best_friend_note():
    friend_text = "\n".join(p.title + "\n" + p.description for p in FRIEND_PAGES)
    assert "Piash" in friend_text and "Cloudline" in friend_text
    assert "Chief Moderator" in friend_text
    note = load_personal("friend")["custom_message"]
    assert "best friend" in note and "sketchbook" in note and "anime" in note
    assert "mod queue" in note and "Cloudline" in note
    assert "STATUS REPORT" not in note
