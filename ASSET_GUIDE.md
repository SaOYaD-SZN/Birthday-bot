# V17 Asset Guide

The V17 visual pack is **bundled in this repository**. These are the exact paths used by the bot and the Developer Portal artwork.

## Story artwork

| Path | Format | Dimensions | Used on |
|---|---|---:|---|
| `assets/saida_opening_card.gif` | GIF | 1200×675 | Saida opening card |
| `assets/saida_daylight_card.png` | PNG | 1200×675 | Saida year-ahead note |
| `assets/saida_community_card.png` | PNG | 1200×675 | STEAMer ACADEMY note |
| `assets/saida_cake_moment.gif` | GIF | 1200×675 | Saida candle page |
| `assets/cloudline_opening_card.gif` | GIF | 1200×675 | Piash opening card |
| `assets/cloudline_offduty_card.png` | PNG | 1200×675 | Off-duty card |
| `assets/cloudline_friend_card.png` | PNG | 1200×675 | Best-friend note |
| `assets/cloudline_cake_moment.gif` | GIF | 1200×675 | Piash candle page |

## Branding

| Path | Format | Dimensions | Use |
|---|---|---:|---|
| `branding/birthday_journey_app_cover.png` | PNG | 1200×300 | Developer Portal application cover |
| `branding/birthday_journey_banner.gif` | GIF | 1200×300 | Optional animated banner |

## Application emojis

`emoji_pack/manifest.json` is the authoritative list: 14 static PNGs and 5 animated GIFs. Each file is 128×128, transparent, and below Discord's 256-KiB upload limit. The bot uses the aliases in `brand_emojis.py` and falls back to small typographic marks until application emoji IDs are available.

## Validation

Run both checks from the repository root:

```bash
python tools/asset_report.py --strict
python upload_app_emojis.py --dry-run
```

The first validates story and branding formats, dimensions and GIF looping. The second validates all 19 emoji files without contacting Discord. To upload after reviewing the pack, set `APPLICATION_ID` in `.env` and run `python upload_app_emojis.py`. The uploader never replaces an existing emoji with the same name.
