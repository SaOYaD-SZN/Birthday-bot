from __future__ import annotations

import asyncio
import io
import logging
import os
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import discord
from discord.ext import commands, tasks
from dotenv import load_dotenv

load_dotenv()

from cards import PIL_AVAILABLE, render_keepsake
from personal import load_personal
from profiles import PROFILES, JourneyProfile, get_profile, read_int_env
from storage import Store
from brand_emojis import button_emoji, loaded_emoji_count, render_brand_text
from story import (
    ASSET_DIR,
    CANDLE_LIT_ART,
    CANDLE_BLOWN_ART,
    MusicTrack,
    pending_visual_assets,
)

BDT = ZoneInfo("Asia/Dhaka")
ROOT = Path(__file__).parent
TOKEN = os.getenv("DISCORD_TOKEN", "").strip()
OWNER_USER_ID = read_int_env("OWNER_USER_ID")
BRAND_NAME = os.getenv("BRAND_NAME", "STEAMer ACADEMY").strip()
DB_PATH = os.getenv("DB_PATH", "data/birthday.sqlite3").strip()

if not TOKEN or TOKEN == "PUT_YOUR_BOT_TOKEN_HERE":
    raise RuntimeError("DISCORD_TOKEN is missing. Copy .env.example to .env and add your bot token.")
if OWNER_USER_ID in {profile.recipient_id for profile in PROFILES.values()}:
    raise RuntimeError("OWNER_USER_ID must be different from every birthday recipient")

store = Store(DB_PATH)
# The media fingerprint means adding/removing a photo or voice note forces a fresh preview.
APP_REVISION = "birthday-journey-v18-two-track-soundtracks-original-writing-v1"
revision_changed = store.apply_revision_safety_migration(
    APP_REVISION, tuple(PROFILES), OWNER_USER_ID
)
if revision_changed:
    for _profile in PROFILES.values():
        if store.get_status(_profile.key) not in {"sent", "sending", "already_started"}:
            _active = store.get_session(_profile.recipient_id)
            if _active and _active.get("profile_key") == _profile.key:
                store.delete_session(_profile.recipient_id)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
log = logging.getLogger("birthday-bot")

intents = discord.Intents.default()
intents.guilds = True
intents.messages = True
intents.dm_messages = True
intents.message_content = True

# Protect against double-clicks on navigation and candle buttons.
progress_locks: dict[int, asyncio.Lock] = {}


def profile_from_session(session: dict) -> JourneyProfile:
    return get_profile(str(session.get("profile_key") or "her"))


def recipient_profile_key(user_id: int) -> str | None:
    """Return the active journey for this DM author, if any.

    The organiser qualifies only while a preview session is open, so no one else can
    trigger recipient-only extras, and anyone who has stopped the journey is left alone.
    """
    if store.get_setting(f"optout:{user_id}", "0") == "1":
        return None
    session = store.get_session(user_id)
    if session and session.get("profile_key") in PROFILES:
        return str(session["profile_key"])
    for profile in PROFILES.values():
        if profile.recipient_id == user_id and store.get_status(profile.key) in {"sent", "already_started"}:
            return profile.key
    return None


def fill_placeholders(text: str, values: dict[str, str]) -> str:
    for token, value in values.items():
        text = text.replace("{" + token + "}", value)
    return text


async def placeholder_values(profile: JourneyProfile, fallback: discord.User | discord.Member, needs_stats: bool = False) -> dict[str, str]:
    """Name/alias plus optional Discord-account stats for the profile's real recipient.

    Stats come from the recipient's *public* account data (never from the organiser's, even
    in a preview) and only trigger a lookup if the page actually uses them.
    """
    personal = load_personal(profile.key)
    values = {
        "recipient": discord.utils.escape_markdown(personal.get("nickname") or fallback.display_name),
        "alias": discord.utils.escape_markdown(personal.get("alias", "")),
        "account_days": "a very large number of",
        "account_since": "a long time ago",
    }
    if needs_stats:
        target = fallback
        try:
            target = await get_user_or_fail(profile.recipient_id)
        except discord.HTTPException:
            pass
        created = getattr(target, "created_at", None)
        if created:
            values["account_days"] = f"{max(0, (datetime.now(created.tzinfo) - created).days):,}"
            values["account_since"] = f"{created:%B %Y}"
    return values


async def fetch_avatar_bytes(user_id: int) -> bytes | None:
    try:
        user = await get_user_or_fail(user_id)
        return await user.display_avatar.replace(size=256, format="png").read()
    except (discord.DiscordException, OSError):
        return None


