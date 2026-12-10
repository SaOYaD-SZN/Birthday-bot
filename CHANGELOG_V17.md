# V17 changelog

- Rewrote both personal notes in a more natural, concise voice.
- Saida's birthday video remains on the first card; exact original MP4 URL preserved.
- Piash's best-friend note now references anime/art interests without private relationship details or fake stats.
- Kept four short pages per profile, same-message Back/Next navigation, one-tap candle moment and optional final reply.
- Replaced the fake-stat keepsake card with a restrained postcard layout; no invented ratings, rank metrics or ID-like data.
- Retired old V15/V16 generic story artwork and starter emoji artwork from the V17 package. Missing story art is omitted gracefully.
- Added explicit V17 visual asset manifest and production prompt.
- Added 19-item original emoji manifest (14 static, 5 animated) and a strict uploader that only accepts those named files, validates exact size/transparency/loop/size-limit, and refuses to upload incomplete placeholder packs.
- Added visual asset report tool.
- Bumped application revision and persistent component custom ID version to V17 so previews must be repeated before arming.
- Preserved both birthday dates, recipient IDs, Saida's MP4 URL, privacy disclosures, and existing SQLite schema.

## Pending by design

Final custom story illustrations, app cover/banner and 19 emoji image files are not included yet. They will be generated later from `VISUAL_ASSET_PROMPT_V17.md`; V17 will display clean text-only embeds in their absence.
