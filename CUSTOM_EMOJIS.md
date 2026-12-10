# V17 Original Discord Emoji Pack

The emoji links supplied by the user are **style references only**. V17 does not copy their art, frames, IDs or names.

The future pack contains 14 static and 5 animated original emojis. Each must be a separate transparent 128×128 PNG/GIF, below 256 KiB. Animated GIFs must be smooth and loop forever. Details must remain legible at 24–32 px.

The authoritative filename/key list is `emoji_pack/manifest.json`. The bot uses the keys from `brand_emojis.py` and displays a compact typographic fallback until the app emoji IDs exist.

There are intentionally no actual emoji image files in this V17 source ZIP. The old V15/V16 starter pack was retired because it did not match the visual quality the user wants. Do not upload it. Generate the new files using `VISUAL_ASSET_PROMPT_V17.md`, then validate:

```bash
python upload_app_emojis.py --dry-run
```

Only after the dry run passes, set `APPLICATION_ID` and `DISCORD_TOKEN` in `.env` and run:

```bash
python upload_app_emojis.py
```

The uploader only reads the explicit V17 manifest. It does not scan random folders or upload any legacy assets. It keeps an existing app emoji with the same name rather than silently replacing artwork.

Discord application-owned emoji references can be used by the app without the `USE_EXTERNAL_EMOJIS` permission. Current Discord documentation states an application can own up to 2,000 emojis and that each upload must be below 256 KiB. See https://discord.com/developers/docs/resources/emoji.
