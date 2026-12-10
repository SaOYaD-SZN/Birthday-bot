from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from storage import Store  # noqa: E402


def test_session_progress_persists_without_message_content(tmp_path: Path):
    store = Store(str(tmp_path / "test.sqlite3"))
    store.save_session(1234, "preview", 0, "moonbeam")
    session = store.get_session(1234)
    assert session is not None
    assert session["mode"] == "preview"
    assert session["expected_word"] == "moonbeam"
    assert "message" not in session

    store.update_progress(1234, 1, "bluebell")
    assert store.get_session(1234)["step_index"] == 1
    store.delete_session(1234)
    assert store.get_session(1234) is None


def test_schedule_defaults_to_disarmed(tmp_path: Path):
    store = Store(str(tmp_path / "test.sqlite3"))
    assert store.is_armed() is False
    assert store.get_status() == "not_armed"
    store.set_armed(True, "armed")
    assert store.is_armed() is True
    store.set_armed(False, "disarmed")
    assert store.is_armed() is False


def test_preview_completion_setting_persists(tmp_path: Path):
    store = Store(str(tmp_path / "test.sqlite3"))
    assert store.get_setting("preview_completed", "0") == "0"
    store.set_setting("preview_completed", "1")
    assert store.get_setting("preview_completed", "0") == "1"


def test_disarm_preserves_completed_delivery_state(tmp_path: Path):
    store = Store(str(tmp_path / "status.sqlite3"))
    store.set_armed(True, "armed", "her")
    store.set_armed(False, "sent", "her")
    assert store.disarm("her") == "sent"
    assert store.is_armed("her") is False
    assert store.get_status("her") == "sent"


def test_disarm_clears_pending_schedule(tmp_path: Path):
    store = Store(str(tmp_path / "status.sqlite3"))
    store.set_armed(True, "armed", "friend")
    assert store.disarm("friend") == "disarmed"
    assert store.is_armed("friend") is False
    assert store.get_status("friend") == "disarmed"


def test_revision_migration_invalidates_previews_and_disarms_pending_sends(tmp_path: Path):
    store = Store(str(tmp_path / "revision.sqlite3"))
    store.set_armed(True, "armed", "friend")
    store.set_setting("preview_completed:friend", "1")
    store.save_session(999, "preview", 2, "bluebell", profile_key="friend")

    changed = store.apply_revision_safety_migration("birthday-journey-v11-personalised", ("her", "friend"), 999)

    assert changed is True
    assert store.is_armed("friend") is False
    assert store.get_status("friend") == "revision_changed"
    assert store.get_setting("preview_completed:friend") == "0"
    assert store.get_session(999) is None
    assert store.apply_revision_safety_migration("birthday-journey-v11-personalised", ("her", "friend"), 999) is False


def test_revision_migration_preserves_uncertain_or_completed_delivery_states(tmp_path: Path):
    store = Store(str(tmp_path / "revision_preserve.sqlite3"))
    for profile, state in (("her", "sent"), ("friend", "sending")):
        store.set_armed(False, state, profile)
        store.set_setting(f"preview_completed:{profile}", "1")

    store.apply_revision_safety_migration("birthday-journey-v11-personalised", ("her", "friend"), 999)

    assert store.get_status("her") == "sent"
    assert store.get_status("friend") == "sending"
    assert store.is_armed("her") is False and store.is_armed("friend") is False
    assert store.get_setting("preview_completed:her") == "1"
    assert store.get_setting("preview_completed:friend") == "1"
