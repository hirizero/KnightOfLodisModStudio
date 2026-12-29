# Studio-built patches — in-game verification (play, 17:37–18:09)

Base ROM: the stock USA ROM, `Tactics Ogre - The Knight of Lodis (USA).gba` (sha1 85a46320…; any copy of the stock USA ROM works).
Engine: `engine.py` at the repository root. `engine.load_rom(path)` returns a dict; pass ROM **bytes** to `engine.build`.
Scratch folders (`play\...`, `pdir\...`) and the states and replays they held are from the QA run and are not shipped; the screenshots named below are in `ExampleMod/screenshots/`.

## Golden
`engine.build(open(base,'rb').read(), tests/rev6_model.json)` → ok True, IPS 60948 B, sha1 **f32769d85c41e7c00f023b58af80794f70bbaeac** = the rev6 patch (history; rev7 is the current deliverable in `ExampleMod/NewClassesAndItems.ips`); patched ROM sha1 **098968c2500e34346bc7a0473491c06d24b483b8**.

## State identity
A state saved on the base ROM loads on a patched ROM once the 40 ASCII hex chars at file offset **0x08..0x30** are replaced by the patched ROM's sha1 (0x08..0x2C is wrong: the file grows by 4 bytes → `snapshot: impossible section count`). Helper used: `rewrite(src,dst,sha)` (keep 651728 B).

