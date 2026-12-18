---
name: syntydex
description: Use when looking for Synty Studios assets (POLYGON, SIMPLE, Sidekick, INTERFACE, ANIMATION packs) — finding a model, prop, character, FX or animation by name, checking which pack contains something, or comparing packs before buying. Uses the local `syntydex` CLI over a SQLite index of the SyntyDex catalogue.
---

# Finding Synty assets with `syntydex`

`syntydex` (in `~/bin`, from `dotfiles/bin`) searches a local SQLite index of Synty's whole asset
catalogue: every pack, and every prefab, sprite, UI element, FX and animation in it. Use it
instead of browsing syntystore.com or driving the SyntyDex web app.

## Commands

```
syntydex search "space suit"                    # all words must match; prefixes match (suit -> suits)
syntydex search bench --pack "Sci-Fi"           # only packs whose name contains the text
syntydex search walk --type Animation           # only that asset type
syntydex search helmet --limit 100 --json       # JSON rows: pack, type, category, name, path
syntydex packs "Fantasy"                        # packs by name: product line, asset count, store URL
syntydex status                                 # where the index is, how fresh it is
syntydex update                                 # check the server, rebuild if the catalogue changed
```

Asset types: `3D Prefab`, `Sprite`, `UI Prefab`, `Animation`, `FX`.

## Search habits

- Asset names are Synty file names (`SM_Prop_Bench_01`, `SM_Chr_Space_Suit_01_F`,
  `SM_Bld_Airlock_01`). Search plain words; the index splits the names into keywords.
- Every word in the query must match. If a two-word query returns nothing, search one word and
  narrow with `--pack` or `--type`.
- One empty search does not show an asset is missing. Try synonyms (`couch`/`sofa`, `dome`/`glass`/
  `roof`) before saying Synty has none.
- For counts and groupings, query the database directly:

```
sqlite3 ~/.local/share/syntydex/syntydex.db \
  "SELECT p.name, count(*) FROM assets a JOIN packs p USING (pack_id)
   WHERE a.category = 'Character' GROUP BY 1 ORDER BY 2 DESC LIMIT 20"
```

Tables: `packs(pack_id, name, product_line, store_url, source_path, icon, asset_count)`,
`assets(id, pack_id, name, path, category, asset_type, keywords, info, fps, frame_count, loop)`,
`assets_fts` (full-text), `meta`.

## What the index does and does not hold

- It holds names, pack, category, asset type and the Unity path inside the pack; animations also
  have frame rate, frame count and loop flag.
- It has no preview images, prices, polygon counts or licence terms. For those, open the pack's
  `store_url`.
- `path` is the path inside the pack as Synty ships it for Unity. It says nothing about whether the
  user owns the pack or has imported it. Check the project on disk for that.

## Freshness

The index refreshes itself: when it is more than 7 days old (`SYNTYDEX_MAX_AGE_DAYS`), the next
command asks the server whether the catalogue changed and rebuilds only if it did. A failed check
prints a warning and uses the existing index. Run `syntydex update` after Synty releases a pack.

## Rules

- The catalogue is Synty's data. The database lives in `~/.local/share/syntydex/`
  (`SYNTYDEX_HOME`); never commit it or copy it into a repository.
- The source is one public file that the SyntyDex web app itself downloads. Do not add scraping of
  other Synty endpoints, and do not loop `update --force`.
