"""Offline end-to-end checks of the Discord layer using fake users, messages and interactions.

No network is used. discord.py must be installed (it is in requirements.txt).
"""
import asyncio
import dataclasses
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
pytest.importorskip("discord")

os.environ.setdefault("DISCORD_TOKEN", "test-token")
os.environ.setdefault("OWNER_USER_ID", "1245550989071749213")
os.environ["DB_PATH"] = str(Path(tempfile.mkdtemp()) / "flow.sqlite3")

import bot as botmod  # noqa: E402
import profiles  # noqa: E402
from story import FRIEND_PAGES, PAGES  # noqa: E402

FRIEND_ID = profiles.PROFILES["friend"].recipient_id
HER_ID = profiles.PROFILES["her"].recipient_id


class FakeMessage:
    _next_id = 1000

    def __init__(self):
        self.id = FakeMessage._next_id
        FakeMessage._next_id += 1
        self.edits: list[dict] = []

    async def edit(self, **kw):
        self.edits.append(kw)
        return self


class FakeUser:
    def __init__(self, user_id, name="tester"):
        self.id = user_id
        self.display_name = name
        self.created_at = datetime(2021, 3, 5, tzinfo=timezone.utc)
        self.sent: list[dict] = []
        self.messages: list[FakeMessage] = []
        self.dm_channel = None

    async def send(self, content=None, **kw):
        self.sent.append({"content": content, **kw})
        msg = FakeMessage()
        self.messages.append(msg)
        return msg


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    async def no_sleep(_):
        return None

    monkeypatch.setattr(botmod.asyncio, "sleep", no_sleep)
    for uid in (FRIEND_ID, HER_ID, botmod.OWNER_USER_ID):
        botmod.store.delete_session(uid)
        botmod.store.set_setting(f"optout:{uid}", "0")
    for key in ("her", "friend"):
        botmod.store.set_armed(False, "not_armed", key)
    yield


def run(coro):
    return asyncio.run(coro)


def use_user(monkeypatch, user):
    async def fake_lookup(_uid):
        return user

    monkeypatch.setattr(botmod, "get_user_or_fail", fake_lookup)


# ------------------------------------------------------------------ organiser preview commands


@pytest.mark.parametrize("profile_key", ["her", "friend"])
def test_preview_command_uses_existing_profile_resolver(monkeypatch, profile_key):
    owner = FakeUser(botmod.OWNER_USER_ID, "organiser")
    use_user(monkeypatch, owner)
    monkeypatch.setattr(botmod, "start_journey", AsyncMock())
    ctx = MagicMock()
    ctx.author.id = botmod.OWNER_USER_ID
    ctx.reply = AsyncMock()

    run(botmod.preview_command.callback(ctx, profile_key))

    botmod.start_journey.assert_awaited_once_with(owner, "preview", profile_key)
    ctx.reply.assert_awaited_once()
    assert "started in your DMs" in ctx.reply.await_args.args[0]
    assert botmod.store.get_setting(f"preview_completed:{profile_key}", "0") == "0"


@pytest.mark.parametrize("profile_key", ["her", "friend"])
def test_stop_preview_command_resolves_profile_and_handles_no_active_preview(profile_key):
    ctx = MagicMock()
    ctx.author.id = botmod.OWNER_USER_ID
    ctx.reply = AsyncMock()

    run(botmod.stop_preview_command.callback(ctx, profile_key))

    ctx.reply.assert_awaited_once()
    assert "There isn't an active" in ctx.reply.await_args.args[0]


# ------------------------------------------------------------------ one-card opening (no multi-message countdown)

@pytest.mark.parametrize("key,uid", [("friend", FRIEND_ID), ("her", HER_ID)])
def test_start_journey_sends_one_opening_card_without_countdown(monkeypatch, key, uid):
    user = FakeUser(uid)
    use_user(monkeypatch, user)
    run(botmod.start_journey(user, "birthday", key))
    assert len(user.sent) == 1
    assert "embed" in user.sent[0]
    assert botmod.store.get_session(uid)["step_index"] == 0
    if key == "her":
        embed = user.sent[0]["embed"]
        buttons = user.sent[0]["view"].children
        assert any(getattr(button, "url", "") == profiles.PROFILES["her"].video_url for button in buttons)
        assert any(button.label == "Watch the birthday video" for button in buttons)
        assert any(button.label == "Next" for button in buttons)


