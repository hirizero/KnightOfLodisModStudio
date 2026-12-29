# Knight of Lodis Mod Studio 1.0.0

A local browser app for making **classes and items** for *Tactics Ogre: The Knight of Lodis*
(USA ROM) in the stock **Knight of Lodis Recomp 1.5.0**: edit any vanilla class or item, create
new ones (**4 new classes**, **8 new items** on the stock game), build a data-only patch
(`.ips`/`.bps`) and install it into the game's `mod\` folder.

No install, no dependencies: Python 3.10+ (standard library only) and a browser; everything runs
on 127.0.0.1. Your ROM is not included — point the studio at your own USA copy
(sha1 `85a46320a31f16f5c6dda27fc094edd078dbe43d`).

The patches are data-only. **No instruction bytes are ever changed**: the build writes data
tables and retargets the literal pointer words the game reads in its code pools (28 data words,
112 B, when the help/T1/T2/8-list tables move); the recompiler's code check accepts those data
words as data, and the loader reports `no code touched`.

## What is in this release

- **The studio** — `studio.py` (local server + installer), `engine.py` (ROM reader, patch builder,
  item-icon and class-sprite renderers), `ui/` (offline HTML/JS/CSS), `CONTRACT.md` (model + API
  spec), `README.md` (guide, limits and screenshots), `Knight of Lodis Mod Studio.cmd` launcher.
- **Classes tab** — 85 rows: the player classes 1–22 (the human classes; female variants
  marked), the four free slots **60–63** for new classes, Advanced mode showing the other 59
  rows (row 0 `None`, 23–59 monsters/enemies and other special rows, and the named in-use rows
  66–76 and 77–84); name, help text, growth, stats, requirements, appearance, class tree,
  class-change grid lists; the class's own 16×32 battle figure preview where it can be decoded.
- **Items tab** — 200 slots: edit vanilla items 0–191 or create a new item in the free slots
  **192–199**; name, help text (identical texts share one help id), price, kind, weight, power,
  stat bonuses, resistances, icons.
- **Shop stock tab** — the six shop tiers, which items each shop tier offers.
- **Build & Install tab** — validates the whole model, writes `out/<name>.ips|.bps|.gba|report.txt`,
  shows the change report, and copies the patch into `%APPDATA%\KnightOfLodisRecomp\mod\`
  (older patches moved to `mod\disabled\`).
- **Projects** — JSON projects in `projects/`, with `ExampleMod.json` as the demo/template; saved
  automatically after a build.
- **`ExampleMod/`** — the example / template mod: **NewClassesAndItems.ips** (70,659 bytes, sha1
  `286b834fc985dfb7a7e06a150241bad29ebf91eb`), its BPS twin, README, 24 in-game screenshots and
  technical notes. Rebuilding the demo project reproduces the patch byte for byte.
- **`LICENSE`** — the PolyForm Noncommercial License 1.0.0 (see "License and credits").
- **`docs/RELEASE-1.0.0.md`** — this file, the release notes for 1.0.0 (shipped with the
  repository).
- **`QA-1.5.0-stock-game.md`** — the in-game QA report of the ExampleMod patch on the stock 1.5.0
  game; `tests/INGAME-VERIFICATION.md` has the earlier studio-built patch checks.
- **`tests/`** — `test_engine.py` (16 tests, including the rev7/rev6 golden builds),
  `test_studio_e2e.py` (HTTP API), `test_ui_playwright.py` (Chromium or Edge headless: classes,
  items, shop stock, build, install, screenshots), plus `rev6_model.json` / `rev7_model.json`
  fixtures.
- **`screenshots/`** — the studio pages and an edit → build → install run, and the same kind of
  patch running in the game.

## Verified

- Engine tests 16/16, the HTTP e2e suite and the browser UI suite pass.
- In-game (stock 1.5.0, headless): a vanilla edit (classes 1+2 → "Squire"; item 1 → "Test Blade",
  400 Goth) shows on the class-change screen, in the weapons tab and can be bought; the
  class-change grid shows the 4 new classes (18 cells) and the change to Templar completes
  (unit class byte = 61; CHECK seen for Templar and Berserker); the 8 new items appear in the
  shop's tabs (weapons / armour / accessories) with their names, prices and help cards; Frost
  Orb was bought (2800 Goth, funds charged, stock counter 0/1); names from the relocated
  character-name pool render in the game's own screens.

## Known limits (data-only on the stock game — see README "Limits")

- 4 new classes (60–63) and 8 new items (192–199) at most. The class table's other `None`-named
  rows (64, 65) and the named rows 77–84 cannot be new classes on the stock game: the
  class-change grid's picture routine (`0x08143530`) never returns for those ids (rows 66–76 are
  named in-use classes). More needs the Enhanced Edition fork's program hooks, which this
  studio does not build for.
- 26 spare help ids: more new help texts than that need sharing or the fork.
- The stock recomp's own name overlay stops at name id 488: the three items using 489+ (197–199)
  show a blank name in the recomp-drawn second-screen item box on stock 1.5.0 (the game's own
  shop/help screens show them correctly; lifted in the 1.6.0 fork).
- No new artwork or sounds; class sprites are previewed only for the classes the grid's sheet
  exposes (new classes show class 22's cached chibi in the grid).
- Not verified on stock 1.5.0: equipping the new items / battle behaviour, the sell tab, the
  second stock tier, Android.
- Not verified: other Windows versions/browsers than Windows 11 + Edge/Chromium + Python 3.12.

## License and credits

Knight of Lodis Mod Studio is licensed under the **PolyForm Noncommercial License 1.0.0** (see
`LICENSE`), the same license as Knight of Lodis Recomp and gbarecomp: free to use, change and
share for any noncommercial purpose, not for sale or other commercial use. The ExampleMod
patches, their screenshots and technical notes, and the studio's own code, docs and screenshots
come under the same license.

This is a fan-made tool, not affiliated with or endorsed by Nintendo, Quest, Square Enix or the
Knight of Lodis Recomp authors. *Tactics Ogre: The Knight of Lodis*, its ROM, the Game Boy
Advance BIOS and all game assets remain the property of their respective owners and are not
distributed with this release — you use your own USA ROM. Built for Knight of Lodis Recomp 1.5.0
(<https://github.com/lucdubois/KnightOfLodisRecomp>), whose recompiler framework is gbarecomp
(<https://github.com/lucdubois/gbarecomp>, upstream
<https://github.com/mstan/gbarecomp>).
