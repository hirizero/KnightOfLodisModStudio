# Knight of Lodis Mod Studio 1.0.0

A local browser app for making **classes and items** for *Tactics Ogre: The Knight of Lodis* (USA ROM) in the stock **Knight of Lodis Recomp 1.5.0**: edit any vanilla class or item, create new ones (up to **4 new classes** and **8 new items**), build a data-only patch (`.ips`/`.bps`), and install it into the game's `mod\` folder.

No install, no dependencies: Python 3.10+ (standard library only) and a browser; everything runs locally on `127.0.0.1`. Your USA ROM is not included (SHA-1 `85a46320a31f16f5c6dda27fc094edd078dbe43d`). Patches are data-only—**no game code is modified**, only data tables and literal pointer words in code pools, so the recompiler's loader accepts them cleanly (`no code touched`).

**Step-by-step install:** see the [Install step by step](https://github.com/hirizero/KnightOfLodisModStudio#install-step-by-step) section in the README — in short: download the zip, **extract the whole zip to a folder** (not just the launcher), run `Knight of Lodis Mod Studio.cmd`, load your ROM, open `ExampleMod`, **Build patch → Install into game**, and restart the game.

## What's included

- **Mod Studio** — [`studio.py`](../studio.py) (local server + installer), [`engine.py`](../engine.py) (ROM reader, patch builder, icon and class-sprite renderers), [`ui/`](../ui/) (offline HTML/JS/CSS), and [`Knight of Lodis Mod Studio.cmd`](../Knight%20of%20Lodis%20Mod%20Studio.cmd) launcher.
- **Classes, Items, Shop Stock & Build tabs** — edit player classes `1–22` (plus free slots `60–63`, or all 85 rows in Advanced mode), edit items `0–191` (plus free slots `192–199`), configure the six shop tiers, and build/install `.ips`/`.bps`/`.gba` outputs with a full diff report.
- **Projects & ExampleMod** — JSON project support in `projects/`, including [`ExampleMod.json`](../projects/ExampleMod.json) and the prebuilt [`ExampleMod/`](../ExampleMod/) pack (`NewClassesAndItems.ips`, 70,659 bytes, SHA-1 `286b834fc985dfb7a7e06a150241bad29ebf91eb`), which the studio reproduces byte for byte.
- **Documentation & Tests** — [`README.md`](../README.md), [`CONTRACT.md`](../CONTRACT.md), [`QA-1.5.0-stock-game.md`](../QA-1.5.0-stock-game.md), `tests/` (`test_engine.py`, `test_studio_e2e.py`, `test_ui_playwright.py`), and `screenshots/`.

## Verified

- **Automated tests**: `test_engine.py` (16/16, including golden builds), `test_studio_e2e.py` (HTTP API), and `test_ui_playwright.py` (headless Edge/Chromium end-to-end) all pass.
- **In-game (stock 1.5.0, headless)**: vanilla class/item edits, all 4 new classes in the 18-cell class-change grid (including completing a class change), and all 8 new items in the shop's weapons/armor/accessories tabs with their names, icons, prices, description boxes, and a purchase flow were verified.

## Known limits (stock 1.5.0)

- **4 new classes (`60–63`) and 8 new items (`192–199`) max** on stock 1.5.0.
- **Save states are not portable**: modded runs get their own save file and save-state folder (`totkol-<code>.sav`, `states-<code>/`); save states are bound to the ROM hash and don't load across the vanilla and modded ROMs (vanilla save files stay untouched).
- **In-shop description box shows two lines**: the game's shop box displays only the first two lines of a description; Recomp's second-screen card shows the full text (class/item description boxes likewise show two lines per page).
- **Up to 26 new in-game descriptions** (identical descriptions share one slot).
- **Second-screen overlay name limit**: the last 3 new item slots (`197–199`) show a blank name in Recomp's optional second-screen item box; the game's own shop, menus, and description boxes show them normally.
- **No custom artwork or sounds**: new classes reuse the Beast Tamer (class 22) mini-sprite on the class-change grid (their actual battle sprite and portrait still come from the template class you pick in **Appearance**); new items use their slot icons.
- **Unverified**: equipping/battle behavior for new items, the sell tab, higher shop tiers (beyond starting shops), female class-change tree access, Android, and Windows/browser setups other than Windows 11 + Python 3.12 + Edge/Chromium.

## License and credits

Licensed under the **PolyForm Noncommercial License 1.0.0** ([`LICENSE`](../LICENSE)), the same license as Knight of Lodis Recomp and gbarecomp: free to use, change, and share for any noncommercial purpose, not for sale or other commercial use.

This is a fan-made tool, not affiliated with or endorsed by Nintendo, Quest, Square Enix, or the Knight of Lodis Recomp authors. *Tactics Ogre: The Knight of Lodis*, its ROM, the Game Boy Advance BIOS, and all game assets remain the property of their respective owners and are not distributed here. Built for **Knight of Lodis Recomp 1.5.0** ([lucdubois/KnightOfLodisRecomp](https://github.com/lucdubois/KnightOfLodisRecomp)), whose recompiler framework is **gbarecomp** ([lucdubois/gbarecomp](https://github.com/lucdubois/gbarecomp), upstream [mstan/gbarecomp](https://github.com/mstan/gbarecomp)).
