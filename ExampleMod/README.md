# Example / template mod — New Classes and New Items

This is the **example / template mod** for the Knight of Lodis Mod Studio, made for
the stock Knight of Lodis Recomp (1.5.0). It is a complete, working data-only mod you can copy and change:
it **adds four brand-new playable classes and eight brand-new items** to
**Tactics Ogre: The Knight of Lodis (USA)** (ROM SHA-1
`85a46320a31f16f5c6dda27fc094edd078dbe43d`). Nothing existing is replaced: the
new classes live in unused class slots 60–63, the new items in unused item IDs
192–199, and the tables the game reads for them are extended. The patch changes
**only data bytes** — no instruction is touched — so the stock Knight of Lodis
Recomp 1.5.0 loads it directly (the separate 1.6.0 Enhanced Edition fork loads it
too, as an ordinary external patch); no recompile and no modified executable.

**How to use it as a template:** every number, name, stat and help text in this
patch comes from one Mod Studio project,
[`projects/ExampleMod.json`](../projects/ExampleMod.json).
Open that project in the Mod Studio (see [`../README.md`](../README.md)),
change what you like, press **Build patch**, and the studio writes your own
`.ips`/`.bps`. This pack ships the original build of that project, so you can
also simply install it and play. What the template demonstrates, step by step:

- **4 new classes** in the four free class slots (60–63): Spellblade, Templar,
  Berserker, Archmage — own names, help texts, requirements, growth and combat
  stats, from templates (Swordmaster, Knight, Valkyrie, Witch), added to the
  class-change grid (14 → 18 cells) and the R-menu list.
- **8 new items** in the eight spare item slots (192–199): Dawnblade,
  Thunderpike, Astral Robe, Sage's Ring, Earthshaker, Frost Orb, Storm Crest,
  Ember Crest — own names, help texts, icons, prices and stats.
- **New names and help texts:** the nine unused vanilla name ids, then the
  extended name ids 489–491 (the character-name string pool is relocated so name
  ids 489–1318 are free — see "How it works"); help ids 384–395 in the relocated
  help bank.
- **Shop stock:** the eight new items are in the starting shop stock (tier 0),
  so the first shop sells them at once.