# ------------------------------------------------------------------ placeholders and stats

def test_cloudline_personal_page_is_short_and_fully_filled(monkeypatch):
    owner = FakeUser(botmod.OWNER_USER_ID, "organiser")
    use_user(monkeypatch, owner)
    index = next(i for i, p in enumerate(FRIEND_PAGES) if "best friend" in p.title.casefold())
    botmod.store.save_session(owner.id, "preview", index, None, profile_key="friend")
    run(botmod.send_current_page(owner))
    embed = owner.sent[-1]["embed"]
    assert "Piash" in embed.description and "Cloudline" in embed.description
    assert len(embed.description) < 900


# ------------------------------------------------------------------ no hidden media chapters by default

def test_no_hidden_photo_or_voice_chapters_are_in_the_story():
    assert len(profiles.PROFILES["her"].pages) == 4
    assert len(profiles.PROFILES["friend"].pages) == 4


# ------------------------------------------------------------------ final page buttons

@pytest.mark.parametrize("key", ["her", "friend"])
def test_final_view_has_unique_ids_and_respects_discord_limits(key):
    view = botmod.BirthdayFinalView(botmod.bot, key)
    ids = [c.custom_id for c in view.children]
    assert len(ids) == len(set(ids)) and len(ids) <= 25
    rows: dict[int, int] = {}
    for child in view.children:
        rows[child.row if child.row is not None else 0] = rows.get(child.row if child.row is not None else 0, 0) + 1
    assert all(count <= 5 for count in rows.values())
    labels = " ".join(c.label for c in view.children)
    assert "Save this card" in labels
    assert "Leave a reply · optional" in labels and "Finish" in labels
    assert "Play a quick game" not in labels and "Open the note" not in labels


def test_final_page_has_clear_optional_actions_and_privacy_note(monkeypatch):
    user = FakeUser(FRIEND_ID)
    use_user(monkeypatch, user)
    n = len(profiles.PROFILES["friend"].pages)
    botmod.store.save_session(user.id, "birthday", n, None, profile_key="friend")
    run(botmod.send_current_page(user))
    description = user.sent[-1]["embed"].description
    labels = " ".join(button.label for button in user.sent[-1]["view"].children)
    assert "isn't anonymous" in description
    assert "Leave a reply" in labels and "Finish" in labels
    assert "Play a quick game" not in labels
    assert len(user.sent[-1]["view"].children) <= 6


def _interaction(uid):
    it = MagicMock()
    it.user.id = uid
    it.response.send_message = AsyncMock()
    it.response.edit_message = AsyncMock()
    it.response.defer = AsyncMock()
    it.followup.send = AsyncMock()
    it.edit_original_response = AsyncMock()
    it.message = MagicMock()
    it.message.edit = AsyncMock()
    it.message.embeds = []
    return it


def _button(view, fragment):
    return next(c for c in view.children if fragment in c.custom_id)


def test_keepsake_button_delivers_a_png(monkeypatch):
    async def avatar(_uid):
        return None

    monkeypatch.setattr(botmod, "fetch_avatar_bytes", avatar)
    n = len(profiles.PROFILES["her"].pages)
    botmod.store.save_session(HER_ID, "birthday", n, None, profile_key="her")
    view = botmod.BirthdayFinalView(botmod.bot, "her")
    it = _interaction(HER_ID)
    run(_button(view, "keepsake").callback(it))
    it.followup.send.assert_awaited_once()
    sent = it.followup.send.await_args.kwargs
    assert sent["file"].filename == "birthday_keepsake.png"
    assert sent["file"].fp.read(4) == b"\x89PNG"