## 1) Vanilla edits
- Engine constraint found: with the rev6 content, renaming **class 1 (Soldier) alone** is refused: `class 1: name id 9 is shared and all 9 free name ids are in use` (Soldier shares name id 9 with class 2, also "Soldier"; rev6's 4 new classes + 5 new items use all 9 free name ids 345,354,424,469,295,329,353,366,427). Item 1 edits alone build fine (IPS 61009 B, sha1 9b34ac8b…). A vanilla-only model (`default_model(rom)` + both edits) builds (183 B IPS; class 1 moved to new name id 345).
- Workaround patch **V2** (rev6 + class 1 AND class 2 → "Squire" + item 1 → "Test Blade", price 400): IPS 61025 B sha1 `48caaec30044c7f025a23d36d9767341f955dc72`, patched ROM sha1 `d4ddf893c8d3c3b612ffc312ece284f39fb4d599`. Side effect: class 2's name is "Squire" too (shared name id rewritten in place).
- Data dir `play\sdir`: totkol.gba (base) + `mod\m.ips` (V2) + `wm.state0`, `statB.state0` (hash-rewritten to d4ddf893…), `wmrich.state0` (same + u32 EWRAM 0x02001184 = 1000 war funds).
- **Class name**: `st_squire_grid.png` — class-change screen: top card "Squire", CLASS label "Squire" (Soldier's name is replaced; class sprite unchanged).
- **Shop**: `st_testblade_weapons2.png` — weapons tab (UP, RIGHT, DOWN, UP): row 1 "Test Blade 1/1", GOTH **400**. (`st_testblade_weapons.png` = hand on row 2 Scipplay's Staff; after a tab switch the cursor lands on row 2, press UP for row 1.)
- **Buy**: `st_testblade_buy2.png` — "1 Test Blade for 400 Goth?" Yes/No (cost preview ×400 ×1 = 400 GOTH, WAR FUNDS 1000). `st_buy3.png` — "Would you like to see anything else?" + WAR FUNDS **600** GOTH. Dump `mem_st_buy3.bin` / `mem_st_buy4.bin`: EWRAM 0x02001184 = 600 (was 1000) → charged 400. (A on Yes needs spacing: at 66200 the dialog was still up with funds 1000; at 68600 funds 600.)
- Keys (absolute frames from state at 60000; 6-frame holds): R@60100, RIGHT@60400, A@60700 (shopkeeper), A@62100 (Buy menu), A@62400 (Item), A@62700 (list), UP@63000, RIGHT@63300 (weapons tab), DOWN@63600, UP@63900 (row 1), A@64400 (dialog), A@65700 (Yes), A@66800/A@68000 (through "anything else?"). Class grid keys: route (R 60100, A 60400/61700/62000/62300/63000, R 63700, RIGHT 64100, RIGHT 64300, A 64500, A 65500) → grid at 66100.

## 2) Studio-built new content (golden rev6, patched ROM 098968c2…)
Data dir `play\sgdir`: totkol.gba (base) + `mod\StudioTest.ips` (golden) + `wm.state0`, `statB.state0` (hash-rewritten to 098968c2…).
- `st_rev6_grid.png`: 18-slot grid, hand on slot 16: icons for Spellblade (60, upper col 7), Templar (61, lower col 7), Berserker (62, upper col 8, hand), Archmage (63, lower col 8) plus Beast Tamer (22); CLASS "Berserker"; top card "Soldier" (statB state, class not yet changed).
- `st_rev6_check.png`: CHECK "Change character's class?" / CLASS "Berserker".
- `st_rev6_shop_weapons.png`: weapons tab rows: Short Sword 1/1, Scipplay's Staff 0/0, Short Bow 0/0, Tower Shield 1/1, **Dawnblade 0/0**, **Thunderpike 0/0**; GOTH 270 (cursor row 2).
- `st_rev6_shop_earth.png`: after 6 DOWNs: **Earthshaker 0/0** (7th row, hand), GOTH 3200.
- Not re-shot here: Astral Robe (armor tab), Sage's Ring (accessories tab), help cards, purchase — covered by the mod README's rev6 checks; the engine IPS is byte-identical to the deliverable.

## 3) Mod-folder load
`play\stdir`: totkol.gba (base) + `mod\StudioTest.ips`, no state. 200 frames headless: rc=0, `st_boot.png` = ATLUS logo. Log (`stdir\logs\last_run.log`):
`desktop: mod ...\stdir/mod/StudioTest.ips: IPS patch, 58982 bytes changed, no code touched`
`rom_patched StudioTest.ips: IPS patch, 58982 bytes changed, no code touched; sha1=098968c2500e34346bc7a0473491c06d24b483b8`

## Mismatches / notes
- Class 1 rename alone is blocked by the engine's name-id budget when the rev6 new content is present (see §1); item rename works; both classes 1+2 renamed together works.
- Everything else matched: names/prices/icons, class grid, shop rows, funds charge, boot log and sha1.
- Files: `st_*.replay` (play\), `pdir\st_*.png` (screenshots + `st_boot.png`), `pdir\mem_st_*.bin` (dumps), `stjobs*.json` (job lists for `srun.py`).

## Class-tree tests (lead, after delivery)

- **Both trees (tree = 3) — verified.** Model = `tests/rev6_model.json` with class 60 renamed "Shieldmaiden", `tree: 3`, template/art/req/growth/combat from class 1; built through `engine.build` (patched sha1 `370bcbcb…`, `FemTest`-style dir `kol_both`). From `wm6e.state9` (world map + Organise flag): grid at frame 69000 → `allowed[] = [1,2,22,60,62]`, grid slot 14 = class 60, `5ED3[14]=14`, `5EF3[14]=14`; after A (CHECK) + A (Yes) at frames 68800/69300 → unit class bytes `+0x4F..+0x51 = 40 3c 01` → class became **60**. Screenshot: `kol_both/grid.png`, `kol_both/after.png`.
- **Female trees (tree = 2) — NOT verified.** A save state was edited so the unit is class 2 (female Soldier) with `+0x5E = 2` (`kol_fem`); the grid used the female list (first cell = class 2, count 18) but `allowed[] = [1,2,22,62]` still matched the male tree and class 60 (tree 2) stayed unselectable ("Class is not specified."), so the hack did not reproduce a genuine female-tree unit. The game decides the current tree through the unit's class bytes (`0x813FA44(a, b, 3)`), and the edited bytes did not flip it. Female-only new classes are written like the game's own female-only classes (tree byte = 2) but need a real female unit (or a proper unit-tree hack) to confirm in-game.