class BirthdayNoteModal(discord.ui.Modal):
    """An optional reply form with clear, honest privacy wording."""

    def __init__(self, bot: "BirthdayBot", profile_key: str) -> None:
        super().__init__(title="A reply · completely optional", timeout=300)
        self.bot = bot
        self.profile_key = profile_key
        label = "Anything you'd like to say"
        placeholder = (
            "A thought, a birthday reply, or nothing at all…"
            if profile_key == "her"
            else "A memory, a joke, or anything you'd like to say…"
        )
        self.note = discord.ui.TextInput(
            label=label,
            placeholder=placeholder,
            style=discord.TextStyle.paragraph,
            required=False,
            max_length=1200,
        )
        self.add_item(self.note)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        session = store.get_session(interaction.user.id)
        profile = get_profile(self.profile_key)
        if (
            not session
            or session.get("profile_key") != self.profile_key
            or int(session.get("step_index", -1)) < len(profile.pages)
        ):
            await interaction.response.send_message(
                "This reply form is no longer active. Thanks for stopping by.", ephemeral=True
            )
            return

        message_text = str(self.note.value or "").strip()
        if not message_text:
            await interaction.response.send_message(
                "Nothing was sent. That's completely fine.", ephemeral=True
            )
            return

        note_key = f"note_sent:{self.profile_key}:{interaction.user.id}"
        if store.get_setting(note_key, "0") == "1":
            await interaction.response.send_message(
                "You've already sent a reply. Thank you.", ephemeral=True
            )
            return

        preview = session.get("mode") == "preview"
        try:
            organiser = self.bot.get_user(OWNER_USER_ID) or await self.bot.fetch_user(OWNER_USER_ID)
            title = "Preview reply" if preview else (
                "A reply from Piash" if self.profile_key == "friend" else "A reply from Saida"
            )
            embed = discord.Embed(
                title=title,
                description=discord.utils.escape_markdown(message_text),
                color=0xA9C8E8 if self.profile_key == "friend" else 0xD9AFC9,
                timestamp=discord.utils.utcnow(),
            )
            embed.add_field(name="From", value=discord.utils.escape_markdown(interaction.user.display_name), inline=False)
            embed.add_field(name="Journey", value=profile.label, inline=False)
            embed.set_footer(text="Sent voluntarily through the optional private reply form")
            await organiser.send(embed=embed)
        except (discord.Forbidden, discord.HTTPException):
            await interaction.response.send_message(
                "I couldn't deliver that reply right now. It wasn't posted anywhere public; you can try again later.",
                ephemeral=True,
            )
            return

        store.set_setting(note_key, "1")
        await interaction.response.send_message(
            "Your reply was sent privately to the organiser. Thank you.", ephemeral=True
        )


class BirthdayFinalView(discord.ui.View):
    """A compact final menu: go back, save, optionally reply, or finish."""

    def __init__(self, bot: "BirthdayBot", profile_key: str) -> None:
        super().__init__(timeout=None)
        self.bot = bot
        self.profile_key = profile_key
        back = discord.ui.Button(
            label="Back",
            emoji=button_emoji("back"),
            style=discord.ButtonStyle.secondary,
            custom_id=f"birthday_journey:final-back:{profile_key}:v18",
            row=0,
        )
        back.callback = self.go_back
        self.add_item(back)

        if PIL_AVAILABLE:
            keepsake = discord.ui.Button(
                label="Save this card",
                emoji=button_emoji("sparkle"),
                style=discord.ButtonStyle.secondary,
                custom_id=f"birthday_journey:keepsake:{profile_key}:v18",
                row=0,
            )
            keepsake.callback = self.open_keepsake
            self.add_item(keepsake)

        reply = discord.ui.Button(
            label="Leave a reply · optional",
            emoji=button_emoji("envelope"),
            style=discord.ButtonStyle.secondary,
            custom_id=f"birthday_journey:reply:{profile_key}:v18",
            row=0,
        )
        reply.callback = self.write_note
        finish = discord.ui.Button(
            label="Finish",
            emoji=button_emoji("check"),
            style=discord.ButtonStyle.success,
            custom_id=f"birthday_journey:finish:{profile_key}:v18",
            row=0,
        )
        finish.callback = self.finish
        self.add_item(reply)
        self.add_item(finish)

    def _session_is_active(self, interaction: discord.Interaction) -> bool:
        session = store.get_session(interaction.user.id)
        profile = get_profile(self.profile_key)
        return bool(
            session
            and session.get("profile_key") == self.profile_key
            and int(session.get("step_index", -1)) >= len(profile.pages)
        )

    async def go_back(self, interaction: discord.Interaction) -> None:
        if not self._session_is_active(interaction):
            await interaction.response.send_message("This birthday page has already been closed.", ephemeral=True)
            return
        profile = get_profile(self.profile_key)
        store.update_progress(interaction.user.id, len(profile.pages) - 1, None, 0)
        await send_current_page(interaction.user, message=interaction.message, interaction=interaction)

    async def write_note(self, interaction: discord.Interaction) -> None:
        if not self._session_is_active(interaction):
            await interaction.response.send_message("This reply option is no longer active.", ephemeral=True)
            return
        note_key = f"note_sent:{self.profile_key}:{interaction.user.id}"
        if store.get_setting(note_key, "0") == "1":
            await interaction.response.send_message("You've already sent a reply. Thank you.", ephemeral=True)
            return
        await interaction.response.send_modal(BirthdayNoteModal(self.bot, self.profile_key))

    async def open_keepsake(self, interaction: discord.Interaction) -> None:
        if not self._session_is_active(interaction):
            await interaction.response.send_message("This keepsake option is no longer active.", ephemeral=True)
            return
        await interaction.response.defer(thinking=True, ephemeral=True)
        profile = get_profile(self.profile_key)
        personal = load_personal(self.profile_key)
        avatar = await fetch_avatar_bytes(profile.recipient_id)
        png = await asyncio.to_thread(
            render_keepsake,
            self.profile_key,
            name=personal.get("nickname", ""),
            alias=personal.get("alias", ""),
            date_text=f"{profile.scheduled_at:%d %B %Y}",
            avatar_bytes=avatar,
            user_id=profile.recipient_id,
        )
        if not png:
            await interaction.followup.send("I couldn't make the card just now. Please try once more.", ephemeral=True)
            return
        embed = discord.Embed(
            title="A little keepsake",
            description="This one's yours. Save the image if you'd like to keep it.",
            color=0xD6E7F2 if self.profile_key == "friend" else 0xE9C6D9,
        )
        embed.set_image(url="attachment://birthday_keepsake.png")
        await interaction.followup.send(
            embed=embed,
            file=discord.File(io.BytesIO(png), filename="birthday_keepsake.png"),
            ephemeral=True,
        )

    async def finish(self, interaction: discord.Interaction) -> None:
        session = store.get_session(interaction.user.id)
        profile = get_profile(self.profile_key)
        if (
            not session
            or session.get("profile_key") != self.profile_key
            or int(session.get("step_index", -1)) < len(profile.pages)
        ):
            await interaction.response.send_message("This birthday page has already been closed.", ephemeral=True)
            return
        if session.get("mode") == "preview":
            store.set_setting(f"preview_completed:{self.profile_key}", "1")
        store.delete_session(interaction.user.id)
        store.set_setting(f"note_sent:{self.profile_key}:{interaction.user.id}", "0")
        store.set_setting(f"journey_message:{self.profile_key}:{interaction.user.id}", "")
        ending = (
            "That's it, bro. Hope you have a really good birthday. Take care."
            if self.profile_key == "friend"
            else "That's all I wanted to share. Hope you have a lovely birthday, Saida."
        )
        await interaction.response.edit_message(content=ending, embed=None, view=None, attachments=[])


