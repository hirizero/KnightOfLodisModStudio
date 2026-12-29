# REV7 — release build of NewClassesAndItems (four classes + eight items, name ids 489+)

Date: 2026-12-28. This file is the **rev7** section of the technical record; `BUILD.md`,
`REPORT.md` and `final_report-rev6.txt` remain the history of rev1–rev6.

rev7 keeps every rev6 change (classes 60–63, items 192–196, the class grid, screen-15
group 7, helps 384–392) and adds **items 197–199**, three new help texts (393–395), the
three new records in shop stock T1 group 0, and the **name-extension**: name ids 489–491
were made available by relocating the 830-entry character-name string pool out of the
bytes right after the name table.

## Artifacts

| file | bytes | SHA-1 |
|---|---|---|
| `NewClassesAndItems.ips` | 70,659 | `286b834fc985dfb7a7e06a150241bad29ebf91eb` |
| `NewClassesAndItems.bps` | 72,905 (literal-only BPS, same effect) | `d1a337698ab19432a9418e394f30d47b678dca10` |
| patched ROM (both patches) | 8,388,608 | `1144ee0a0f196f5959d1281751791dd02cdb0536` |

- Base ROM: `Tactics Ogre - The Knight of Lodis (USA).gba`, SHA-1
  `85a46320a31f16f5c6dda27fc094edd078dbe43d`.
- Changed bytes vs base: **67,705** in **2,263** ranges (the range count is inflated
  because zero bytes inside the T1/help/name blobs match the zero tail; the byte count is
  the reliable one — same caveat as rev6).
- **No instruction byte is touched.** The build writes data tables and retargets 28 literal
  pointer words in the code pools (112 B; data the game reads, accepted by the recompiler's code
  check), so the 1.5.0 desktop loader log for the IPS is
  `IPS patch, 67705 bytes changed, no code touched`.
