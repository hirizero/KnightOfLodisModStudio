# Knight of Lodis Mod Studio

A local browser app for making **classes and items** for *Tactics Ogre: The Knight of Lodis*
(USA ROM) in the stock **Knight of Lodis Recomp (1.5.0)**. Edit any vanilla class or item, or
create new ones (up to **4 new classes** and **8 new items** on the stock game), then build a small
data patch (`.ips`/`.bps`) and install it into the game with one click.

No install, no dependencies: Python 3.10+ (standard library only) and a browser. Everything is
local (127.0.0.1); nothing is uploaded anywhere.

## Start

Double-click **`Knight of Lodis Mod Studio.cmd`** (Windows), or:

```
python studio.py
```

It prints a URL (`http://127.0.0.1:8790/`) and opens it in your browser. Keep the console window
open while you use the studio; close it (or Ctrl+C) to stop.

On first load the studio looks for the USA ROM you already have (`%APPDATA%\KnightOfLodisRecomp\totkol.gba`,
the game's own copy), then `data\totkol.gba` in this folder, and opens it. If it cannot find one,
point it at the file or upload it in the panel that appears. The ROM must be the USA version, sha1
`85a46320a31f16f5c6dda27fc094edd078dbe43d`; a different dump is refused (nothing is changed on disk).
The ROM is not part of this repository — use your own copy.

## Start here — ExampleMod

`ExampleMod/` is a ready-made example / template mod: four new classes (Spellblade, Templar,
Berserker, Archmage) and eight new items (Dawnblade, Thunderpike, Astral Robe, Sage's Ring,
Earthshaker, Frost Orb, Storm Crest, Ember Crest), with their names, help texts and shop stock.
`ExampleMod/NewClassesAndItems.ips` is the installable patch; `ExampleMod/README.md` describes what
it contains, how to change it and what was verified in the game; `ExampleMod/screenshots/` has the
in-game captures.

Open **ExampleMod** from the **Open** menu in the studio: that project (`projects/ExampleMod.json`)
is the source of the template. Change what you like, press **Build patch**, and the studio validates
it and writes your `.ips`/`.bps`. Rebuilding the template untouched gives
`NewClassesAndItems.ips` byte for byte (sha1 `286b834f…`) — a quick way to see the whole loop.

## What you can do

- **Classes** — the class list starts with the **player classes** 1–22 (the human classes: the
  15 male-tree rows and their female variants 2, 4, 6, 8, 10, 12, 20) and the **four free class
  slots 60–63** — 26 rows. Edit their name, help text, requirements, growth, combat stats,
  appearance or class-change tree/flags, or create a new class in one of the four free slots
  from a template (Soldier, Knight, Warlock, ...). The **Advanced** switch (sidebar, remembered
  between sessions) shows the other 59 rows — row 0 (`None`), 23–59 (monsters, enemies and other
  special rows) and the named in-use rows 66–76 and 77–84 — and the low-level fields: **Class
  tree**, **Race / class kind**, **Flags**, the hidden
  requirement bytes (Extra A/B, Pre A/B) and combat bytes x55/x56. A hidden class that has been
  edited stays in the list with an *edited* badge even with Advanced off, so work is never lost.
  New classes appear at the end of the class-change grid (both the male-tree and the female-tree
  tab), selectable in the male/female tree you choose.
  **Female variants** are marked for you (the class table's +0x09 "variant of" byte and the
  class-change grid's male/female column pairing, both shown read-only): a same-name female copy
  — classes 2, 4, 6, 8, 10, 12, 20 (and 28 with Advanced) — carries a ♀ **VARIANT OF n** badge in
  the list, its editor header reads *FEMALE VARIANT* with **Female variant of class n — Name**,
  and its male partner reads *HAS FEMALE VARIANT* with **Female variant: class n — Name**. The
  distinct female classes paired by the grid (15 Valkyrie ↔ 13 Swordmaster, 16 Siren ↔ 14
  Dragoon, 18 Witch ↔ 17 Warlock, 21 Dragon Tamer ↔ 22 Beast Tamer) show **Female variant of
  class n — Name** too, with their own stats. **Class tree 3 "Both trees" is not used by any
  selectable vanilla class**: only Lich (26) and Ghost (29) carry the byte 3, and neither is
  selectable in the grid; vanilla gives a class to both genders by pairing a male-tree row and a
  female-tree row instead. Tree 3 still works for a new class (the tree is offered in both grid
  tabs) — the help under the field says so.
  **Class sprite** — for the classes whose sprite has been decoded, the editor shows the class's own
  **16×32 battle figure** (the little figure the class-change grid draws, from the ROM's packed
  class-sprite sheet, bright palette `0x0861E0E8`) in the Identity block and as a thumbnail in the
  class list. The grid caches only eleven class sprites per tab, so classes 26, 27, 29 and the new
  classes 60–63 reuse **class 22's** chibi — exactly what the grid draws — and the caption says so;
  female-tab classes, monsters and unused rows have no preview yet. `Appearance` (art class) picks
  the portrait/palette triple, a different layer — it does not change the grid chibi.
- **Items** — 200 slots: edit vanilla items 0–191 (name, help text, price, kind, weight, power,
  stat bonuses, resistances, shop stock) or create a new item in one of the eight free slots
  **192–199** from a template. A new item's icon is the slot's own picture — item 197 shows icon
  197. Help texts that are identical **share one help id** — give several items the exact same
  help text to need only one help id. The 26 spare help ids (see Limits) fill first; if a new
  text needs one and none is left, the build stops and names the entry that ran out.
- **Shop stock** — the six shop tiers: choose which existing and new items each shop tier
  offers (tier 0 is in every shop from the start; higher tiers appear as shops improve).
- **Build & Install** — validates everything, writes `out/<name>.ips|.bps|.gba|report.txt`,
  shows a report (changed bytes, sha1s, what was written), and can copy the `.ips` into
  `%APPDATA%\KnightOfLodisRecomp\mod\` for the game to load at next start. Older patches in
  that folder are moved to `mod\disabled\` (one mod at a time; the game loads the single file in
  `mod\`). Remove the file to go back to the vanilla game.
- Projects are saved as JSON in `projects/` (New / Open / Save as; the last build is autosaved).
  **Open → ExampleMod** is the demo / template project described above. The build validates the
  model strictly: unknown fields are rejected, and the error names the field and the allowed ones.
- The **ROM** tab shows which ROM is loaded (auto-found at `%APPDATA%\KnightOfLodisRecomp\totkol.gba`
  or `data\totkol.gba`), lets you pick another path, or upload a copy. The file must be the USA ROM
  (sha1 `85a46320…`).

## How it works (short)

The game runs the ROM's own code; classes and items live in data tables in ROM: classes at
`0x08615228` (88 bytes each), items at `0x08616F60` (36 bytes each), names in a name pointer table
(`0x08623678` + 489 strings), help texts in the help bank (`0x0874B6DC`), shop stock in the shop
tables. The studio edits those tables and the small engine tables that list which classes can be
changed into (the class-change grid lists at `0x0860E234`/`0x0860E250`, screen-15 group at
`0x0860E228`) and which items a shop offers (tier table `0x086224E4`).
The stock game's data has 4 free class rows (60–63) and 8 free item rows (192–199); new content
goes there. Names and help texts use free entries in the name/help pools and free ROM space at the
end of the image:
the nine unused vanilla name ids are used first (in order: classes, then items); further names get
**ids 489–1318** — the build moves the 830 character-name strings to the patch tail (they are
referenced only by their own pointer table, which is retargeted) and frees those name ids that way.
The name ids cannot run out in practice: at most 285 distinct names can be needed in one build
(12 new entries + 273 shared-name splits) against 839 available (9 vanilla + 830 extended).
Help texts use the 26 spare ids first (384–399, 230, 238, 246, 254, 291–296); when a 27th new text
would be needed the build stops and asks for a shared text or another entry — a data-only mod on
the stock game has no more than these 26 slots. **No instruction bytes are ever changed**: the
build writes data tables and retargets the literal pointer words the game reads in its code pools
(28 data words, 112 B, when the help/T1/T2/8-list tables move); the recompiler's code check
accepts those data words, and the studio validates every changed range. Details:
`ExampleMod/technical/BUILD.md` (file format, offsets, pool words, validators) and
`ExampleMod/technical/REPORT.md` (the full reverse-engineering notes); `CONTRACT.md` is the
internal model/API spec.

The build is deterministic: the same project produces the same ROM/patch bytes. The demo project
reproduces the verified `ExampleMod` template patch (`ExampleMod/NewClassesAndItems.ips`) byte
for byte (see `tests/test_engine.py`).

## Files

```
Knight of Lodis Mod Studio/
  Knight of Lodis Mod Studio.cmd   double-click launcher (Windows)
  studio.py                        local web server + installer (stdlib)
  engine.py                        model reader, patch builder, icon + class-sprite renderer (stdlib)
  ui/                              index.html, app.js, style.css (offline, no CDN)
  CONTRACT.md                      model + API + encoding spec
  LICENSE                          PolyForm Noncommercial License 1.0.0
  README.md                        this file
  docs/RELEASE-1.0.0.md            what is in this release
  QA-1.5.0-stock-game.md           the in-game QA report of the ExampleMod patch on stock 1.5.0
  tests/                           test_engine.py, test_studio_e2e.py, test_ui_playwright.py,
                                   rev7_model.json (demo model / golden regression),
                                   rev6_model.json (the earlier demo model, kept as a test),
                                   INGAME-VERIFICATION.md (early in-game check notes)
  screenshots/                     studio-01…10: the pages and a full edit → build → install run;
                                   ingame-*: the same kind of patch running in the game
  projects/                        saved projects (ExampleMod.json = the example/template demo;
                                   autosave.json after a build)
  out/                             last build: <name>.ips / .bps / .gba / .report.txt
  data/                            your ROM copy (totkol.gba) — not part of the repository
  ExampleMod/                      the example/template mod: NewClassesAndItems.ips/.bps, README.md,
                                   screenshots/, technical/ (BUILD.md, REPORT.md, REV7.md, reports)
```

## Screenshots

| | |
|---|---|
| `screenshots/studio-01-classes.png` | the Classes tab: player classes + free slots (Advanced shows all 85), female-variant markers, the editor for the selected class |
| `screenshots/studio-02-class-edited.png` | a vanilla class renamed (edited badge, list updates live) |
| `screenshots/studio-03-new-class.png` | a new class created in slot 60 from a template |
| `screenshots/studio-04-item-edited.png` | a vanilla item edited (name, price, stats, …) |
| `screenshots/studio-05-new-item.png` | a new item created in slot 192 |
| `screenshots/studio-06-stock.png` | Shop stock: the six tiers and adding the new item to tier 0 |
| `screenshots/studio-07-build.png` | Build & Install after a build: report, checksums, changed bytes, text ids |
| `screenshots/studio-08-installed.png` | the patch installed into the game's `mod\` folder |
| `screenshots/studio-09-advanced.png` | Advanced on: all 85 slots and the low-level fields (class tree, race, flags, extra bytes) |
| `screenshots/studio-10-class-chibi.png` | Swordmaster's class sprite (the 16×32 figure the class-change grid draws), list thumbnails and the live art-class caption |

(Captured by `tests/test_ui_playwright.py` on the running app with `KOL_REFRESH_SCREENSHOTS=1`;
a plain test run writes its shots to `out/ui-shots/`.)

In-game result of a studio-built patch (headless runs, see `tests/INGAME-VERIFICATION.md`):

| | |
|---|---|
| `screenshots/ingame-vanilla-class-squire.png` | vanilla class 1+2 renamed to "Squire" — class-change screen shows it |
| `screenshots/ingame-vanilla-item-testblade.png` | vanilla item 1 renamed "Test Blade", price 400 — shop (weapons tab) |
| `screenshots/ingame-vanilla-buy-testblade.png` | buying it: "1 Test Blade for 400 Goth?" (funds charged 400) |
| `screenshots/ingame-new-classes-grid.png` | the 18-slot class-change grid with Spellblade, Templar, Berserker, Archmage |
| `screenshots/ingame-new-classes-check.png` | "Change character's class?" for a new class |
| `screenshots/ingame-new-items-shop.png` | Dawnblade and Thunderpike in the weapons tab |
| `screenshots/ingame-new-items-earthshaker.png` | Earthshaker (row 7, 3200 Goth) |

## In the game

- Put the patch in **one** file at `%APPDATA%\KnightOfLodisRecomp\mod\` (Windows; the studio's
  *Install into game* does this), start the game, and choose **Mod** at the setup screen — or,
  with a ROM already set up, the game loads it when `mod\` is non-empty. (`ExampleMod/` ships the
  template's patch — install either it or your own; the same patch as a pack is `ExampleMod/`.)
- The modded game is the same ROM + patch: it gets its own save file
  (`totkol-<code>.sav`) and its own save-states; the vanilla game's files are untouched.
  Remove the `.ips` from `mod\` to play vanilla again. Save states made in the vanilla game do not
  load in the modded one (they are bound to the ROM hash); normal saves are separate per version.
- Class changes: in Organize or a unit's status window, open the R menu → **Class**; the new
  classes are the last cells of the grid. The grid lays its two rows out in columns from the
  tab's list (column k = entries 2k above and 2k+1 below; the new classes start at column 7), so
  the new content fills columns 7 onwards on the male-tree tab — the studio appends its 4 new
  classes to the end of the grid lists, giving 18 cells in all (9 columns; the data layout holds
  up to 32 entries). The grid opens with the hand on your current class; Right moves through the
  allowed cells and Down moves to the other
  class of the column — verified in-game on the stock 1.5.0 release: the grid shows the four
  new classes, CHECK appears for Templar/Berserker and **the change to Templar completes**
  (unit class byte = 61); Spellblade/Archmage were not individually changed in that session.
  They use the template's
  appearance and requirements; the requirements shown in the CLASS box match what the game checks
  (emblems included). The grid draws a class's *own* 16×32 figure — and caches only eleven
  sprites per tab, so the cells of the new classes (like 26, 27, 29) show class 22's chibi;
  giving them a sprite of their own would need a code change to the grid's loader (see Limits).
- New items are in the shop's stock under their kind's tab (weapons, armour, items, rings…);
  tier "0" means every shop (e.g. the first market) offers them.
- Class tree: new classes default to **Male tree** (Alphonse and the usual recruits), like the
  four demo classes. Set a class's **Class tree** to **Both trees** to let any unit change into
  it — tested in-game: Alphonse gets the class on the grid, selects it, the CHECK prompt appears
  and the change goes through. **Female tree** writes the same tree value the game's own
  female-tree classes use (Valkyrie, Siren, …) and adds the class to the female class list; it is
  meant for units whose current class is in the female tree. It has not been confirmed in-game
  yet (the quick test with a save state edited to a female class was inconclusive), so if you
  want the class to be reachable by everyone, use **Both trees**.

## Verified

- **Engine** — `tests/test_engine.py` 16/16: the demo project builds the golden rev7 patch byte
  for byte (`NewClassesAndItems.ips`, sha1 `286b834f…`; the earlier rev6 golden is still checked
  too, `f32769d8…`), plus vanilla-only builds, edits, shared-name handling, stock edits, error
  cases, icon and class-chibi rendering, the female-variant facts (the +0x09 alias rows and the
  grid's male/female pairings) and the rev7 extras (eight items 192–199, name ids 489–491, the
  character-name pool moved and its 830 pointers retargeted).
- **Studio** — `tests/test_studio_e2e.py` (HTTP API: ROM, build, downloads, install, projects,
  icons; the golden build equals the delivered `.ips`/`.bps`/patched ROM) and
  `tests/test_ui_playwright.py` (Chromium or Edge headless: ROM load → edit a vanilla class → edit a vanilla
  item → create a new class → create a new item → shop stock → Build → Install).
- **In the game** — the `ExampleMod/` template patch (the same model the studio builds) is loaded
  by KoL Recomp 1.5.0 through the `mod\` folder and checked headless; the full list, screenshots
  and caveats are in `ExampleMod/README.md` and `QA-1.5.0-stock-game.md` (= `ExampleMod/`'s rev7 QA
  report on stock 1.5.0), plus the earlier notes in `tests/INGAME-VERIFICATION.md`. In short: a
  vanilla edit (classes 1+2 renamed "Squire"; item 1 "Test Blade", 400 Goth) shows on the
  class-change screen, in the weapons tab, and buying it charges 400 Goth; the 18-slot
  class-change grid shows the 4 new classes at the end and the change goes through; the shop's
  weapons / armour / accessories tabs show the 8 new items (Dawnblade, Thunderpike, Earthshaker;
  Astral Robe; Sage's Ring, Frost Orb, Storm Crest, Ember Crest), with their prices, help cards
  and a purchase (Frost Orb, 2800 Goth; Storm Crest and Ember Crest purchases were not run). A
  new class set to **Both trees** was confirmed reachable and changeable; the Female-tree path is
  still unverified in-game. Not verified on stock 1.5.0: equipping the new items / their battle
  and second-screen behaviour, the sell tab, the second stock tier, Android/Thor.

## Limits (inherent to the data-only approach)

- **At most 4 new classes on the stock 1.5.0 game.** The class table has 85 rows; only seven of
  them carry the `None` name — row 0 and rows 60–65 — and only **60–63** are free to use for new
  classes on the stock game. The class-change grid's picture routine (`0x08143530`) never
  returns for ids 64, 65 and 77–84, so putting a class in one of those slots makes the stock
  class-change screen **hang**; rows 66–76 are named in-use classes (the routine returns for
  them, but they are real classes, not free slots). The studio therefore offers only 60–63.
  (The 1.6.0 Enhanced Edition fork of KoL Recomp adds a class-picture hook that makes all
  fourteen rows 60–63, 64, 65 and 77–84 usable for new classes; that fork is a separate project
  — this studio builds for the stock game.) The class table is full after row 84.
- **At most 8 new items on the stock 1.5.0 game:** rows 192–199. IDs 200–203 (0xC8–0xCB) are the
  game's "made" items (Snapdragon swords) and cannot be ROM items; ids above 0xCB are not read as
  ROM items by the stock item accessor (`0x081437AC`) — the fork's item-accessor hook reads rows
  204–255, not the stock game. Icons: new items show the icon archive picture for their slot
  (pictures 0–205 exist; a slot has its own icon when its id is ≤ 205). 192–199 all have icons.
- **Class sprite previews are partial by nature:** the sprite blocks are decoded for the eleven
  classes the grid's male tab caches (1, 3, 5, 7, 9, 11, 13, 14, 17, 19, 22). The grid loads only
  eleven chibis per tab and reuses the last one for every later entry, so classes 26, 27, 29 and
  the new classes 60–63 show **class 22's** sprite (and the studio says so, instead of inventing one).
  Female-tab classes (2, 4, 6, 8, 10, 12, 15, 16, 18, 20, 21), monsters and unused rows have no
  decoded preview: the sheet is a packed variable-length block list with no pointer table in the
  ROM, so the block addresses are empirical constants in `engine.py` (a ROM or patch that moves the
  sheet would need them updated). The grid's current-class cell uses a halved palette; the studio
  shows the bright palette 0.
- **Help ids: 26 spare slots** (the 16 dummy rows 384–399, then 230, 238, 246, 254 and 291–296).
  A data-only mod on the stock game cannot point a new id elsewhere (the second help bank is boxed
  in and the game's place/item/class help cards read it through a literal pointer; the fork's
  `kol.help-bank2` hook changes that). Identical texts share one help id — the demo uses 384–395
  for its 4 classes and 8 items. When a new text needs an id and none is left, the build stops
  and names the entry (give it the same text as another entry, or edit the model).
- The hidden rows are hidden because they are **enemy/monster/NPC classes with their own data**;
  editing them with Advanced changes the real enemies/NPCs, and values far from the vanilla ones
  can make the build refuse or the game misbehave. Nothing is lost either way: *Reset to vanilla*
  restores any row.
- **"dummy" help texts** — some classes show the word *dummy* in Help text. That is the ROM's own
  placeholder help entry (help id 0) for classes the game never shows a help card for: the female
  variant rows (2, 4, 6, 8, 10, 12, 20), the unused slots and a few special rows (28, 35, 56, 75).
  It is vanilla data, not a studio error; type a real description in the Help text box and
  rebuild if you want those classes to have one.
- New names/helps come from pools of unused ids: the 9 unused vanilla name ids are used first
  (in order: classes, then items: 345, 354, 424, 469, 295, 329, 353, 366, 427), and further names
  get **name ids 489–1318** (the 830 freed character-name ids; rev7 uses 489–491 for the three
  extra items — 827 remain). Names are up to 16 characters, help lines up to 32 characters, two
  lines per page.
- Names and help texts are shared between records (class 1 and 2 are both "Soldier"; both
  genders of a class share a name; some items share a help id). Renaming **one** record of a
  shared name needs a spare name id. The build would stop ("no free name id left") only if every
  id ran out — which cannot happen with the four class slots and eight item slots: at most 285
  distinct names can be needed (12 new entries + 273 shared-name splits) against 839 ids (9
  vanilla + 830 extended). Either rename **all** records that share the name to
  the same new text (then it is rewritten in place, e.g. classes 1 and 2 → "Squire"), or keep
  free slots for that — a vanilla-only project has all ids free. Shared help texts behave the
  same way; with the new-content project all spare help ids are used and the build reports
  "help id N is shared and no spare help id is left" if a shared vanilla help is edited alone.
- No new artwork or sounds: new classes use an existing class's portrait/battle sprite
  (`Appearance`), new items use the slot's own icon from the ROM's icon archive (items 192–199
  each have one).
- **Recomp name limit (stock 1.5.0):** the stock recomp's own item-name overlay stops at name id
  488 (`kNameCount = 489` in `src/kol_unit_data.cpp`, not part of this repository). On 1.5.0
  the three items that use name ids 489+ (197 Frost Orb, 198 Storm Crest, 199 Ember Crest)
  therefore show a blank name in the recomp-drawn second-screen item box; the game's own
  screens (shop list, dialogs, help) show their names correctly. The 1.6.0 Enhanced Edition
  fork (a separate project) raises `kNameCount` to 1319 for the USA game, so recomp-drawn names
  appear there too. The caveat is visible in `ExampleMod/screenshots/19`–`21`; the studio's
  `screenshots/ingame-new-items-*` show the game's own screens, which are unaffected.
- New items are added to shop stock; they are not added to enemy drops, treasures or recipe
  tables (those live elsewhere and are not part of this studio).
- The studio is built for the USA ROM and the stock 1.5.0 KoL Recomp loader; use the vanilla ROM
  as the base (a modded ROM is refused).
- Not tested on Android/Thor, on another computer, or in a browser other than Edge/Chromium; the
  studio is a folder + Python (no installer) and was exercised on Windows 11 with Python 3.12 +
  Microsoft Edge (Playwright headless). The output patch itself was verified in the game (see
  `ExampleMod/README.md`, `QA-1.5.0-stock-game.md`).
- Not exercised on stock 1.5.0: a landed attack / damage with a new item (the second-screen ARMS
  list, equip flow and a battle-unit sheet with new items were verified only on the 1.6.0 fork,
  where rows 204–255 were used; the stock 1.5.0 runs checked shop lists, help cards, a purchase,
  the class-change grid and names); selling new items; the second stock tier; a full playthrough
  with modded saves.

## Development

```
python studio.py --no-browser --port 8790   # run the server only
python tests/test_engine.py                 # engine tests: golden rev7 + rev6, edits, rev7 items/names, chibi, errors (16 tests)
python tests/test_studio_e2e.py             # server API e2e (ROM, build, downloads, install, projects, icons)
python tests/test_ui_playwright.py          # browser e2e with Playwright + Chromium/Edge (shots: out/ui-shots/)
```

The test scripts find the stock ROM themselves: env `KOL_BASE_ROM` if set, else
`%APPDATA%\KnightOfLodisRecomp\totkol.gba`, `data\totkol.gba` in this folder, or the stock ROM in
your `Documents\Recomp\roms\GBA`, `Downloads` and `Games` folders (the first one that is the USA
sha1 is used). If no stock ROM is found the scripts print a clear skip message and exit 0.
`tests/test_ui_playwright.py` needs Playwright and an installed Chromium or Edge (`pip install
playwright`; no browser download needed for Edge; env `KOL_UI_CHANNEL` picks a Chromium channel
if needed). It writes its screenshots to `out/ui-shots/`; set `KOL_REFRESH_SCREENSHOTS=1` to
refresh the tracked `screenshots/` instead. The e2e and UI tests work in throwaway temporary
folders and clean up what they create.

The engine needs the stock ROM only when you call it (`load_rom`). `engine.build` returns the IPS,
BPS and patched ROM bytes plus a report; the studio's HTTP API wraps it. The earlier hand-built
patch, the in-game verification screenshots and the full reverse-engineering notes are in
`ExampleMod/` (the template pack).

## Relation to the Enhanced Edition fork

The **1.6.0 Enhanced Edition** fork of Knight of Lodis Recomp (a separate project) raises several
of these limits with small program hooks: 14 new-class slots, item ids up to 255, name ids to 1318
in the recomp's own UI, and help ids 696–1279. This studio builds for the **stock 1.5.0 game**;
patches it builds are data-only and load on both.

## License and credits

The studio is licensed under the **PolyForm Noncommercial License 1.0.0** ([`LICENSE`](LICENSE)),
the same license as Knight of Lodis Recomp and gbarecomp: free to use, change and share for any
noncommercial purpose, not for sale or other commercial use. The ExampleMod patches, its
technical notes and screenshots, and the studio's own code, docs and screenshots come under the
same license.

This is a fan-made tool, not affiliated with or endorsed by Nintendo, Quest, Square Enix or the
Knight of Lodis Recomp authors. *Tactics Ogre: The Knight of Lodis*, its ROM, the Game Boy
Advance BIOS and all game assets remain the property of their respective owners and are not
distributed here — you use your own USA ROM.

Built for **Knight of Lodis Recomp** 1.5.0
([lucdubois/KnightOfLodisRecomp](https://github.com/lucdubois/KnightOfLodisRecomp)); its
recompiler framework is **gbarecomp**
([lucdubois/gbarecomp](https://github.com/lucdubois/gbarecomp), upstream
[mstan/gbarecomp](https://github.com/mstan/gbarecomp) by Matthew Stan and the projects it
credits). The studio's patch format and the mod loader it targets are the parent project's.