It also documents the **limits** of what a data-only mod can do (see "Limits and
notes"). The Enhanced Edition fork of Knight of Lodis Recomp (a separate project)
lifts some of those limits. This folder is `ExampleMod/` at the repository root;
the studio's files (`engine.py`, `studio.py`, `tests/`, `screenshots/`, ...) are at
the repository root, and the paths in `technical/` are relative to that root.

## Files

| File | What |
|---|---|
| `NewClassesAndItems.ips` | main patch — 70,659 bytes, SHA-1 `286b834fc985dfb7a7e06a150241bad29ebf91eb` (the golden output of the studio demo project; the filename is kept so the studio's tests and byte-for-byte comparison still match) |
| `NewClassesAndItems.bps` | the same patch in BPS — 72,905 bytes, SHA-1 `d1a337698ab19432a9418e394f30d47b678dca10` |
| `screenshots/` | 24 captures from the in-game checks (list below) |
| `technical/REV7.md` | the rev7 release record: artifacts, what changed vs rev6, the name-extension layout, fresh build reports |
| `technical/BUILD.md` | how the patch is built: addresses, tables, relocations, validator (rev6 and earlier) |
| `technical/REPORT.md` | the research behind it: ROM tables, screens, anchors, open questions (rev6 and earlier) |
| `technical/final_report.txt` | the byte-diff report from the rev7 build |
| `technical/final_report-rev6.txt` | the rev6 build report, kept as history |

The **Mod Studio demo project** is
`projects/ExampleMod.json`; the same model is the golden test
input `tests/rev7_model.json`. Building it in the studio
reproduces `NewClassesAndItems.ips` byte for byte.

**After patching**, the ROM SHA-1 is `1144ee0a0f196f5959d1281751791dd02cdb0536` (67,705 bytes changed in 2,263 ranges; no instruction byte is touched — the build retargets 28 literal pointer words the game reads in its code pools, data the recompiler's code check accepts).

**rev7 vs rev6:** the classes 60–63, items 192–196, the class grid, screen-15 group 7 and helps 384–392 are byte-for-byte the rev6 change. rev7 adds **items 197–199**, their help texts 393–395, their three records in shop stock T1 group 0, and the **name extension** (name ids 489–491; the 830-entry character-name string pool was relocated so 830 name ids are free — details under "How it works"). Only 8,813 bytes differ between the rev6 and rev7 patched ROMs.

## Install

1. Copy `NewClassesAndItems.ips` (or the `.bps`) into the game's mod folder:

   - Windows: `%APPDATA%\KnightOfLodisRecomp\mod\`
   - macOS: `~/Library/Application Support/KnightOfLodisRecomp/mod/`
   - Linux: `~/.local/share/KnightOfLodisRecomp/mod/`

   Put **one** patch file there (the game picks up the single file it finds and applies it to the ROM at startup; the log shows `IPS patch, 67705 bytes changed, no code touched`). The ROM itself is never modified. On the setup screen you can also pick the patch file directly (Mod box), and **Options > Enhancements > Mod** changes it later.
2. Start the game as usual.
3. The modded game gets its own save files, named after the patched ROM: the startup log shows `sha1=1144ee0a0f196f5959d1281751791dd02cdb0536`, and the files use its first 8 hex characters — cartridge save `totkol-1144ee0a.sav`, numbered states in `states-1144ee0a/`, fast-load memo `fast_load_memo-1144ee0a.bin` (rev6's was `totkol-6a02ab5b.sav`). The stock game's saves stay untouched. Remove the patch file from `mod\` and the original game is back.
4. Save states are bound to the ROM hash: stock-ROM states do not load on the patched ROM, and patched-ROM states do not load on the stock ROM. (Soft saves are ordinary game saves and are not affected.)

In the separate **1.6.0 Enhanced Edition fork** (not part of this release), the built-in **Enhanced Edition** option (`mod_builtin\`) is separate from external patches: this mod is still an ordinary external patch — put it in `mod\` or choose it in **Options > Enhancements > Mod** / the setup screen's Mod box. The built-in Enhanced and an external mod are alternatives: with Enhanced built in, the options menu's Mod row picks the built-in option, and a mod chosen there or at setup replaces it.

## What is new

### 4 new classes — class slots 60–63

| ID | Name | Sprite | HP (base + growth) | MP | STR | INT | AGI | Requirements | Help |
|---|---|---|---|---|---|---|---|---|---|
| 60 | **Spellblade** | Swordmaster's | 118 + 6 | 16 + 5 | 18 + 4 | 20 + 5 | 20 + 5 | STR 95, AGI 111, *Book of Initiation* | 384 |
| 61 | **Templar** | Knight's | 138 + 8 | 12 + 3 | 22 + 6 | 14 + 4 | 18 + 5 | STR 51, AGI 53, *Knight's Certificate* | 385 |
| 62 | **Berserker** | Valkyrie's | 140 + 8 | 4 + 1 | 28 + 6 | 8 + 2 | 18 + 4 | none beyond the class tree (like Soldier) | 386 |
| 63 | **Archmage** | Witch's | 120 + 5 | 20 + 7 | 20 + 4 | 24 + 7 | 16 + 4 | MP 78, STR 90, INT 76, *The Pen and the Sword* | 387 |

- They appear at the **end of the class-change grid** (the grid grows from 14 to 18 cells = 9 columns of 2): after 7 `Right` presses the hand reaches **Spellblade**; the 4 new classes are the last two columns. The CLASS box shows the hovered class's own name; the cells' little figures are a cached strip of eleven class sprites per grid tab, so the four new cells (like classes 26, 27, 29) show **class 22's chibi** — giving them a grid sprite of their own would need a code change to the grid's loader, not a data edit (verified pixel-for-pixel against headless captures: the new classes' cells draw the same 16×32 block as class 22).
- How to open the class-change screen: **Organize** → select the unit → `R` → `Right`, `Right` → **Class**.
- Requirements are the same as the template class's (stats + emblem + alignment, checked by the game's own rule). A class is selectable only when the unit qualifies — same as the base game.
- **The four new classes belong to the male class tree** (one field, `+0x08 = 01`, the value Soldier/Knight/Swordmaster use): a unit whose current class is in that tree can change into them; units in the female tree see them in the grid but the game refuses the change. This is the game's own tree rule, not a limitation of the patch. Set a class's **Class tree** to **Both trees** in the studio to let any unit change into it.
- Combat behaviour is the template class's (Swordmaster / Knight / Valkyrie / Witch), with the new growth table; when the change is applied the game writes its own class data and keeps level/EXP.

### 8 new items — item IDs 192–199

| ID | Name | Built on | Stats | Price | Shop tab |
|---|---|---|---|---|---|
| 192 | **Dawnblade** | Oracion | sword, power 71, INT +8, Bane RES +5, Banish | 4,400 G | Weapons |
| 193 | **Thunderpike** | Zephyrus | two-handed piercing, power 70, Earth RES +5, Wind element | 3,500 G | Weapons |
| 194 | **Astral Robe** | Spell Robe | robe: PHYS DEF 12, Spell DEF 15, spell PWR +5, INT +5, PHYS RES +4 | 2,800 G | Armor |
| 195 | **Sage's Ring** | Amulet | accessory: Spell DEF 20, INT +7 | 3,200 G | Accessories |
| 196 | **Earthshaker** | Sanscion | two-handed hammer, power 76, Confusion, Earth element | 3,200 G | Weapons |
| 197 | **Frost Orb** | Dragon Gem | accessory: weight 1, Spell DEF 12, INT +4 | 2,800 G | Accessories |
| 198 | **Storm Crest** | Cassowary Feather | accessory: weight 1, Spell DEF 8, AGI +5 | 3,000 G | Accessories |
| 199 | **Ember Crest** | Firecrest | accessory: weight 1, Spell DEF 8, STR +5 | 3,000 G | Accessories |

- **Where to get them:** they are in the starting stock of the shops (first tier), so the first shop you can enter sells them right away. In the buy screen the shop has category tabs at the top (helm / weapons / armor / accessories / general): press `Up`, then `Left`/`Right` to switch tabs.
  - **Weapons tab:** Dawnblade, Thunderpike, and **Earthshaker** (the weapons list scrolls: press `Down` to reach Earthshaker as the 7th row).
  - **Armor tab:** Astral Robe.
  - **Accessories tab:** Sage's Ring, **Frost Orb**, **Storm Crest** and **Ember Crest** (the accessories list scrolls: press `Down` to reach the three new ones below Sage's Ring).
- Each item has its own name, icon (the ROM icon archive's picture for its **own ID** — item 192 is icon 192, Frost Orb is icon 197; the eight IDs 192–199 all have icons in the archive), price, help text and stats; buying, selling and equipping use the same item fields as the template items.
- The game's help texts for the items and classes are stored in the relocated help bank and are formatted like the game's own help cards (two lines per page). The new texts (transcribed from the build model `tests/rev7_model.json`):
  - **Frost Orb** (help 393): *"An orb of ever-frozen water that calms the mind and steadies the bearer's spells. Spell DEF 12. INT+4. New accessory."*
  - **Storm Crest** (help 394): *"A crest like a forked bolt of lightning, worn to quicken the bearer's step. Spell DEF 8. AGI+5. New accessory."*
  - **Ember Crest** (help 395): *"A crest shaped like a leaping flame, worn to lend the bearer's arm a forge's heat. Spell DEF 8. STR+5. New accessory."*

## Start here: make it yours with the Mod Studio

The template is meant to be edited, not just played. Everything in this patch is
data in one project file:

1. Start the studio (`Knight of Lodis Mod Studio.cmd` or
   `python studio.py`, in the studio root) — see
   [`../README.md`](../README.md).
2. Open the **ExampleMod** project (Open → ExampleMod).
3. Change anything: a class's name, help, requirements, growth or stats; an
   item's name, price, power, stat bonuses or shop stock; the class tree.
   Rename a vanilla class, add another item to a shop tier, and so on.
4. Press **Build patch**: the studio validates the model and writes your own
   `.ips`/`.bps`/`.gba` and a report, and can install it into the game's `mod\`
   folder in one click.
5. Launch the game and try it. The studio's own README covers what each field
   means, the four-class / eight-item limits, and the built-in checks.

Useful starting points in the project: classes 60–63 (new classes), items
192–199 (new items), the shop stock tiers (`stock`), and the help texts. The
fresh template rebuilds `NewClassesAndItems.ips` byte for byte (sha1
`286b834f…`), so you can confirm you started from the original.

To make your **own example**: change the names, stats, prices and help texts
above, rebuild in the studio, and keep the result as a new project under
`projects/` (for example `MyMod.json`). The hand-built
technical documents in `technical/` describe how the patch format works; the
studio does that work for you.

## How it works (short version)

- **Classes 60–63** are unused placeholder rows in the class table (`0x086166C8/720/778/7D0`). They are rewritten in place as real human classes: free name IDs 345 / 354 / 424 / 469, sprites/palettes copied from Swordmaster / Knight / Valkyrie / Witch, flags `0x0007`, the template's requirement bytes, new growth and combat fields, and new help texts 384–387. The class-change grid's 3-tab table (`0x0860E2A8`) and its lists are relocated to the ROM tail with a fourth pair of columns (count 14 → 18), the R-menu class list's groups (`0x0860E1D4`) are extended, and the pool words that pointed at the old lists are retargeted. (Unchanged from rev6.)
- **Items 192–199** are written into the item table's tail: 36-byte records at `0x08618A60 + 36×(id − 192)`, the eight rows fitting the original ROM's free data after the item table. Rows 192–196 were rev6; rows 197 / 198 / 199 sit at `0x08618B14` / `0x08618B38` / `0x08618B5C`. Names: items 192–196 use the clean free name IDs 295 / 329 / 353 / 366 / 427 (rev6); items 197–199 use **name IDs 489 / 490 / 491**. Help texts: 388–392 (rev6) and **393–395** (rev7), all in the relocated help bank1 at `0x087E0000` (the 512 u16 entries were moved out of `0x0874B6DC` in rev6; 393–395's texts are at bank1 offsets `0xE7FB` / `0xE877` / `0xE8EC`). Stats, icons and effects are copies of the template items (Dragon Gem, Cassowary Feather, Firecrest), with the new numbers above.
- **Name extension (rev7):** the 489-entry name-pointer table at `0x08623678–0x08623E1C` has no room for new entries, and the bytes right after it (`0x08623E1C–0x086254D8`) are not strings but the **character-name string pool** — 830 strings (5,820 bytes) referenced only by the 830-entry u32 pointer table at `0x086254D8–0x086261D0`. rev7 copies that pool to the ROM tail (`0x087F0000–0x087F16BC`) and retargets all 830 pointers. The freed 5,820 bytes are now the name extension: **name ids 489–491** are three new u32 pointers at `0x08623E1C` / `0x08623E20` / `0x08623E24` (strings in the `0x087D7000` blob: "Frost Orb", "Storm Crest", "Ember Crest"), and the four class-name pointers 345 / 354 / 424 / 469 (at `0x08623BDC` / `0x08623C00` / `0x08623D18` / `0x08623DCC`) now point into the same blob (`0x087D705C` / `0x087D7067` / `0x087D706F` / `0x087D7079`). That leaves **830 free name ids (489–1318)**: 3 used, 827 still free. The game's own name lookup indexes the table by id (no bound check), so the new names show in the game's UI — see "Verified".
- **Shop stock:** the shop's table T1 is relocated to `0x087D7500`; stock group 0 now lists 20 records (1, 50, 71, 82, 91, 112, 124, 125, 165, 169, 175, 176, 192–199), so the starting shops list all eight items, and its 5 pointer-pool words are retargeted. T2 (`0x087D7200`) and the 8-item list (`0x087D7300`) are relocated as well and unchanged from rev6 (10 pool words retargeted).
- **No instruction byte changes.** The build writes data tables and retargets 28 literal pointer words the game reads in its code pools (112 B; data the recompiler's code check accepts). The validator reports `no code touched`; a 1,200-frame boot of the patched ROM is byte-identical to the stock ROM's; the diff is 67,705 changed bytes in 2,263 ranges.

Details, addresses and the reasoning are in `technical/REV7.md` (rev7), `technical/BUILD.md` and `technical/REPORT.md` (rev6 and earlier). The patch was built and validated from the build session's temporary scratch tree (not kept; the artifacts are the ones in this folder); an independent rebuild from the same model (`technical\rev7_report.json`, script `technical\make_rev7_report.py`) produced identical SHA-1s.

## What was verified in-game

### rev7

In-game QA was done headless on the 1.5.0 Windows executable (`../QA-1.5.0-stock-game.md`, the full report; 40 runs, no crash/hang/timeout). Summary:

- **Patch loading / boot (lead):** IPS and BPS accepted by the 1.5.0 desktop engine — `IPS patch, 67705 bytes changed, no code touched`; patched ROM SHA-1 `1144ee0a…`; 8,813 bytes differ from rev6. Stock / rev6 / rev7 1,200-frame headless boot dumps are byte-identical (sha256 `ea444f3176da9a32…`).
- **Items 197–199 in the shop: PASS** (screenshots 15–18, 22–24). The accessories tab shows `Sage's Ring` · `Frost Orb` · `Storm Crest` · `Ember Crest`, each with its icon and the expected price; the GOTH box / dialogs read **2800** (Frost Orb), **3000** (Storm Crest), **3000** (Ember Crest); Sage's Ring remains 3200. The game's own HELP card shows the first two lines of each new text (16, 22, 23); the full text is in the model and in the recomp's second-screen card (21). **Buy flow:** `"1 Frost Orb for 2800 Goth?"` (17) → Yes → `"Would you like to see anything else?"`, **WAR FUNDS 999999 → 997199** (24) → the accessories list shows **`Frost Orb 0/ 1`** (18).
- **Names from the relocated character-name pool (the key risk): PASS.** In the game's own UI all new names render correctly — `Frost Orb`, `Storm Crest`, `Ember Crest`, `Dawnblade`, `Thunderpike`, `Earthshaker`, `Astral Robe`, `Sage's Ring` — and the existing names around them (`Short Sword`, `Tower Shield`, `Hard Leather`, `Leather Hat`, `Scipio's Staff`, `Short Bow`, `Alphonse`, `Soldier`, `Squire`, `Templar`, `Berserker`); no garbled/blank/wrong name.
- **Recomp-drawn names for IDs ≥ 489: on stock 1.5.0 the anticipated caveat was confirmed; lifted only in the separate 1.6.0 fork.** Where the *recomp itself* draws an item name (the second-screen item box), 1.5.0 showed Frost Orb's name **blank** — icon, price, stat deltas and the full help text were there (19 vs 20, the identical box for Sage's Ring with name id 366; 21). Cause: `kNameCount = 489` (`src\kol_unit_data.cpp:58`, `read_name` `:389`, the stock recomp's source, not part of this repository) — the recomp's own table, which stopped at the last vanilla name id. **In the separate 1.6.0 Enhanced Edition fork `kNameCount` is 1319 for the USA game**, so there the recomp reads the extended name ids 489–1318 too and the second-screen item box shows `Frost Orb`, `Storm Crest` and `Ember Crest` (screenshots 19–20 are the 1.5.0 before-picture, kept as history; that fork's in-game verification is not part of this release). The game's own list/dialog text showed the names correctly in both builds.
- **rev6 replays re-run on rev7: PASS, no regressions.** 16 of 18 comparable outputs are pixel-identical to the rev6 captures (weapons/armor/items tabs, DOWN scrolls, helps for 192–196, class-grid/CHECK/Templar-change screens); the 2 that differ are where rev7 changed content — the accessories tab (new rows; 08 superseded by 15) and Sage's Ring's help card (the card itself pixel-identical; the list area below now shows Storm/Ember Crest rows). Class-change path re-checked on rev7: 18 entries including 60–63, `CHECK Change character's class?` for Berserker/Templar, Templar applied (unit class byte = 61) — pixel-identical to the rev6/rev5 grabs.
- **Not verified in QA:** buying Storm Crest / Ember Crest (only Frost Orb bought; their prices and help cards were read); Frost Orb in the party item bag / unit sheet (the shop counter 0/1 and funds are the purchase evidence); "Spellblade"/"Archmage" names individually under the cursor on rev7 (they are in the 18-entry allowed list; class screens are pixel-identical to rev6's); sell tab, second stock tier, equipping the new items in battle — as in rev6.

### rev6 (history — those bytes are unchanged in rev7)

- **Patch loading:** IPS and BPS both accepted by the 1.5.0 desktop engine — `58982 bytes changed, no code touched`; patched ROM SHA-1 `098968c2…`; boot 200 frames OK; 1,200-frame boot picture identical to the stock ROM's; a rehashed save state of the patched ROM loads and runs.
- **Class grid, on the patched ROM:** the grid shows **18** cells (base: 14); the four new classes are present and selectable; with the test state at Lv. 1 the game allowed `{1, 2, 22, 60}` for Alphonse, i.e. Spellblade is already reachable once its requirements are met; choosing Spellblade → `CHECK: Change character's class?` → **Yes** → the class changes, the status window shows **Spellblade** (name, class sprite, help, new growth). With stats and an emblem applied to the test state, **Templar** was selectable, checked and applied (class 61). **Berserker** was selectable at Lv. 1 in the same way (its requirements are the Soldier's); the full "allowed" set for the hacked unit is `{1,2,3,5,7,9,11,13,14,17,19,22,60,61,62,63}`. Archmage was never changed in-game (only reachable with its requirements, like any class).
- **Shop, on the patched ROM:** the three new weapons appear in the weapons tab (Dawnblade, Thunderpike, and Earthshaker when the list is scrolled down); Astral Robe appears in the armor tab; Sage's Ring in the accessories tab. Names, icons and prices are the new ones. The help cards display the new texts correctly (Dawnblade: *"One-handed weapon (Virtue). Power 71. INT+8, Bane RES+5."*; Earthshaker: *"Two-handed hammer (Earth). Power 76. Confusion effect."* — Astral Robe and Sage's Ring open their multi-page cards). **Purchase:** hand on Earthshaker, `A` → the game asks `"1 Earthshaker for 3200 Goth?"` → Yes → `"Would you like to see anything else?"`; war funds went 999,999 → **996,799** and the row's count became `0/1` (one now owned).
- **Rev6 vs rev5:** the only difference was the shop-stock relocation (T1 region + 5 pool words), so the class checks (made on rev5) hold for rev6 as well.

Not exercised in any run: Android/Thor, a full playthrough with modded saves, equipping the new items and their battle effects (they are clones of existing items), female-tree access to the new classes, the game's second shop stock tier / the 8-item list, and the "sell" tab of the shop. Screenshots 02–04 come from the class checks on rev5, 05–14 from the shop checks on rev6 (08 and 14 are rev6 captures whose accessories list predates the three new rows — 15 is the rev7 accessories view; 14's help card itself is unchanged), 15–24 from the rev7 checks.

## Screenshots

| # | File | Shows |
|---|---|---|
| 01 | `01-class-grid-base-14-classes.png` | base class-change grid before the mod (14 cells) |
| 02 | `02-class-grid-new-classes.png` | the modded grid at the end: new classes present, CHECK box over Berserker (rev5) |
| 03 | `03-class-grid-templar-check.png` | hand on Templar, `Change character's class?` (rev5) |
| 04 | `04-after-class-change-templar.png` | Alphonse after changing: status window says Templar (rev5) |
| 05 | `05-shop-weapons-new-items.png` | weapons tab: Dawnblade, Thunderpike (rev6) |
| 06 | `06-shop-weapons-scrolled-earthshaker.png` | weapons tab scrolled down: Earthshaker (rev6) |
| 07 | `07-shop-armor-astral-robe.png` | armor tab: Astral Robe (rev6) |
| 08 | `08-shop-accessories-sages-ring.png` | accessories tab: Sage's Ring (rev6; the rev7 accessories list has the three new rows below it — see 15) |
| 09 | `09-buy-earthshaker-dialog.png` | `"1 Earthshaker for 3200 Goth?"` (rev6) |
| 10 | `10-after-purchase-funds.png` | after buying: funds 996,799, Earthshaker 0/1 (rev6) |
| 11 | `11-help-dawnblade.png` | Dawnblade's help card in the shop (rev6) |
| 12 | `12-help-earthshaker.png` | Earthshaker's help card in the shop (rev6) |
| 13 | `13-help-astral-robe.png` | Astral Robe's help card (rev6) |
| 14 | `14-help-sages-ring.png` | Sage's Ring's help card (rev6; card identical on rev7, list area below shows the new rows) |
| 15 | `15-shop-accessories-new-items.png` | rev7 accessories tab: Sage's Ring, Frost Orb, Storm Crest, Ember Crest — names, icons, prices |
| 16 | `16-help-frost-orb.png` | rev7: Frost Orb's help card (first two lines) with list below |
| 17 | `17-buy-frost-orb.png` | rev7: `"1 Frost Orb for 2800 Goth?"` Yes/No dialog |
| 18 | `18-after-buy-frost-orb.png` | rev7: after the purchase — `Frost Orb 0/ 1`, WAR FUNDS 997199 |
| 19 | `19-recomp-item-box-frost-orb-name-blank.png` | 1.5.0: recomp second-screen item box for Frost Orb — icon/stats/price shown, **name blank** (kNameCount caveat; fixed in the separate 1.6.0 fork) |
| 20 | `20-recomp-item-box-sages-ring-for-comparison.png` | 1.5.0: same recomp box for Sage's Ring (name id < 489) — name shown |
| 21 | `21-recomp-2nd-screen-help-frost-orb-full-text.png` | rev7: recomp second-screen help card with the full Frost Orb text |
| 22 | `22-help-storm-crest.png` | rev7: Storm Crest's help card |
| 23 | `23-help-ember-crest.png` | rev7: Ember Crest's help card |
| 24 | `24-after-buy-dialog-funds-997199.png` | rev7: `"Would you like to see anything else?"` after buying Frost Orb — WAR FUNDS 997199 |

## Limits and notes

- The four classes reuse existing portrait/palette art (Swordmaster, Knight, Valkyrie, Witch) via their appearance field; in the class-change grid their cells draw **class 22's** 16×32 figure (any class past the 11th entry of a tab's list reuses the last cached sprite — a code-level limit, not a data one). No new artwork is created.
- The 4 new classes use the male class tree (see above). Their requirements are the same as their template classes'.
- **Items: 8 is the data-only maximum on the stock 1.5.0 game.** The item accessor compares IDs against `0xC7`, so IDs beyond 199 cannot be added data-only; all eight spare rows (192–199) are now used. 200–203 (`0xC8–0xCB`) are the "made items" the game builds in RAM for its Snapdragon sword; 204–255 are unused but unreachable without a guest-code change. A recomp release change would need to raise `kMaxRomItem` (`0xC7` in `src\kol_unit_data.cpp`, the stock recomp's source, not part of this repository) together with the guest accessor and icon routine (`0x081437AC`, `0x0813FE3C`). The separate 1.6.0 Enhanced Edition fork (not part of this release) adds the hooks that make item IDs 204–255 usable; this studio and this template use 192–199 only.
- **Names: 9 clean free ids are spent; ids 489–1318 are available through the relocated character-name pool** (830 freed slots, 3 used by rev7, 827 still free — each costs one 4-byte pointer in the freed region and a string in the tail blob).
  - **Recomp caveat (confirmed in-game on 1.5.0; lifted only in the separate 1.6.0 fork):** the 1.5.0 recomp reads names with `kNameCount = 489` (`src\kol_unit_data.cpp:58`; `read_name` at `:389`), so where the *recomp itself* draws a name, a name with id ≥ 489 is not read and shows blank — QA saw the second-screen item box show Frost Orb's icon, price and stats but no name (19 vs 20). The game's own UI reads the name table directly and shows the new names correctly in the shop list, dialogs and help context (15–18, 22–24). **In the separate 1.6.0 Enhanced Edition fork `kNameCount` is 1319 for the USA game** (`src\kol_unit_data.cpp:58`; the Japanese program stays at 489), so there recomp-drawn names for ids 489–1318 work too — that fork's in-game check showed the second-screen item box with Frost Orb, Storm Crest and Ember Crest; the guest side already worked.
- **Help texts are longer than the game's shop card shows:** the game's own shop HELP box is a fixed 2-line card, so it displays the first two lines of each new text (16, 22, 23); the full text is in the model and is rendered in full by the recomp's second-screen help card (21). Same behaviour as the rev6 items (13, 14).
- **Classes are still 60–63 on the stock 1.5.0 game.** The class table has 85 rows; only rows 0 and 60–65 carry the `None` name, and only **60–63** are free for new classes here. Rows 64, 65 and 77–84 cannot be used as new classes on the stock game: the class-change grid's picture routine (`0x08143530`) loops forever for those ids, and rows 77–84 are named in-use/NPC-style rows; rows 66–76 are named in-use classes (the routine returns for them, but they are real classes, not free slots). The class table is full after row 84, and the `allowed[]` table at `0x02001334` collides with a story-event flag at class IDs ≥ `0x9C` (156). The separate 1.6.0 Enhanced Edition fork (not part of this release) adds a class-picture hook that makes all fourteen rows 60–63, 64, 65 and 77–84 usable for new classes, and its fork-era studio offers 14 class slots / 60 classes; this standalone studio and this template stay stock-1.5.0-only, with the four free slots 60–63.
- **License:** the ExampleMod patches, this README, the technical notes, the screenshots and the studio project come under the **PolyForm Noncommercial License 1.0.0** ([`../LICENSE`](../LICENSE)), the same license as Knight of Lodis Recomp and gbarecomp: free for any noncommercial use, not for sale or other commercial use. This is a fan-made mod, not affiliated with or endorsed by Nintendo, Quest, Square Enix or the Knight of Lodis Recomp authors; the game ROM and its data are not distributed — use your own USA ROM.
- The patch was built for the US ROM (SHA-1 `85a46320…`). It is not for the Japanese ROM.
- This folder is the template mod's home; the studio project `projects/ExampleMod.json` is tracked with the studio.
