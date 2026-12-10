# Birthday Journey · V17

A small two-person Discord birthday DM bot for **Saida Jannat** and **Piash Talukdar (Cloudline)**. V17 improves the writing, removes unapproved generic artwork and retired starter emojis, and prepares a strict production manifest for the custom visual pack that will be generated separately.

The code is usable now: pages are short, recipients use Back/Next buttons, the same DM is edited in place, Saida's original video button is on her opening card, the candle moment is one tap, and the final reply is optional and clearly disclosed as private to the organiser. No poems/song chapters, random unlock words, mandatory quizzes, extra countdown DMs or automatic follow-up messages.

## Birthday schedules

| Profile | Recipient | Scheduled first DM | Time zone |
|---|---|---|---|
| `her` | Saida Jannat | 25 January 2027 · 00:01 | Asia/Dhaka |
| `friend` | Piash Talukdar (Cloudline) | 17 December 2026 · 00:01 | Asia/Dhaka |

Both schedules start disarmed. The bot must be online at the scheduled time. Dates and recipient IDs are configured in `.env`.

## Saida's original video

The original MP4 URL supplied by the organiser is kept on the first page:

`https://videotourl.com/videos/1796284290027-3c801929-6df4-40d7-ac64-9226b41973d9.mp4`

An explicit **Watch the birthday video** button appears on the opening card. An empty `HER_VIDEO_URL=` falls back to this default; set `HER_VIDEO_URL=off` only if intentionally disabling it. Whether Discord shows an inline video preview depends on the external host. The direct link button remains available.

## Recipient experience

Each journey has four short pages plus a final personal card.

### Saida

1. A short birthday greeting and the video button.
2. A few wishes for the year ahead, with one natural Bangla line.
3. A short STEAMer ACADEMY appreciation note.
4. A one-tap candle moment.
5. A final personal note with an optional, clearly disclosed private reply form.

Her note is warm and indirect; it does not ask for a romantic response or create pressure. It is not a poem/song recital.

### Piash / Cloudline

1. A relaxed birthday greeting and Cloudline status.
2. A friendly Chief Moderator off-duty note.
3. A best-friend note that mentions his interests in anime and art.
4. A one-tap candle moment.
5. A final friendship note with an optional private reply form.

The bot does not mention private relationship details, invent shared memories, or use fake personality stats.

## Visual artwork status

V17 intentionally does **not** ship the retired V15/V16 generic placeholder images or starter emoji art. The bot checks whether a page image exists and simply omits it when the matching file is not present. This keeps the current version clean rather than pretending the old artwork is approved.

The exact production paths and dimensions are listed in `ASSET_MANIFEST_V17.json` and `ASSET_GUIDE.md`. The new full generation/integration brief is `VISUAL_ASSET_PROMPT_V17.md` (also provided as `Birthday_Journey_V17_Visual_Asset_Prompt.txt`). Use that prompt later to create the individual story illustrations, subtle GIFs, app cover and original Discord emoji artwork.

Check what's missing:

```bash
python tools/asset_report.py
```

## Installation

Python 3.10 or newer is recommended.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Set `DISCORD_TOKEN` and `OWNER_USER_ID` in `.env`. The `APPLICATION_ID` is needed only for the future application-emoji uploader. Keep the recipient IDs and dates unless intentionally changing them.

Enable **Message Content Intent** in the Developer Portal if you want the organiser prefix commands. The bot needs permission to send DMs, embeds and attachments. Both recipients must allow DMs from the bot. Test live delivery before arming.

```bash
python bot.py
```

## Preview and scheduling

Previews are sent only to the organiser, never to Saida or Piash.

```text
!preview her
!preview friend
!doctor
!status
```

Complete each full preview through the final card and choose **Finish**. Then arm the profiles separately:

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

A code/story revision invalidates old preview approvals and disarms pending sends. Run both previews again before arming after an update.

## Original V17 application emojis (not generated yet)

`emoji_pack/manifest.json` is the authoritative list: 14 original static emojis and 5 original animated emojis. The image files are intentionally absent until the user generates and approves the V17 artwork. The old starter images are not included and will not be uploaded.

After all exact manifest files are generated, set `APPLICATION_ID` in `.env` and validate:

```bash
python upload_app_emojis.py --dry-run
```

If all files pass, upload with:

```bash
python upload_app_emojis.py
```

Restart the bot so it loads `app_emojis.json`. The uploader only reads the explicit manifest, checks 128×128 dimensions, transparency, looping GIFs and the under-256-KiB limit. It never overwrites an already uploaded emoji with the same name.

## Data and upgrades

Preserve these when updating:

- `.env` — bot token, IDs, schedules and optional settings.
- `data/birthday.sqlite3` — schedule state, progress and preview approvals.
- `personal.json` — only if you made your own wording edits; the default text has been refreshed.
- `app_emojis.json` — only after you upload the V17 emoji pack.

Never upload `.env`, the SQLite database, `personal.json` or `app_emojis.json` to a public repository. The ZIP excludes them.

## Tests and limitations

```bash
python -m pip install pytest
python -m pytest -q
python -m compileall -q .
```

Offline tests cover profile dates, story length, video placement, storage safety, personal-message migration, keepsake output, the visual manifest and emoji upload validation. Actual Discord DM delivery, live buttons, emoji uploading and the external MP4 host still require your own Discord bot token and host.