- Source of truth: `tests/rev7_model.json`; builder:
  `engine.py` (`build(rom, model)`, at the repository root). An independent rebuild by the docs
  worker in `technical\` (`rev7_report.json`, `make_rev7_report.py`) from the same model produced identical SHA-1s for the
  `.ips`, `.bps` and patched ROM.
- 1,200-frame headless boot dumps of stock / rev6 / rev7 are byte-identical (sha256
  `ea444f3176da9a32…`), run by the lead.

## REV7 vs REV6 — 8,813 differing bytes in 959 ranges

Everything below is the *actual* byte difference between the rev6-patched ROM
(`098968c2…`) and the rev7-patched ROM (`1144ee0a…`).

| Group | Bus address (file offset) | rev7 change |
|---|---|---|
| Item rows 197–199 | `0x08618B14`, `0x08618B38`, `0x08618B5C` (file `0x0618B14`, `0x0618B38`, `0x0618B5C`; 36 B each, region ends `0x08618B80`) | three new 36-byte item rows: 197 Frost Orb (template 157 Dragon Gem), 198 Storm Crest (template 158 Cassowary Feather), 199 Ember Crest (template 160 Firecrest) |
| Name pointers 345 / 354 / 424 / 469 | `0x08623BDC`, `0x08623C00`, `0x08623D18`, `0x08623DCC` | the 4 class-name pointers changed because the name strings blob was re-laid out: `0x087D703A→0x087D705C` (Spellblade), `0x087D7045→0x087D7067` (Templar), `0x087D704D→0x087D706F` (Berserker), `0x087D7057→0x087D7079` (Archmage) |
| New name pointers 489–491 | `0x08623E1C`, `0x08623E20`, `0x08623E24` | written into the freed bytes right after the 489-entry name table: `→0x087D703A` (Frost Orb), `→0x087D7044` (Storm Crest), `→0x087D7050` (Ember Crest) |
| Name strings blob | `0x087D7000..0x087D7082` (130 B; file `0x07D7000`) | rebuilt: items 192–199 at `0x087D7000..0x087D705C`, classes at `0x087D705C..0x087D7082` |
| Character-name pool | old `0x08623E1C..0x086254D8` (5,820 B) → new `0x087F0000..0x087F16BC` (file `0x07F0000`) | 830 strings copied to the tail; the 830-entry pointer table at `0x086254D8..0x086261D0` (file `0x06254D8`) retargeted (each entry 3 bytes changed; 830 ranges) |
| Help bank1 | `0x087E0000..0x087EE968` (file `0x07E0000`, 59,752 B) | 3 new entries appended after rev6's 384–392: help 393 at bank1 offset `0xE7FB` (124 B), 394 at `0xE877` (117 B), 395 at `0xE8EC` (124 B); table entries at `0x087E0312..0x087E0318` |
| Shop stock T1 | `0x087D7500` (file `0x07D7500`, 192 B write) | group 0 grows from 17 to 20 records: 197, 198, 199 at `0x087D7544`, `0x087D7548`, `0x087D754C`; groups 13/16/25/31/39 and the terminator shift 12 bytes later (`0x087D7550..0x087D75BE`) |

Unchanged from rev6 (the model rebuilds them, but the bytes equal rev6): class rows
60–63 (`0x086166C8/720/778/7D0`), grid tab lists `0x087D7100`/`0x087D7140` and the grid
table writes `0x0860E2A8..0x0860E2C8`, screen-15 g7 lists `0x087D7460`/`0x087D7480` and its
pointers/count, items 192–196, helps 384–392, the T1/T2/8-list **pool words**
(`0x08130E98`/`0x08131284`/`0x081316D0`/`0x081317D8`/`0x08131854` → `0x087D7500`;
`0x081316CC`/`0x08131850` → `0x087D7200`; `0x08130F64`/`0x08131294`/`0x081313C4` →
`0x087D7300`), the T2 copy at `0x087D7200` and the 8-item list at `0x087D7300`.

## Name extension — the character-name pool relocation

The item-name pointer table holds 489 u32 entries at `0x08623678..0x08623E1C`
(`0x08623678 + 4*id`). Directly after it, the original ROM stores the **character-name
string pool**: `0x08623E1C..0x086254D8` (5,820 bytes, 830 strings), which belongs to the
830-entry u32 pointer table at `0x086254D8..0x086261D0` (used by the game's character
naming UI). Those 5,820 bytes are not name-table strings; the name table's 489 ids end at
`0x08623E1C`.

rev7, in order:

1. Copies the 5,820-byte string pool to the ROM tail at `0x087F0000..0x087F16BC`.
2. Retargets all 830 character-name pointers at `0x086254D8..0x086261D0` to the new pool
   (`0x086254D8` → `0x087F0000`+; the first pointer becomes `0x087F0000` + 0; last entry
   points into `0x087F16B4`).
3. Writes the three new name pointers for ids 489, 490, 491 at `0x08623E1C`, `0x08623E20`,
   `0x08623E24` — the first 12 bytes of the freed pool region — pointing at the strings
   `0x087D703A` (Frost Orb), `0x087D7044` (Storm Crest), `0x087D7050` (Ember Crest).
4. Leaves the rest of the old pool in place (`0x08623E28..0x086254D8` unchanged,
   unreferenced). The old pool's first 12 bytes are the only bytes of that region written.

So the name table now has 492 valid entries (ids 0–491); the bytes freed by the pool give
room for `(0x086254D8 - 0x08623E1C)/4 = 830` extra name pointers in total — 3 used by rev7
(489–491), **827 still free** (ids 492–1318). `NAME_EXT_IDS = 830` (`engine.py:118`) is the
cap: a model may declare up to 830 extended name ids (489..1318) in one build, on top of the
nine `FREE_NIDS`. The ids cannot run out in practice: at most 285 distinct names can be needed
in one build (12 new entries + 273 shared-name splits) against 839 available (9 + 830); the
build would refuse ("no free name id left") only if they ever did.

Engine note (verbatim): *"name ids 489+ used: the 830 character-name strings were moved to
0x087F0000 and their pointer table retargeted; name pointers 489.. use the freed bytes
after the name table"*.

## New items 197–199

| ID | Name (nid) | Help | Template | Stats (from `rev7_model.json`) | Price | Shop |
|---|---|---|---|---|---|---|
| 197 | Frost Orb (489) | 393 | 157 Dragon Gem | accessory (kind 16, category 5), weight 1, Spell DEF 12, INT +4 | 2,800 G | T1 group 0, Accessories tab |
| 198 | Storm Crest (490) | 394 | 158 Cassowary Feather | accessory, weight 1, Spell DEF 8, AGI +5 | 3,000 G | T1 group 0, Accessories tab |
| 199 | Ember Crest (491) | 395 | 160 Firecrest | accessory, weight 1, Spell DEF 8, STR +5 | 3,000 G | T1 group 0, Accessories tab |

Help texts (new bank1 offsets `0xE7FB`, `0xE877`, `0xE8EC`):

- 393 (Frost Orb): *"An orb of ever-frozen water that calms the mind and steadies the
  bearer's spells. Spell DEF 12. INT+4. New accessory."*
- 394 (Storm Crest): *"A crest like a forked bolt of lightning, worn to quicken the
  bearer's step. Spell DEF 8. AGI+5. New accessory."*
- 395 (Ember Crest): *"A crest shaped like a leaping flame, worn to lend the bearer's arm a
  forge's heat. Spell DEF 8. STR+5. New accessory."*

The three rows are 36-byte copies of the template rows with name id, price and help id
overwritten (the same construction as items 192–196). T1 group 0 therefore reads:
`1, 50, 71, 82, 91, 112, 124, 125, 165, 169, 175, 176, 192, 193, 194, 195, 196, 197, 198, 199`
(then groups 13, 16, 25, 31, 39 as before). T2 and the 8-item list are byte-for-byte the
rev6 copies.

## Engine build notes for rev7 (verbatim from `engine.build`)

```
class-change grid and screen-15 group 7 extended with 4 new class(es)
shop stock changed: T1, T2 and the 8-item list relocated to the tail; 10 pool words retargeted
name ids 489+ used: the 830 character-name strings were moved to 0x087F0000 and their pointer table retargeted; name pointers 489.. use the freed bytes after the name table
help bank1 relocated to 0x087E0000; 18 pool words retargeted
```

Report fields from the same build: `changed_bytes 67705`, `ranges 2263`, `new_classes
[60,61,62,63]`, `new_items [192..199]`, `help_ids` 384–395, `name_ids` 295, 329, 353, 366,
427, 489, 490, 491, 345, 354, 424, 469. `tests/rev7_model.json` is the
source of truth for those values.

## Validation and checks

- **Loader:** IPS accepted by the 1.5.0 desktop engine; log `IPS patch, 67705 bytes changed,
  no code touched`; patched ROM SHA-1 `1144ee0a…`.
- **Boot:** stock / rev6 / rev7 1,200-frame headless boot dumps byte-identical (sha256
  `ea444f3176da9a32…`), checked by the lead.
- **In-game QA (parallel `qa` worker, rev7, headless on 1.5.0; report
  `QA-1.5.0-stock-game.md` at the repository root, screenshots 15–24 in `README.md`):** PASS — accessories tab
  lists Frost Orb / Storm Crest / Ember Crest with icons and prices 2800 / 3000 / 3000;
  help cards open; `"1 Frost Orb for 2800 Goth?"` → WAR FUNDS 999999 → 997199, list shows
  `Frost Orb 0/ 1`; the game's own UI renders all new names (items and `Templar` /
  `Berserker`). rev6 replays re-run on rev7: 16/16 comparable outputs pixel-identical;
  the 2 that differ are the accessories tab and Sage's Ring's help list area, where the
  three new rows appear. Class-change path re-checked (18 entries incl. 60–63, Templar
  applied, unit class byte 61). 40 runs, no crash/hang/timeout.
- **Recomp caveat (confirmed by QA, not a rev7 failure):** the 1.5.0 program's own name
  reader uses `kNameCount = 489` (`src/kol_unit_data.cpp:58`, `read_name` line 389), so
  names with id ≥ 489 are not read by the *recomp's* name-drawing code: the second-screen
  item box shows Frost Orb's icon, price and stats with the **name blank** (screenshot 19
  vs 20 for Sage's Ring). The game's own shop/help code reads the name table directly and
  shows the names correctly (15–18, 22–24); the recomp's second-screen help card renders the
  full text (21). Raising `kNameCount` is the program-side change that would let the
  recomp draw those names too.

## Rebuilding

```
python -c "import json,sys; sys.path.insert(0,'.'); import engine; \
rom=open(r'<base ROM>','rb').read(); m=json.load(open(r'tests/rev7_model.json',encoding='utf-8')); \
r=engine.build(rom,m); print(r['ips_sha1'], r['bps_sha1'], r['sha1_patched']); print('\n'.join(r['notes']))"
```

The build is deterministic; the lead's run wrote its artifacts to a temporary folder (not kept; the artifacts are in this folder)
(`NewClassesAndItems.ips`, `.bps`, `patched.gba`) and the docs worker's run to
`technical\`. `final_report.txt` in this folder is regenerated from the rev7 build
report (`technical\rev7_report.json`) in the same layout as rev6's report (kept as
`final_report-rev6.txt`).
