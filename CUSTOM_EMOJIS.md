# V17 Original Discord Emoji Pack

The repository includes the complete original V17 pack: **14 static PNGs and 5 animated GIFs**. The emoji links supplied as references informed the visual direction only; this artwork uses its own names and designs.

Each file is a separate transparent 128×128 image. Animated GIFs loop continuously, and every file must remain below 256 KiB. The authoritative filename/key list is `emoji_pack/manifest.json`.

The bot uses the aliases from `brand_emojis.py`. Until application emoji IDs are uploaded and saved locally in `app_emojis.json`, it displays a compact typographic fallback.

Validate the complete pack without contacting Discord:

```bash
python upload_app_emojis.py --dry-run
```

After reviewing the artwork, set `APPLICATION_ID` and `DISCORD_TOKEN` in `.env`, then upload:

```bash
python upload_app_emojis.py
```

The uploader reads only the explicit manifest, checks dimensions, transparency, looping GIFs and the under-256-KiB limit. It keeps an existing application emoji with the same name rather than silently replacing its artwork. Restart the bot after upload so it loads the generated `app_emojis.json`.

See [Discord's application emoji documentation](https://discord.com/developers/docs/resources/emoji) for current platform limits.