class BirthdayPageView(discord.ui.View):
    """The current page is edited in place, so DMs never become a message pile."""

    def __init__(
        self,
        profile_key: str,
        page_index: int,
        video_url: str = "",
        candle_scene: bool = False,
        music_tracks: tuple[MusicTrack, ...] = (),
    ) -> None:
        super().__init__(timeout=None)
        self.profile_key = profile_key
        self.page_index = page_index

        if page_index > 0:
            back = discord.ui.Button(
                label="Back",
                emoji=button_emoji("back"),
                style=discord.ButtonStyle.secondary,
                custom_id=f"birthday_journey:back:{profile_key}:{page_index}:v18",
                row=0,
            )
            back.callback = self.go_back
            self.add_item(back)

        if candle_scene:
            candle = discord.ui.Button(
                label="Blow out the candles",
                emoji=button_emoji("candle"),
                style=discord.ButtonStyle.success,
                custom_id=f"birthday_journey:blow:{profile_key}:{page_index}:v18",
                row=0,
            )
            candle.callback = self.blow
            self.add_item(candle)
        else:
            nxt = discord.ui.Button(
                label="Next",
                emoji=button_emoji("next"),
                style=discord.ButtonStyle.primary,
                custom_id=f"birthday_journey:next:{profile_key}:{page_index}:v18",
                row=0,
            )
            nxt.callback = self.go_next
            self.add_item(nxt)

        for track in music_tracks:
            listen = discord.ui.Button(
                label=track.button_label,
                emoji="🎧",
                style=discord.ButtonStyle.link,
                url=track.url,
                row=1,
            )
            self.add_item(listen)

        if video_url:
            watch = discord.ui.Button(
                label="Watch the birthday video",
                emoji=button_emoji("star"),
                style=discord.ButtonStyle.link,
                url=video_url,
                row=1,
            )
            self.add_item(watch)

    async def _navigate(self, interaction: discord.Interaction, target_index: int) -> None:
        uid = interaction.user.id
        async with progress_locks.setdefault(uid, asyncio.Lock()):
            session = store.get_session(uid)
            if (
                not session
                or session.get("profile_key") != self.profile_key
                or int(session.get("step_index", -1)) != self.page_index
            ):
                await interaction.response.send_message("That page has moved on. Use the buttons on the latest card.", ephemeral=True)
                return

            profile = get_profile(self.profile_key)
            if self.page_index >= len(profile.pages):
                await interaction.response.send_message("You've reached the end of this part.", ephemeral=True)
                return
            if profile.pages[self.page_index].candle_scene and target_index > self.page_index:
                await interaction.response.send_message("Tap the candle button to finish this moment.", ephemeral=True)
                return

            target_index = max(0, min(target_index, len(profile.pages)))
            store.update_progress(uid, target_index, None, 0)
            try:
                await send_current_page(interaction.user, message=interaction.message, interaction=interaction)
            except discord.HTTPException:
                store.update_progress(uid, self.page_index, None, 0)
                log.exception("Could not edit the active birthday card")
                try:
                    await interaction.followup.send("That page didn't open. Use `!resume` to reopen it.", ephemeral=True)
                except discord.HTTPException:
                    pass

    async def go_next(self, interaction: discord.Interaction) -> None:
        await self._navigate(interaction, self.page_index + 1)

    async def go_back(self, interaction: discord.Interaction) -> None:
        await self._navigate(interaction, self.page_index - 1)

    async def blow(self, interaction: discord.Interaction) -> None:
        uid = interaction.user.id
        async with progress_locks.setdefault(uid, asyncio.Lock()):
            session = store.get_session(uid)
            profile = get_profile(self.profile_key)
            if (
                not session
                or session.get("profile_key") != self.profile_key
                or int(session.get("step_index", -1)) != self.page_index
                or self.page_index >= len(profile.pages)
                or not profile.pages[self.page_index].candle_scene
            ):
                await interaction.response.send_message("That candle moment has already passed.", ephemeral=True)
                return

            embed = discord.Embed(
                title="Wish made" if self.profile_key == "her" else "Cake secured",
                description=(
                    f"```text\n{CANDLE_BLOWN_ART}```\n"
                    + ("Hope the year ahead is kind to you, Saida." if self.profile_key == "her" else "Chief Moderator is officially off duty for today, bro.")
                ),
                color=0xE9C6D9 if self.profile_key == "her" else 0xC7DDED,
            )
            await interaction.response.edit_message(content=None, embed=embed, view=None, attachments=[])
            store.update_progress(uid, self.page_index + 1, None, 0)
            try:
                await asyncio.sleep(0.8)
                await send_current_page(interaction.user, message=interaction.message)
            except discord.HTTPException:
                log.exception("Could not open the final card after the candle moment")
                try:
                    await interaction.followup.send("The wish is made. Use `!resume` if the last card doesn't appear.", ephemeral=True)
                except discord.HTTPException:
                    pass


