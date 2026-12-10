# V17 changelog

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