def test_reply_button_refuses_when_the_journey_is_not_at_the_final_page():
    view = botmod.BirthdayFinalView(botmod.bot, "her")  # no session saved
    it = _interaction(HER_ID)
    run(_button(view, "reply").callback(it))
    assert it.response.send_message.await_args.kwargs.get("ephemeral") is True


def test_her_final_menu_has_only_the_relevant_actions(monkeypatch):
    user = FakeUser(HER_ID)
    n = len(profiles.PROFILES["her"].pages)
    botmod.store.save_session(user.id, "birthday", n, None, profile_key="her")
    run(botmod.send_current_page(user))
    labels = [button.label for button in user.sent[-1]["view"].children]
    assert labels == ["Back", "Save this card", "Leave a reply · optional", "Finish"]
    assert "no need to reply" in user.sent[-1]["embed"].description.casefold()


# ------------------------------------------------------------------ no typed passphrases

def test_story_does_not_require_random_words_to_advance():
    from story import PAGES, FRIEND_PAGES
    text = "\n".join(page.description.casefold() for page in (*PAGES, *FRIEND_PAGES))
    assert "type `blow`" not in text
    assert "random word" not in text
    assert "type the word" not in text


def test_next_button_advances_by_editing_the_same_message(monkeypatch):
    user = FakeUser(HER_ID)
    botmod.store.save_session(HER_ID, "preview", 0, None, profile_key="her")
    view = botmod.BirthdayPageView("her", 0, video_url=profiles.PROFILES["her"].video_url)
    button = _button(view, "next:her:0")
    interaction = _interaction(HER_ID)
    interaction.user = user
    run(button.callback(interaction))
    assert botmod.store.get_session(HER_ID)["step_index"] == 1
    interaction.response.edit_message.assert_awaited_once()
    assert interaction.response.edit_message.await_args.kwargs["view"].children
    assert not user.sent  # no second DM is created for a normal page change


def test_stale_next_button_cannot_skip_a_chapter(monkeypatch):
    user = FakeUser(HER_ID)
    botmod.store.save_session(HER_ID, "preview", 1, None, profile_key="her")
    monkeypatch.setattr(botmod, "send_current_page", AsyncMock())
    view = botmod.BirthdayPageView("her", 0)
    interaction = _interaction(HER_ID)
    interaction.user = user
    run(_button(view, "next:her:0").callback(interaction))
    assert botmod.store.get_session(HER_ID)["step_index"] == 1
    botmod.send_current_page.assert_not_awaited()


def test_candle_button_edits_ascii_and_continues(monkeypatch):
    user = FakeUser(HER_ID)
    candle_index = next(i for i, page in enumerate(profiles.PROFILES["her"].pages) if page.candle_scene)
    botmod.store.save_session(HER_ID, "preview", candle_index, None, profile_key="her")
    monkeypatch.setattr(botmod, "send_current_page", AsyncMock())
    view = botmod.BirthdayPageView("her", candle_index, candle_scene=True)
    interaction = _interaction(HER_ID)
    interaction.user = user
    import discord
    interaction.message.embeds = [discord.Embed(title="Before you go", description="cake")]
    run(_button(view, "blow:her").callback(interaction))
    assert botmod.store.get_session(HER_ID)["step_index"] == candle_index + 1
    updated = interaction.response.edit_message.await_args.kwargs["embed"]
    assert "Wish made" in updated.title
    assert "WISH MADE" not in updated.description.upper()
    assert "CAKE" in updated.description  # the cake stays; the candles are gone
    botmod.send_current_page.assert_awaited_once_with(user, message=interaction.message)


def test_final_card_back_button_returns_to_last_story_page(monkeypatch):
    user = FakeUser(HER_ID)
    use_user(monkeypatch, user)
    n = len(profiles.PROFILES["her"].pages)
    botmod.store.save_session(HER_ID, "preview", n, None, profile_key="her")
    view = botmod.BirthdayFinalView(botmod.bot, "her")
    interaction = _interaction(HER_ID)
    interaction.user = user
    run(_button(view, "final-back:her").callback(interaction))
    assert botmod.store.get_session(HER_ID)["step_index"] == n - 1
    interaction.response.edit_message.assert_awaited_once()
    assert not user.sent