class BirthdayBot(commands.Bot):
    async def setup_hook(self) -> None:
        for profile in PROFILES.values():
            self.add_view(BirthdayFinalView(self, profile.key))
            for page_index, page in enumerate(profile.pages):
                self.add_view(
                    BirthdayPageView(
                        profile.key,
                        page_index,
                        candle_scene=page.candle_scene,
                        music_tracks=page.music_tracks,
                    )
                )
        schedule_check.start()


bot = BirthdayBot(
    command_prefix="!",
    intents=intents,
    help_command=None,
    allowed_mentions=discord.AllowedMentions.none(),
)


def is_owner(ctx: commands.Context) -> bool:
    return ctx.author.id == OWNER_USER_ID


async def get_user_or_fail(user_id: int) -> discord.User:
    return bot.get_user(user_id) or await bot.fetch_user(user_id)


def journey_message_key(profile_key: str, user_id: int) -> str:
    return f"journey_message:{profile_key}:{user_id}"


async def find_saved_journey_message(user: discord.User | discord.Member, profile_key: str):
    """Find the latest DM for this profile so resume edits rather than adds clutter."""
    dm = getattr(user, "dm_channel", None)
    if dm is None:
        creator = getattr(user, "create_dm", None)
        if creator is None:
            return None
        dm = await creator()
    raw_id = store.get_setting(journey_message_key(profile_key, user.id), "")
    if not raw_id:
        return None
    try:
        return await dm.fetch_message(int(raw_id))
    except (discord.NotFound, discord.Forbidden, discord.HTTPException, ValueError):
        return None


async def disable_saved_journey_controls(user: discord.User | discord.Member, profile_key: str) -> None:
    message = await find_saved_journey_message(user, profile_key)
    if message:
        try:
            await message.edit(view=None)
        except discord.HTTPException:
            pass


async def start_journey(user: discord.User | discord.Member, mode: str, profile_key: str) -> None:
    """Start/restart the journey and reuse its one DM card where possible."""
    store.set_setting(f"optout:{user.id}", "0")
    store.set_setting(f"note_sent:{profile_key}:{user.id}", "0")
    store.save_session(user.id, mode, 0, None, profile_key=profile_key)
    await send_current_page(user)


