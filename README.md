# Knight of Lodis Mod Studio

A local browser app for editing and creating **classes and items** for *Tactics Ogre: The Knight of Lodis* (USA ROM) in **Knight of Lodis Recomp 1.5.0**. Built with Python 3.10+ (standard library only), it runs locally on `127.0.0.1` and outputs deterministic, data-only `.ips`/`.bps` patches—no game code is modified.

![Knight of Lodis Mod Studio — Classes tab](screenshots/studio-01-classes.png)

| In-game: 4 new classes | In-game: new items in shop |
|---|---|
| ![New classes in the class-change grid](screenshots/ingame-new-classes-grid.png) | ![New items in the weapons shop tab](screenshots/ingame-new-items-shop.png) |

## Quick Start

1. **Launch the studio** — double-click [`Knight of Lodis Mod Studio.cmd`](Knight%20of%20Lodis%20Mod%20Studio.cmd) on Windows, or run `python studio.py` to open `http://127.0.0.1:8790/` in your browser.
2. **Load your USA ROM** — the studio auto-detects `%APPDATA%\KnightOfLodisRecomp\totkol.gba` or `data\totkol.gba`, or lets you pick/upload a copy. It must be the vanilla USA ROM (SHA-1 `85a46320a31f16f5c6dda27fc094edd078dbe43d`); the ROM is not included.
3. **Open `ExampleMod` or edit vanilla data** — choose **Open → ExampleMod** (`projects/ExampleMod.json`) to explore a working template with 4 new classes and 8 new items, or edit any vanilla class/item directly.
4. **Build & Install** — click **Build patch** to validate and generate `out/<name>.ips`, `.bps`, `.gba`, and `.report.txt`, then click **Install into game** to copy the `.ips` into `%APPDATA%\KnightOfLodisRecomp\mod\` (older patches are moved to `mod\disabled\`). Modded runs get their own save files and save states (`totkol-<code>.sav`, `states-<code>/`); vanilla saves are untouched. Save states are bound to the ROM hash — a vanilla save state won't load on a modded ROM, and a modded one won't load on vanilla. Remove the patch from `mod\` to restore the vanilla game.

## Features

- **Classes** — edit player classes `1–22` (with female-variant markers) or create up to 4 new classes in free slots `60–63` from a template. Includes a class-change sprite preview (for standard male-tree classes), plus an **Advanced** toggle (sidebar) that reveals all 85 rows and low-level fields (class tree, race, flags, and extra bytes).
- **Items** — edit vanilla items `0–191` or create up to 8 new items in free slots `192–199` with their own slot icons, prices, stats, resistances, and shared in-game descriptions (**In-game description** in the editor).
- **Shop stock** — configure which vanilla and new items appear across the six shop tiers (tier 0 is stocked in every shop from the start).
- **Projects** — save and load projects as JSON in `projects/` (with `ExampleMod.json` as the template and automatic autosave after each build).
- **Build & Install** — strict model validation, deterministic `.ips`/`.bps`/patched ROM output (rebuilding `ExampleMod` untouched reproduces `ExampleMod/NewClassesAndItems.ips` byte for byte), and one-click install into `mod\`.

## Limits (stock 1.5.0)

- **4 new classes (`60–63`) and 8 new items (`192–199`) max** on the stock 1.5.0 game.
- **Up to 26 new in-game descriptions** — the class/item description boxes; identical descriptions automatically share one slot. If a 27th unique description is needed, the build stops and asks you to share an existing one.
- **Description boxes show two lines at a time** — the game's in-shop description box shows only the first two lines of an item's description; Recomp's second-screen card shows the full text (class/item description boxes also show two lines per page).
- **No custom artwork or sounds** — new classes reuse the Beast Tamer (class 22) mini-sprite on the class-change grid (their actual battle sprite and portrait still come from the template class you pick in **Appearance**); new items use their own slot icon (`192–199`) from the ROM icon archive.
- **Second-screen overlay name limit** — the last 3 new item slots (`197–199`) show a blank name in Recomp's optional second-screen item box; the game's own shop, menus, and description boxes show them normally.
- **Shop stock only** — new items are added to shop tiers, not enemy drops, treasures, or crafting recipes.
- **Verification scope** — female class-change tree access for new classes, equipping/battle behavior, the sell tab, higher shop tiers (beyond starting shops), and Android/other OSes are unverified (set **Class tree** to **Both trees** so any unit can change into a new class; tested on Windows 11 + Python 3.12 + Edge/Chromium).
- **USA ROM only** — requires a vanilla USA ROM (`85a46320…`); modded base ROMs are refused.

## Docs & Technical Notes

- [`ExampleMod/README.md`](ExampleMod/README.md) — walkthrough of the included template mod (`NewClassesAndItems.ips` / `.bps`), stats, and in-game notes.
- [`QA-1.5.0-stock-game.md`](QA-1.5.0-stock-game.md) — in-game QA report for the template patch on stock 1.5.0.
- [`CONTRACT.md`](CONTRACT.md) — internal model, HTTP API, and encoding specification.
- [`docs/RELEASE-1.0.0.md`](docs/RELEASE-1.0.0.md) — 1.0.0 release notes.
- [`ExampleMod/technical/`](ExampleMod/technical/) — reverse-engineering notes, ROM offsets, and build reports (`BUILD.md`, `REPORT.md`, `REV7.md`).

## Development & Tests

```
python studio.py --no-browser --port 8790   # run the local server only
python tests/test_engine.py                 # engine & golden build tests (16 tests)
python tests/test_studio_e2e.py             # HTTP API end-to-end tests
python tests/test_ui_playwright.py          # browser UI tests (Edge/Chromium headless; shots -> out/ui-shots/)
```

Tests auto-discover the USA ROM via `KOL_BASE_ROM`, `%APPDATA%\KnightOfLodisRecomp\totkol.gba`, `data\totkol.gba`, or common local ROM folders, and skip cleanly if none is found.

## License and credits

Licensed under the **PolyForm Noncommercial License 1.0.0** ([`LICENSE`](LICENSE)), the same license as Knight of Lodis Recomp and gbarecomp: free to use, change, and share for any noncommercial purpose, not for sale or other commercial use.

This is a fan-made tool, not affiliated with or endorsed by Nintendo, Quest, Square Enix, or the Knight of Lodis Recomp authors. *Tactics Ogre: The Knight of Lodis*, its ROM, the Game Boy Advance BIOS, and all game assets remain the property of their respective owners and are not distributed here.

Built for **Knight of Lodis Recomp 1.5.0** ([lucdubois/KnightOfLodisRecomp](https://github.com/lucdubois/KnightOfLodisRecomp)), powered by **gbarecomp** ([lucdubois/gbarecomp](https://github.com/lucdubois/gbarecomp), upstream [mstan/gbarecomp](https://github.com/mstan/gbarecomp)).
