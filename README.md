# Birthday Journey · V20

A two-person Discord birthday DM experience with separate journeys for **Saida Jannat** and **Piash Talukdar (Cloudline)**.

V19 includes the working bot, both four-page journeys, original story artwork, animated cards, application emoji artwork, and organiser-only preview/scheduling controls. The visual assets are bundled in this repository; they are not waiting to be generated.

## Birthday schedules

| Profile | Recipient | Scheduled first DM | Time zone |
|---|---|---|---|
| `her` | Saida Jannat | 25 January 2027 · 00:01 | Asia/Dhaka |
| `friend` | Piash Talukdar (Cloudline) | 17 December 2026 · 00:01 | Asia/Dhaka |

Both schedules start disarmed. The bot must be online at the scheduled time. Dates and recipient IDs are configured in `.env`.

## What the recipient sees

Each journey has four short pages and a final personal card. Back/Next edits the same DM instead of creating a pile of messages. Each journey includes a one-tap candle moment, and the final reply form is optional and clearly says that replies go privately to the organiser.

- **Saida:** a letter-style opening with her original video and two heartfelt soundtrack links, an original short poem with Bangla, a STEAMer ACADEMY appreciation note, and a candle moment.
- **Piash / Cloudline:** a playful off-duty opening with a friendship anthem and an anime opening, a Chief Moderator notice, a best-friend note, and a candle moment.

### Soundtrack

Saida's opening card links **Hasi (Female Version)** by Shreya Ghoshal (Sony Music India VEVO on YouTube) and **Khaabon Ke Parinday** (Spotify). Piash's links are **Tera Yaar Hoon Main** by Arijit Singh (T-Series on YouTube) and **Blue Bird** by Ikimonogakari (Spotify). The bot opens official platform pages; it does not stream, download, or redistribute music. Both journeys include original birthday verses; no copyrighted song lyrics are reproduced.

There are no random unlock words, mandatory quizzes, countdown DMs, or automatic follow-up messages. The wording avoids invented shared memories and fake personality statistics.

## Visual assets

The V17 artwork is already included:

- 8 story visuals in `assets/` (4 per journey, including animated opening and cake moments).
- Application cover and animated banner in `branding/`.
- 19 original application emoji files in `emoji_pack/` (14 static PNGs and 5 looping GIFs).

The asset manifest is `ASSET_MANIFEST_V17.json`; emoji names and paths are defined in `emoji_pack/manifest.json`. Review the artwork before production use.

Check story/branding assets and validate the bundled emoji pack:

```bash
python tools/asset_report.py --strict
python upload_app_emojis.py --dry-run
```

The emoji uploader accepts only the explicit manifest, checks 128×128 transparent images, looping animation and the under-256-KiB limit. It does not overwrite an already uploaded emoji with the same name.

## Installation

Python 3.10 or newer is recommended.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Set `DISCORD_TOKEN` and `OWNER_USER_ID` in `.env`. `APPLICATION_ID` is needed only for the application-emoji uploader. Keep the recipient IDs and dates unless intentionally changing them.

Enable **Message Content Intent** in the Developer Portal if you want organiser prefix commands. The bot needs permission to send DMs, embeds and attachments. Both recipients must allow DMs from the bot.

```bash
python bot.py
```

## Preview and scheduling

Previews are sent only to the organiser, never to the birthday recipients.

```text
!preview her
!preview friend
!doctor
!status
```

Complete each full preview through the final card and choose **Finish**. Then arm each profile separately:

```text
!arm her confirm
!arm friend confirm
```

Other organiser commands:

```text
!stop_preview her
!stop_preview friend
!disarm her
!disarm friend
!disarm
!resume
!guide
```

A code/story/music revision invalidates old preview approvals and disarms pending sends. Run both previews again before arming after an update.

## Data and upgrades

Preserve these when updating:

- `.env` — bot token, IDs, schedules and optional settings.
- `data/birthday.sqlite3` — schedule state, progress and preview approvals.
- `personal.json` — only if you made your own wording edits.
- `app_emojis.json` — generated locally after uploading application emojis.

Never commit `.env`, the SQLite database, `personal.json` or `app_emojis.json` to a public repository. The ZIP excludes them.

## Tests

```bash
python -m pip install pytest
python -m pytest -q
python -m compileall -q .
python tools/asset_report.py --strict
python upload_app_emojis.py --dry-run
```

Offline tests cover profile dates, story length, video placement, storage safety, personal-message migration, keepsake output, visual assets and emoji upload validation. Actual Discord DM delivery, live buttons and emoji uploading still require your own Discord bot token and Discord application.