async def send_current_page(
    user: discord.User | discord.Member,
    message=None,
    interaction: discord.Interaction | None = None,
):
    """Render the current state; every chapter edits the same Discord DM message."""
    session = store.get_session(user.id)
    if not session:
        return None

    profile = profile_from_session(session)
    pages = profile.pages
    index = int(session["step_index"])
    mode = str(session["mode"])
    files: list[discord.File] = []
    content = None

    if index >= len(pages):
        store.update_progress(user.id, len(pages), None, 0)
        personal = load_personal(profile.key)
        personal_note = personal.get("custom_message", "").strip()
        if profile.key == "her":
            title = "One last thing, Saida"
            description = (
                "I wanted to leave you with this before you go.\n\n"
                f"{personal_note}\n\n"
                "No need to reply. I just wanted you to have it."
            )
        else:
            title = "One last thing, bro"
            description = (
                "Before you disappear back into the mod queue, one thing from me.\n\n"
                f"{personal_note}\n\n"
                "Have a good year, Cloudline. You deserve it."
            )
        description += (
            f"\n\nReply is optional. Anything you send through the reply button goes privately "
            f"to <@{OWNER_USER_ID}>. It isn't anonymous and won't be posted in the server."
        )
        if mode == "preview":
            description = "PREVIEW FOR ORGANISER\n\n" + description
        embed = discord.Embed(
            title=title,
            description=discord.utils.escape_markdown(description[:3900]),
            color=0xE9C6D9 if profile.key == "her" else 0xD6E7F2,
        )
        embed.set_footer(text="That's the whole note. No reply is expected.")
        view = BirthdayFinalView(bot, profile.key)
    else:
        page = pages[index]
        needs_stats = "{account_" in page.description or "{account_" in page.title
        values = await placeholder_values(profile, user, needs_stats)
        page_text = fill_placeholders(page.description, values)
        page_title = fill_placeholders(page.title, values)
        if page.video and profile.video_url:
            page_text += "\n\nThe video button opens the original birthday video."
        if page.music_tracks:
            soundtrack = "\n".join(
                f"• {track.title} — {track.artist}" for track in page.music_tracks
            )
            page_text += (
                "\n\n🎧 **A little soundtrack**\n"
                + soundtrack
                + "\nUse the music buttons below to open either track in Spotify."
            )
        if mode == "preview":
            page_text = "**PREVIEW FOR ORGANISER**\n\n" + page_text
        if page.candle_scene:
            page_text += "\n\n```text\n" + CANDLE_LIT_ART + "```"

        embed = discord.Embed(
            title=render_brand_text(page_title),
            description=render_brand_text(page_text[:3900]),
            color=page.color,
        )
        embed.set_author(name=render_brand_text(page.chapter))
        embed.set_footer(text=f"{index + 1:02d} / {len(pages):02d}  ·  {profile.greeting_label}")
        view = BirthdayPageView(
            profile.key,
            index,
            profile.video_url if page.video else "",
            candle_scene=page.candle_scene,
            music_tracks=page.music_tracks,
        )
        if page.asset:
            asset_path = ASSET_DIR / page.asset
            if asset_path.is_file():
                embed.set_image(url=f"attachment://{page.asset}")
                files.append(discord.File(asset_path, filename=page.asset))

    if message is None and interaction is None:
        message = await find_saved_journey_message(user, profile.key)

    try:
        if interaction is not None:
            await interaction.response.edit_message(
                content=content,
                embed=embed,
                attachments=files,
                view=view,
                allowed_mentions=discord.AllowedMentions.none(),
            )
            message = interaction.message
        elif message is not None:
            await message.edit(
                content=content,
                embed=embed,
                attachments=files,
                view=view,
                allowed_mentions=discord.AllowedMentions.none(),
            )
        else:
            message = await user.send(
                content=content,
                embed=embed,
                view=view,
                files=files,
                allowed_mentions=discord.AllowedMentions.none(),
            )
    finally:
        for file in files:
            try:
                file.close()
            except Exception:
                pass

    if message is not None:
        store.set_setting(journey_message_key(profile.key, user.id), str(message.id))
    return message


@bot.command(name="preview")
async def preview_command(ctx: commands.Context, profile_name: str = "her") -> None:
    if not is_owner(ctx):
        return
    try:
        profile = parse_profile_or_default(profile_name)
        active = store.get_session(OWNER_USER_ID)
        if active and active["mode"] == "preview" and active.get("profile_key") != profile.key:
            await ctx.reply(
                f"Your **{active.get('profile_key')}** preview is still active. Finish it or run `!stop_preview {active.get('profile_key')}` before starting the other one.",
                mention_author=False,
            )
            return
        owner = await get_user_or_fail(OWNER_USER_ID)
        store.set_setting(f"preview_completed:{profile.key}", "0")
        await start_journey(owner, "preview", profile.key)
        await ctx.reply(
            f"The **{profile.key}** preview has started in your DMs. It only messages you, not the birthday recipient. "
            "Complete the whole journey before arming this profile.",
            mention_author=False,
        )
    except ValueError as exc:
        await ctx.reply(str(exc), mention_author=False)
    except discord.Forbidden:
        await ctx.reply("I couldn't DM you. Enable DMs for this bot, then run `!preview` again.", mention_author=False)
    except discord.HTTPException as exc:
        log.exception("Preview failed: %s", exc)
        await ctx.reply("The preview could not start. Check the bot logs.", mention_author=False)


@bot.command(name="stop_preview")
async def stop_preview_command(ctx: commands.Context, profile_name: str = "her") -> None:
    if not is_owner(ctx):
        return
    try:
        profile = parse_profile_or_default(profile_name)
    except ValueError as exc:
        await ctx.reply(str(exc), mention_author=False)
        return
    session = store.get_session(OWNER_USER_ID)
    if session and session["mode"] == "preview" and session.get("profile_key") == profile.key:
        owner = await get_user_or_fail(OWNER_USER_ID)
        await disable_saved_journey_controls(owner, profile.key)
        store.delete_session(OWNER_USER_ID)
        store.set_setting(f"preview_completed:{profile.key}", "0")
        store.set_setting(f"journey_message:{profile.key}:{OWNER_USER_ID}", "")
        await ctx.reply(f"The {profile.key} preview has been stopped. Both real birthday schedules remain unchanged.", mention_author=False)
    else:
        await ctx.reply(f"There isn't an active {profile.key} preview to stop.", mention_author=False)


@bot.command(name="leave")
async def leave_command(ctx: commands.Context) -> None:
    session = store.get_session(ctx.author.id)
    if not session:
        await ctx.reply("There isn't an active birthday journey to leave. Take care. ♡", mention_author=False)
        return
    profile_key = str(session.get("profile_key") or "her")
    was_preview = session["mode"] == "preview" and ctx.author.id == OWNER_USER_ID
    await disable_saved_journey_controls(ctx.author, profile_key)
    store.delete_session(ctx.author.id)
    store.set_setting(f"journey_message:{profile_key}:{ctx.author.id}", "")
    store.set_setting(f"optout:{ctx.author.id}", "1")  # prevents a scheduled first DM if they opt out before it arrives
    if was_preview:
        store.set_setting(f"preview_completed:{profile_key}", "0")
    await ctx.reply(
        "You've left the birthday journey. No more chapters will be sent, and no explanation is needed.",
        mention_author=False,
    )


