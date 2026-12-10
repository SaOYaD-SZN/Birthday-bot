# V17 Asset Guide

V17 deliberately retires the generic V15/V16 placeholder art. The bot remains usable without images; the page embeds simply omit their image attachment until the final assets have been generated and placed at the exact paths below.

## Required story art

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
| `branding/birthday_journey_banner.gif` | GIF | 1200×300 | Optional in-message banner |

## Status

Current V17 code package does not include final visual artwork. This is intentional because the previous generic artwork was not approved. Run:

```bash
python tools/asset_report.py
```

The report lists missing files and validates any art that has been added. The detailed creation brief is `VISUAL_ASSET_PROMPT_V17.md`.
