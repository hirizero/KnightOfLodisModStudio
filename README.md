# Knight of Lodis Mod Studio

A local browser app for editing and creating **classes and items** for *Tactics Ogre: The Knight of Lodis* (USA ROM) in **Knight of Lodis Recomp 1.5.0**. Built with Python 3.10+ (standard library only), it runs locally on `127.0.0.1` and outputs deterministic, data-only `.ips`/`.bps` patches—no game code is modified.

![Knight of Lodis Mod Studio — Classes tab](screenshots/studio-01-classes.png)

| In-game: 4 new classes | In-game: new items in shop |
|---|---|
| ![New classes in the class-change grid](screenshots/ingame-new-classes-grid.png) | ![New items in the weapons shop tab](screenshots/ingame-new-items-shop.png) |

## Install step by step

### What you need

1. **Windows 11** (what it was tested on) and **Python 3.10+** (3.12 tested) — check `python --version` or `py --version`. If Python is missing, install it from python.org and tick *Add python.exe to PATH*; the launcher tries `py -3` first, then `python`.
2. A **Chromium browser** — Edge is built into Windows, Chrome also works.
3. **Knight of Lodis Recomp 1.5.0** (the stock release) installed, with your **USA ROM** (SHA-1 `85a46320…`; the ROM is not included). If you have already played 1.5.0 on Windows, the game keeps a copy at `%APPDATA%\KnightOfLodisRecomp\totkol.gba`; the studio finds it automatically.

### 1. Install the studio

1. Open the [1.0.0 release](https://github.com/hirizero/KnightOfLodisModStudio/releases/tag/v1.0.0) → **Assets** → download `KnightOfLodisModStudio-1.0.0.zip` (optionally also the `.sha256`; check with `certutil -hashfile KnightOfLodisModStudio-1.0.0.zip SHA256`).
2. **Extract the whole zip** into a normal folder (e.g. `Documents\KnightOfLodisModStudio`) — right-click the zip → **Extract All**, so all files (`studio.py`, `engine.py`, `ui\`, `projects\` and the launcher) end up next to each other. Don't double-click the launcher from inside the zip: Windows copies only the `.cmd` to a temp folder and it fails with `[Errno 2] No such file or directory` (`studio.py` not found).
3. Double-click **`Knight of Lodis Mod Studio.cmd`**. It starts the local server and opens your browser at `http://127.0.0.1:8790/`. If double-clicking does nothing, open a terminal in that folder and run `python studio.py`.
4. First load: the studio picks up the ROM automatically if it finds `%APPDATA%\KnightOfLodisRecomp\totkol.gba` or `data\totkol.gba`. Otherwise go to the **ROM** tab → click a candidate under *Found on this computer*, or paste the ROM path / upload the file (the vanilla USA ROM, 8 MiB, `85a46320…`).
5. Click the **Classes** tab — you should see the vanilla classes (Soldier, Ninja, …). That is all the installation; it is a local web app with no dependencies beyond Python and the browser.

### 2. Install a mod into the game (the included ExampleMod, or your own)

6. In the studio: **Open → ExampleMod** (the bundled template: 4 new classes + 8 new items), or make your own: edit classes/items, create a new class in free slot `60–63`, a new item in `192–199`, and pick its shop tier on the item or in the **Shop stock** tab.
7. Go to **Build & Install → Build patch**. It validates, then produces `out/<name>.ips`, `.bps`, `.gba` and `.report.txt` (the report lists changed bytes/ranges, name/description ids and notes).
8. Type a **Mod name** (e.g. `ExampleMod`) → **Install into game**. This copies `<name>.ips` into `%APPDATA%\KnightOfLodisRecomp\mod\`; any older patch there is moved to `mod\disabled\` — only one patch is active at a time. Manual route: copy `ExampleMod/NewClassesAndItems.ips` into that `mod\` folder yourself.
9. **Restart Knight of Lodis Recomp completely.** The patch is applied when the game starts; the setup screen's Mod box, or **Options > Enhancements > Mod**, shows the active patch (the game log confirms `no code touched`).
10. **Play:** new classes are under **Organize → select a unit → R → Class** — the last two columns of the class-change grid (requirements apply, e.g. Templar wants STR 51, AGI 53 and the *Knight's Certificate*; or set **Class tree: Both trees** to let any unit change). New items sold in **tier 0** (the first shop, Solea): weapons *Dawnblade, Thunderpike, Earthshaker*; armor *Astral Robe*; accessories *Sage's Ring, Frost Orb, Storm Crest, Ember Crest* — scroll the lists.
11. **To undo:** **Options > Enhancements > Mod → Remove mod** (or move the `.ips` out of `mod\`), restart — the vanilla game is back, unchanged. Modded runs have their own save and save-state folder (`totkol-<code>.sav`, `states-<code>/`); save states don't transfer between vanilla and modded, and vanilla save files stay untouched.
12. **To switch mods:** install the new one (the previous moves to `mod\disabled\`), restart.

**Worth knowing:** on stock 1.5.0 you get max 4 new classes / 8 new items and 26 new descriptions; the in-shop description box shows only the first two lines (Recomp's second-screen card shows the full text); the last 3 item slots (`197–199`) show blank names in Recomp's optional second-screen item box, while the game's own screens show them normally. See **Limits** below.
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