@bot.command(name="next")
async def next_command(ctx: commands.Context) -> None:
    """Text fallback for the visible Next chapter button."""
    lock = progress_locks.setdefault(ctx.author.id, asyncio.Lock())
    async with lock:
        session = store.get_session(ctx.author.id)
        if not session:
            await ctx.reply("There isn't an active birthday journey to continue.", mention_author=False)
            return
        profile = profile_from_session(session)
        index = int(session["step_index"])
        if index >= len(profile.pages):
            await ctx.reply("You've reached the final card already.", mention_author=False)
            return
        if profile.pages[index].candle_scene:
            await ctx.reply("Tap the **Blow out the candles** button on the latest card.", mention_author=False)
            return
        store.update_progress(ctx.author.id, index + 1, None, 0)
        try:
            await send_current_page(ctx.author)
            await ctx.reply("Your birthday card has moved to the next page.", mention_author=False)
        except discord.HTTPException:
            store.update_progress(ctx.author.id, index, None, 0)
            await ctx.reply("I couldn't open the next chapter. Please try the button again.", mention_author=False)


@bot.command(name="resume")
async def resume_command(ctx: commands.Context) -> None:
    lock = progress_locks.setdefault(ctx.author.id, asyncio.Lock())
    async with lock:
        session = store.get_session(ctx.author.id)
        if not session:
            await ctx.reply("There isn't an active birthday journey for this account.", mention_author=False)
            return
        try:
            await send_current_page(ctx.author)
            await ctx.reply("Your current birthday page has been reopened.", mention_author=False)
        except discord.Forbidden:
            await ctx.reply("I couldn't send you a DM. Please check your DM settings.", mention_author=False)
        except discord.HTTPException:
            log.exception("Could not resume the birthday journey")
            await ctx.reply("I couldn't reopen the page just now. Please try again.", mention_author=False)


@bot.command(name="arm")
async def arm_command(ctx: commands.Context, profile_or_confirmation: str = "", confirmation: str = "") -> None:
    if not is_owner(ctx):
        return
    # Backward-compatible: !arm confirm means the January/her profile.
    if profile_or_confirmation.casefold() == "confirm" and not confirmation:
        profile_name, confirmation = "her", "confirm"
    else:
        profile_name = profile_or_confirmation or "her"
    try:
        profile = get_profile(profile_name)
    except ValueError as exc:
        await ctx.reply(str(exc), mention_author=False)
        return
    if confirmation.casefold() != "confirm":
        await ctx.reply(
            f"The **{profile.key}** send is still off. Complete `!preview {profile.key}` first, "
            f"then type **`!arm {profile.key} confirm`**.",
            mention_author=False,
        )
        return
    if store.get_setting(f"preview_completed:{profile.key}", "0") != "1":
        await ctx.reply(
            f"Please complete the full `!preview {profile.key}` journey first. Reach the final page and choose **Finish here** or submit a sample note.",
            mention_author=False,
        )
        return
    now = datetime.now(BDT)
    if now >= profile.scheduled_at:
        await ctx.reply(
            f"The scheduled time ({profile.scheduled_at:%d %B %Y, %H:%M} Asia/Dhaka) has already passed. "
            "Update that profile's date in `.env` before arming.",
            mention_author=False,
        )
        return
    current_status = store.get_status(profile.key)
    if current_status in {"sent", "sending", "already_started"}:
        await ctx.reply(
            f"The {profile.key} birthday journey is already sent or its delivery status is uncertain. "
            "I won't arm a possible duplicate send.",
            mention_author=False,
        )
        return
    if current_status in {"send_failed", "dm_blocked"}:
        await ctx.reply(
            f"The previous {profile.key} DM attempt needs checking. Fix the DM issue, then use "
            f"`!sendnow {profile.key} confirm` to resume the saved page instead of re-arming it.",
            mention_author=False,
        )
        return
    store.set_armed(True, "armed", profile.key)
    await ctx.reply(
        f"**{profile.label}** is armed for **{profile.scheduled_at:%d %B %Y at %H:%M} Asia/Dhaka**. "
        f"Use `!disarm {profile.key}` to cancel it.",
        mention_author=False,
    )


@bot.command(name="disarm")
async def disarm_command(ctx: commands.Context, profile_name: str = "") -> None:
    if not is_owner(ctx):
        return
    if not profile_name:
        for profile in PROFILES.values():
            store.disarm(profile.key)
        await ctx.reply("Both birthday schedules are now disarmed. No automatic birthday DM will be sent.", mention_author=False)
        return
    try:
        profile = get_profile(profile_name)
    except ValueError as exc:
        await ctx.reply(str(exc), mention_author=False)
        return
    preserved = store.disarm(profile.key)
    suffix = " The delivery record was preserved." if preserved in {"sent", "sending", "already_started"} else ""
    await ctx.reply(f"The **{profile.key}** birthday schedule is disarmed.{suffix}", mention_author=False)


