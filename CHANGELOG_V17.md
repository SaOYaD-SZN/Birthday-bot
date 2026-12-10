# V17–V20 changelog

## V20

- Set Saida's soundtrack to **Hasi (Female Version)** and **Khaabon Ke Parinday**, with an official Sony Music India VEVO link.
- Set Piash / Cloudline's soundtrack to **Tera Yaar Hoon Main** and **Blue Bird**, with the official T-Series video.
- Added fresh, original birthday verses for both journeys and a more openly affectionate but unpressured final note for Saida.
- Added V19-default migration coverage while preserving genuine custom_message edits.
- Bumped the bot revision and persistent component IDs to V20 so V19 preview approvals cannot arm the updated journeys.

## V19

- Replaced the earlier soundtrack picks with a more purposeful pair for each person: hopeful Hindi-film songs for Saida, and a friendship anthem plus a Naruto opening for Piash.
- Added verified official streaming / music-video links and changed the interface wording so it supports both Spotify and YouTube.
- Rewrote the story pages and final notes with more specific, original language, including a new short poem and a natural Bangla birthday wish for Saida.
- Added migration handling so unchanged V18 default notes update while personal edits remain preserved.
- Bumped the application revision and persistent button IDs to V19; fresh previews are required before arming.

## V18

## V18

- Added two optional Spotify track buttons to each opening card, with a gentle/bright pair for Saida and an anime-film / piano pair for Cloudline.
- Rewrote all eight story pages with more natural, specific writing and short original poetic lines.
- Expanded both final personal notes while keeping Saida's tone respectful and unpressured and Piash's note friendship-first.
- Added tests for safe track URLs, opening-page placement and migration from previous built-in personal notes.
- Bumped the application revision and persistent component IDs to V18 so old preview approvals cannot arm a revised journey.

## V17

- Rewrote both personal notes in a more natural, concise voice.
- Saida's birthday video remains on the first card; exact original MP4 URL preserved.
- Piash's best-friend note references anime/art interests without private relationship details or fake stats.
- Kept four short pages per profile, same-message Back/Next navigation, one-tap candle moment and optional final reply.
- Replaced the fake-stat keepsake card with a restrained postcard layout; no invented ratings, rank metrics or ID-like data.
- Added the original V17 story illustrations, animated birthday moments, application cover/banner, and all 19 custom emoji image files.
- Added explicit visual and emoji manifests plus validation/uploader tools.
- Added a visual asset report and offline tests for artwork and emoji readiness.
- Bumped application revision and persistent component custom ID version to V17 so previews must be repeated before arming.
- Preserved both birthday dates, recipient IDs, Saida's MP4 URL, privacy disclosures, and existing SQLite schema.

## Repository readiness

The story, branding and emoji artwork files are present in the repository. Run `python tools/asset_report.py --strict` and `python upload_app_emojis.py --dry-run` to validate them before production use. Review the artwork and preview both journeys in Discord before arming either schedule.