@bot.command(name="status")
async def status_command(ctx: commands.Context) -> None:
    if not is_owner(ctx):
        return
    lines = ["**A Little Birthday Journey · status**"]
    for profile in PROFILES.values():
        session = store.get_session(OWNER_USER_ID)
        active = bool(session and session["mode"] == "preview" and session.get("profile_key") == profile.key)
        complete = store.get_setting(f"preview_completed:{profile.key}", "0") == "1"
        lines.extend(
            [
                f"\n**{profile.label}**",
                f"Recipient: `<@{profile.recipient_id}>`",
                f"Send time: **{profile.scheduled_at:%d %B %Y, %H:%M} Asia/Dhaka**",
                f"Armed: `{'yes' if store.is_armed(profile.key) else 'no'}` · Status: `{store.get_status(profile.key)}`",
                f"Preview active: `{'yes' if active else 'no'}` · completed: `{'yes' if complete else 'no'}`",
                "Automatic follow-ups: `off`",
            ]
        )
    await ctx.reply("\n".join(lines), mention_author=False)


@bot.command(name="guide")
async def guide_command(ctx: commands.Context) -> None:
    await ctx.reply(
        "**Birthday Journey · organiser guide**\n"
        "`!preview her` — test Saida's birthday DM in your own inbox.\n"
        "`!preview friend` — test Piash's Cloudline DM in your own inbox.\n"
        "In the birthday DMs, use the **Back** and **Next** buttons. No typing is needed.\n"
        "At the cake, tap **Blow out the candles**. The same DM card moves to the final note.\n"
        "`!resume` — reopen the current page if needed. `!leave` — leave a journey.\n"
        "`!status` and `!doctor` — check the schedules and bot setup.\n"
        "`!arm her confirm` / `!arm friend confirm` — arm a schedule after its preview.\n"
        "`!disarm her` / `!disarm friend` — cancel a schedule. `!disarm` cancels both.\n"
        "`!stop_preview her` / `!stop_preview friend` — stop a preview.\n"
        "`python upload_app_emojis.py --dry-run` — validate the finished V17 emoji files before upload.\n"
        "Both birthday schedules start disarmed. Only the organiser can preview, arm, or disarm.",
        mention_author=False,
    )


def _wish_profile(name: str) -> JourneyProfile | None:
    try:
        return get_profile(name)
    except ValueError:
        return None


@bot.command(name="doctor")
async def doctor_command(ctx: commands.Context) -> None:
    """Pre-flight check so nothing surprising goes wrong on the big day."""
    if not is_owner(ctx):
        return
    now = datetime.now(BDT)
    lines = [f"**Pre-flight check** · bot time {now:%d %b %Y %H:%M} Asia/Dhaka · latency {bot.latency * 1000:.0f} ms"]
    lines.append(f"Application-owned emojis loaded: **{loaded_emoji_count()}**. Validate the bundled 19-item pack with `python upload_app_emojis.py --dry-run` before uploading.")
    missing_visuals = pending_visual_assets(ROOT)
    if missing_visuals:
        lines.append(f"Visual assets pending: **{len(missing_visuals)}**. Pages remain usable without artwork; see `VISUAL_ASSET_PROMPT_V17.md`.")
    if not PIL_AVAILABLE:
        lines.append("Warning: Pillow is not installed, so the **keepsake card** button is hidden. Run `pip install -r requirements.txt`.")
    for profile in PROFILES.values():
        problems: list[str] = []
        notes: list[str] = []
        try:
            user = await get_user_or_fail(profile.recipient_id)
            notes.append(f"recipient found (`{user.name}`)")
        except discord.HTTPException:
            problems.append("recipient ID could not be fetched")
        shared = None
        for guild in bot.guilds:
            try:
                await guild.fetch_member(profile.recipient_id)
                shared = guild.name
                break
            except discord.HTTPException:
                continue
        if shared:
            notes.append(f"shares server **{discord.utils.escape_markdown(shared)}** with the bot")
        else:
            problems.append("no shared server found, so the bot may be unable to DM them")
        if not store.get_setting(f"preview_completed:{profile.key}", "0") == "1":
            problems.append(f"preview not completed (`!preview {profile.key}`)")
        delivery_status = store.get_status(profile.key)
        if delivery_status in {"sent", "sending", "already_started"}:
            problems.append(f"delivery status is `{delivery_status}`; do not send a duplicate")
        elif delivery_status in {"send_failed", "dm_blocked"}:
            problems.append(f"previous delivery attempt is `{delivery_status}`; review and use `!sendnow {profile.key} confirm` if appropriate")
        if now >= profile.scheduled_at:
            problems.append("scheduled time has already passed")
        else:
            hours = (profile.scheduled_at - now).total_seconds() / 3600
            notes.append(f"{hours:,.0f} h until send")
        if not profile.video_url and profile.key == "her":
            problems.append("no video URL set")
        notes.append(f"{len(profile.pages)} pages, edited in one DM")
        notes.append("no automatic follow-up DMs")
        if problems:
            status = "Warning: " + "; ".join(problems)
        elif store.is_armed(profile.key):
            status = "✓ ARMED"
        else:
            status = "✓ READY TO ARM"
        lines.append(f"\n**{profile.label}**\n{status}\n" + " · ".join(notes))
    await ctx.reply("\n".join(lines), mention_author=False)


@bot.command(name="sendnow")
async def sendnow_command(ctx: commands.Context, profile_name: str = "", confirmation: str = "") -> None:
    """Safety net if the bot was offline at midnight: send a profile's journey right now."""
    if not is_owner(ctx):
        return
    profile = _wish_profile(profile_name)
    if not profile or confirmation.casefold() != "confirm":
        await ctx.reply("Usage: `!sendnow <her|friend> confirm`. This DMs the real recipient immediately.", mention_author=False)
        return
    if store.get_setting(f"preview_completed:{profile.key}", "0") != "1":
        await ctx.reply(f"Complete `!preview {profile.key}` first.", mention_author=False)
        return
    now = datetime.now(BDT)
    if now < profile.scheduled_at:
        await ctx.reply(
            f"The {profile.key} birthday is scheduled for **{profile.scheduled_at:%d %B %Y at %H:%M} Asia/Dhaka**. "
            "`!sendnow` is only available after that time; use `!arm` to schedule the birthday DM.",
            mention_author=False,
        )
        return
    if store.get_status(profile.key) in {"sent", "sending", "already_started"}:
        await ctx.reply("That journey was already sent (or may have been), so I won't risk a duplicate.", mention_author=False)
        return
    store.set_armed(False, "sending", profile.key)
    try:
        recipient = await get_user_or_fail(profile.recipient_id)
        existing = store.get_session(profile.recipient_id)
        if existing and existing.get("profile_key") == profile.key and existing.get("mode") == "birthday":
            await send_current_page(recipient)
        else:
            await start_journey(recipient, "birthday", profile.key)
        store.set_armed(False, "sent", profile.key)
        await ctx.reply(f"Sent the **{profile.key}** journey now. ", mention_author=False)
    except discord.Forbidden:
        store.set_armed(False, "dm_blocked", profile.key)
        await ctx.reply("I couldn't DM them. Their DM settings may be closed.", mention_author=False)
    except discord.HTTPException:
        store.set_armed(False, "send_failed", profile.key)
        await ctx.reply("Discord returned an error. Check the bot logs.", mention_author=False)
    except Exception:
        store.set_armed(False, "send_failed", profile.key)
        log.exception("Unexpected error while manually sending %s", profile.key)
        await ctx.reply("An unexpected error occurred. The saved page was kept; check the bot logs before retrying.", mention_author=False)


@tasks.loop(seconds=10)
async def schedule_check() -> None:
    for profile in PROFILES.values():
        if not store.is_armed(profile.key):
            continue

        now = datetime.now(BDT)
        if now < profile.scheduled_at:
            continue

        delay = now - profile.scheduled_at
        if delay > timedelta(minutes=5):
            store.set_armed(False, "missed_window", profile.key)
            try:
                owner = await get_user_or_fail(OWNER_USER_ID)
                await owner.send(
                    f"Warning: The **{profile.key}** birthday send window was missed because the bot was offline or disconnected. "
                    "Nothing was sent to the recipient. Update that profile's schedule and arm it again if needed."
                )
            except discord.HTTPException:
                log.exception("Could not notify owner that %s send window was missed", profile.key)
            continue

        # Disarm before the network request to prevent duplicate sends across loop ticks.
        store.set_armed(False, "sending", profile.key)
        try:
            recipient = await get_user_or_fail(profile.recipient_id)
            existing = store.get_session(profile.recipient_id)
            if (
                existing
                and existing["mode"] == "birthday"
                and existing.get("profile_key") == profile.key
            ):
                store.set_armed(False, "already_started", profile.key)
                continue
            await start_journey(recipient, "birthday", profile.key)
            store.set_armed(False, "sent", profile.key)
            log.info("%s birthday journey started for recipient ID %s", profile.key, profile.recipient_id)
        except discord.Forbidden:
            store.set_armed(False, "dm_blocked", profile.key)
            log.warning("Could not DM %s birthday recipient; DMs may be closed", profile.key)
            try:
                owner = await get_user_or_fail(OWNER_USER_ID)
                await owner.send(
                    f"Warning: I couldn't send the **{profile.key}** birthday DM. The recipient may have DMs disabled. "
                    "No retry will happen automatically; check their DM settings first."
                )
            except discord.HTTPException:
                log.exception("Could not notify owner about blocked %s DMs", profile.key)
        except discord.HTTPException:
            store.set_armed(False, "send_failed", profile.key)
            log.exception("%s birthday DM failed", profile.key)
            try:
                owner = await get_user_or_fail(OWNER_USER_ID)
                await owner.send(f"Warning: The **{profile.key}** birthday DM failed because of a Discord error. Check the bot logs.")
            except discord.HTTPException:
                log.exception("Could not notify owner about %s send failure", profile.key)
        except Exception:
            store.set_armed(False, "send_failed", profile.key)
            log.exception("Unexpected error while sending the %s birthday journey", profile.key)
            try:
                owner = await get_user_or_fail(OWNER_USER_ID)
                await owner.send(f"Warning: An unexpected error stopped the **{profile.key}** birthday send. The saved page was kept; check the bot logs before using `!sendnow {profile.key} confirm`.")
            except discord.HTTPException:
                log.exception("Could not notify owner about unexpected %s send failure", profile.key)


@schedule_check.before_loop
async def before_schedule_check() -> None:
    await bot.wait_until_ready()


if __name__ == "__main__":
    bot.run(TOKEN, log_handler=None)
