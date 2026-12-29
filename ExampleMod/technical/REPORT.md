# task-3 REPORT — mod/patch validation boundary, source sites, free space, data-only plan

> **REV7 (2026-12-28) — current release build; the full rev7 section is in [`REV7.md`](REV7.md).**
> rev7 adds items 197–199 (Frost Orb / Storm Crest / Ember Crest) and name ids 489–491 by
> relocating the 830-entry character-name string pool to `0x087F0000` and retargeting its
> pointer table at `0x086254D8`; shop T1 group 0 grows to 20 records; helps 393–395 are
> appended to the relocated bank1. Artifacts: `NewClassesAndItems.ips` 70,659 B SHA-1
> `286b834fc985dfb7a7e06a150241bad29ebf91eb`; `.bps` 72,905 B SHA-1
> `d1a337698ab19432a9418e394f30d47b678dca10`; patched ROM `1144ee0a0f196f5959d1281751791dd02cdb0536`;
> 67,705 bytes changed in 2,263 ranges; loader log `IPS patch, 67705 bytes changed, no code
> touched`; stock/rev6/rev7 1,200-frame boot dumps byte-identical. Everything below is the
> rev6-era research report, kept as history: where it says "up to 8 new items (192–199;
> final build adds 5: 192–196)" or lists free name/help ids, the rev7 addendum in `REV7.md`
> supersedes it.

Author: `patch` (swarm worker). Date: 2026-12-28. Repo read-only at 39db6a9 ("1.5.0").
Scratch: the build worker's temporary tree (not kept; scripts `run.py`, `probe.py`, `ips.py`, `bps.py`, `vrun\`).
Exe under test: the 1.5.0 Windows build of Knight of Lodis Recomp (PE x86-64), headless `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy GBARECOMP_HANG_WATCHDOG=0 --data-dir <run> --frames 5 --no-window`.
All experiments used a **copy** of the ROM in the scratch data dir (`run\totkol.gba`), never the user's ROM.

---

## 0. TL;DR

* The 1.5.0 exe accepts **IPS, UPS, BPS** patch files (sniffed by content, extension irrelevant) from `<data-dir>\mod\*` or `--rom-patch` (only with `--rom`). The patched image is **validated byte-by-byte against a compiled-in code map**: any changed byte that is a *compiled instruction byte* is refused; **literal-pool words inside code are DATA and are accepted and honored at runtime**. Proof in-game: retargeting the obj/bg palette literal pools to appended palettes turned enemy sprites pure red/green (combo_26300.png vs base_26300.png, 1103 px pure red/green).
* A directly patched `totkol.gba` is **not** a bypass: the runtime checks the ROM SHA-1 (`85a46320a31f16f5c6dda27fc094edd078dbe43d`) and refuses to launch (`ROM SHA-1 mismatch ...`); the running mod file is the only path. "no code touched" is thus *not about the ROM* but about the patch's bytes vs the code map.
* The ROM id bounds are **instruction immediates** and cannot be changed data-only: item accessor `cmp r0,#0xC7` @0x081437BA / `cmp r2,#0xC7` @0x08143B26; class-grid picture-layer switch (ids >0x3F except 0x42..0x4C loop forever @0x081435A8). So data-only:
  * **classes: add ids 60–63** (existing template rows at 0x086166C8/720/778/7D0: nid 0 "None", race 2, art id 60–63, flags 0x0083, help 53 — retarget nid/race/art/flags/help, keep the rest) — the only safe ids without code edits; 85+ would overlap the item table.
  * **items: add ids 192–199** (rows currently occupied by JP name text at 0x08618A60..0x08618B80) — the only ROM-readable free rows without code edits; 200+ are made-item RAM rows.
  * new name strings must use **free nids** (only a handful clean: 345, 354, 424, 469 + words 295, 329, 353, 366, 427; **not** 419/476/477/479) or extend the pool.
  * new help text: **repurpose bank1 dummy ids 384–392** with bank1 relocated to the tail (its 18 pool words are all accepted) — bank2 has NO slack (0x0875C8DE is the live bank3 table, see §10) and 3 of its 19 pool words are code-flagged.
* **Code region 0x0860E100..0x0860E1D5 is flagged code** by the validator (214 bytes) although it is data: the screen-15 class lists 0x0860E130..0x0860E1D3 are **unpatchable**; the grid lists 0x0860E234.. and grid table 0x0860E2A8.. **are patchable**. Screen-15 additions require relocating group pointers (g1..g7 patchable; g0 p1 at 0x0860E1D4 has 2 code bytes → blocked); grid additions work with relocated lists.
* Free space for appended data: **ROM tail 0x087D6A2E..0x08800000** (169,426 B all zero; last nonzero 0x087D6A2D) is the cleanest place (within the 8 MB image). 0x08800000+ is readable at runtime too (combo test) but grows the file. Also 0x08618A60..0x0861A8F0 (JP name records; 0x1D70 B after the 8 item rows) and the 0xFF padding 0x0860BFEE..0x0860CFEC (~4 KB) are unreferenced candidates. The final build uses 0x087D7000..0x087EE7FB in the tail (help bank1 old content ends 0x087EE090; new entries 0x087EE090..0x087EE7FB).
* A full data-only delivery is feasible for **4 new classes (60–63) and up to 8 new items (192–199; final build adds 5: 192–196)** plus custom helps/names; everything else (item id ≥200, class id ≥85, new icons/sheet art, real sprite art for new classes) needs a rebuilt recomp + code mod (compiled-in).

---

## A. Validator / boundary of the 1.5.0 release exe

### A.1 How a mod is found and reported (from `src/kol_desktop.cpp` and the exe)

* Desktop `setup_mod_path(gdir)` scans `<data-dir>\mod\*` (regular files) and passes `--rom-patch <file>` to the child; `--rom` is passed only when `rom_given` or a mod exists. `--data-dir` given: `--rom`/`--rom-patch` may also come on the command line; tests confirmed `--rom <stock> --rom-patch <file>` works headless (`data-only` accepted, code refused, rc=1).
* Formats: **IPS, UPS, BPS**, sniffed by content: `PATCH` → IPS; `UPS1` → UPS; `BPS1` → BPS. A file that is not one of these is refused at the desktop layer (before the runtime):
  * `desktop: mod junk.bin refused: not an IPS, UPS or BPS patch` (moved to `<data-dir>\mod_refused\junk.bin`)
  * `desktop: mod empty.ips refused: not an IPS, UPS or BPS patch` (0-byte file)
  * `desktop: mod fake.ups refused: UPS: bad header`
  * `desktop: mod fake.bps refused: BPS: bad header`
  * `desktop: mod truncated.ips refused: IPS: no end marker`
  * `desktop: mod short.ips refused: IPS: record data cut short`
  * `desktop: mod shortblock.ips refused: IPS: record cut short`
  * `desktop: mod rle.ips refused: IPS: RLE record cut short`
  * `desktop: mod big.ips refused: IPS: writes past 32 MB`
  * `desktop: mod t.ips refused: IPS: data after the end marker`
  * UPS errors: `UPS: too short`, `UPS: bad header`, `UPS: made for a ROM of a different size`, `UPS: output past 32 MB`, `UPS: bad hunk`, `UPS: hunk cut short`.
  * BPS errors: `BPS: too short`, `BPS: bad header`, `BPS: made for a ROM of a different size`, `BPS: output past 32 MB`, `BPS: bad metadata`, `BPS: bad action`, `BPS: writes past the target`, `BPS: reads past the source`, `BPS: data cut short`, `BPS: bad copy offset`, `BPS: copy out of range`, `BPS: target not filled`.
  * (A naive "4-byte IPS offset" encoder gave `IPS: no end marker`; correct IPS = 3-byte big-endian offset + 2-byte big-endian size + data, terminated by `EOF`; a correct BPS with *SourceRead* action for unchanged gaps passed; my UPS encoder was not accepted — every variant reported `UPS: made for a ROM of a different size`, and the UPS parser's size check was not cracked; recommend not shipping UPS.)
* Accepted data patch log (`last_run.log`, stderr, also echoed on stdout):
  `desktop: mod C:\...\mod\lit2.ips: IPS patch, 23 bytes changed, no code touched`
  `[gbarecomp:runtime] rom_patched lit2.ips: IPS patch, 23 bytes changed, no code touched; sha1=1ad530c2763e7ef0f39da61003a222e9a2495210`
  then the game runs; the original `desktop: mod ...` line is in the log.
* Code refusal log (rc=0 via data-dir; the refuser starts the **original** game):
  `desktop: mod c4_code.ips refused: the patch changes the game's code (first at 0x080000C4); this build runs the original code compiled, so only patches that change data (text, tables, graphics) can be played. Compiled-in mod not matched: Tactics Ogre The Knight of Lodis - Vietnamese: its code differs at 0x08004AC4`
  The refused mod is moved to `<data-dir>\mod_refused\<name>` and the game runs unpatched (base screenshot identical, sha1 = stock).
* With `--rom <stock> --rom-patch <code patch>`: `[gbarecomp:runtime] ROM patch refused: the patch changes the game's code (first at 0x08004AC4); ...` rc=1, **does not run**.
* Compiled-in code mods (1.5.0): `Tactics Ogre The Knight of Lodis - Vietnamese` (USA, differs at 0x08004AC4), `Tactics Ogre The Knight of Lodis - pt-br` (USA), and the Japanese CHS one. A code patch is only accepted if it matches one of these compiled-in diffs; no match → refusal as above. (The old "Changing code is refused unless compiled mod" message comes from the exe string `the patch changes the game's code (first at 0x%08X); this build runs the original code compiled, so only patches that change data (text, tables, graphics) can be played`; the `Compiled-in mod not matched:` list follows.)

### A.2 Directly patching `totkol.gba` does NOT bypass validation

* Patching the data-dir `totkol.gba` (class byte 10) → log `[gbarecomp:runtime] ROM SHA-1 mismatch: got 76342c3f... expected 85a46320a31f16f5c6dda27fc094edd078dbe43d`, rc=1, does not launch.
* Directly patched ROM + code byte same result; a patched ROM with no mod file in `mod\` also refused by SHA-1.
* So the validation runs **on the patch** (which addresses it changes), against the code map; the ROM itself carries a fixed expected SHA-1.
* To launch patched content you need the mod file (or `--rom-patch`); the patched `totkol.gba` in the data dir is irrelevant.

### A.3 Accepted / refused matrix (1-byte IPS patches unless noted; `run\` data dir; `--frames 5`)

| Address / target | Result |
|---|---|
| class table 0x08615228 (class record byte, e.g. class 10 +0x18) | **ACCEPTED** data (`IPS patch, 1 bytes changed, no code touched`) |
| item table 0x08616F60 (e.g. item 10 +0x13) | **ACCEPTED** data |
| name string byte (0x08622F10, nid 188, old dead-copy entry) | **ACCEPTED** data |
| name pointer table entry / appended string 0x08800000 | **ACCEPTED**; appended data readable in-game (palette test) |
| literal pointer word 0x08130E98 (shop T1 literal 0x086224E4) | **ACCEPTED** as data — literal pools are NOT code |
| literal words 0x08130E9A, 0x08130E9C, 0x08130E9E, 0x08130EA0, 0x08130EA2 | **ACCEPTED** |
| instruction bytes 0x08130E2C, 0x08130E90, 0x08130E94, 0x08130EA4 | **REFUSED** first at that address |
| code byte 0x080000C4 | **REFUSED** first at 0x080000C4 |
| 0x08618A60 (JP name region head, item rows 192–199) | **ACCEPTED** data |
| 0x08618A60–0x08618CC0 (JP region) | **ACCEPTED** data |
| 0x0860CB14 (inside 0xFF padding) | **ACCEPTED** data |
| all 8 literal pointers of the shop/8-list/talent retarget (0x08130E98, 0x08130F64, 0x08130E9C, 0x08131284, 0x08131294, 0x081316D0, 0x081316CC, 0x081316E4, 0x08131854, 0x08131850, 0x08131830, 0x081317D8, 0x081313C4) | **ACCEPTED** (T1/T2/8-list relocation plan validated: `lit2.ips`, 23 bytes, `no code touched`) |
| 0x0875976C (help bank2), 0x0802B260 / 0x0802E338 (bank1 words), 0x0802B2C0 (bank2 word), 0x0802C030 (NAVI word), 0x0860D088 (strip table) | **ACCEPTED** data (these words are plain pointers; classic tables) |
| 0x080000C4 / any instruction byte in `generated` code | **REFUSED** |
| 0x080314A4, 0x080314AC, 0x080314B4, 0x080314B8 (literal-pool words that sit inside a decoded instruction run) | **REFUSED** (see A.4) |
| 0x080314BC, 0x080314C0, 0x080314C4 (next pool words) | **ACCEPTED** |
| 0x081538B8, 0x081538C8 | **REFUSED**; 0x081538BC? – accepted; 0x081538C0/C4/C8 pattern: 0x081538C8 refused |
| 0x0860E2A8 / 0x0860E2AC / 0x0860E2B0 / 0x0860E2B4 (class grid table pointers/count) | **ACCEPTED** |
| 0x0860E234..0x0860E235 (class grid list values), 0x0860E234 = 60 | **ACCEPTED** |
| 0x08044290 (literal word = ptr to grid table 0x0860E2A8) | **REFUSED** first at 0x08044290 |
| 0x0860E130, 0x0860E168, 0x0860E1C0, 0x0860E1CE, 0x0860E1D0..0x0860E1D5 | **REFUSED** (code run, A.4) |
| 0x0860E1D6, 0x0860E1D7, 0x0860E1D8, 0x0860E1DC, 0x0860E1E0, 0x0860E1E4, 0x0860E1E8, 0x0860E200, 0x0860E220, 0x0860E230, 0x0860E240, 0x0860E2A8.. | **ACCEPTED** |

### A.4 Boundary details

* **"first at X"** = lowest changed address that is a code byte in the compiled map (for multi-byte patches the first changed range that overlaps code). It is deterministic per address, independent of the patch format or which bytes.
* The code map is the recompiler's: it marks compiled **instruction bytes**. Most literal-pool words are data, **except** where the recompiler's linear decode ran through them: literal-pool words at 0x080314A4, 0x080314AC, 0x080314B4, 0x080314B8, 0x081538B8, 0x081538C8 and the data at 0x0860E100..0x0860E1D5 are **flagged code**; neighbouring words are data. An instruction-run / jump-table mis-decode was not decoded further; treat these addresses as opaque.
* **0x0860E100..0x0860E1D5 is flagged code (214 bytes)**: the screen-15 group lists 0x0860E130..0x0860E1D3 (and the 0x0860E1D4..D5 bytes of group 0's first pointer) cannot be patched. From 0x0860E1D6 on everything is data: group0 p2 0x0860E1D8, group0 count 0x0860E1DC, group1..7 entries 0x0860E1E0..0x0860E234, grid lists 0x0860E234..0x0860E2A8 and grid table 0x0860E2A8.. are all patchable.
* **In-game effect of literal retargeting is proven** (combo test): `GBARECOMP_INPUT_REPLAY=r8.replay` (from boot, kol_test's r8 replay; reaches the battle at frames 23000–29000), `--frames 26300`, mod = BPS retargeting the 23+7 obj/bg palette literal pools to appended palettes at 0x08800000/0x08800020 (16×0x001F red, 16×0x03E0 green) + name-table entry0→0x08800040. Result `combo_26300.png` vs `base_26300.png`: 1103 px differ, all in bbox (115,0,256,146); many sprite pixels become (255,0,0)/(0,255,0). So compiled code reads the **patched literal words via the bus** (the exe contains the literal *addresses* 0x08130E98 etc. as x86-64 `mov ecx,0x08130E98; call` — bus reads, not baked constants), and appended ROM data at 0x08800000 is visible to the guest.
* Name-table entry 0 is `None` (0d 28 27 1e ff), not "Alphonse"; kNamePtrs is the class/item/talent name pool — HUD unit names are not from it (a name-table patch is invisible on the HUD; it matters for class/shop/ARMS screens).
* **Savestates cannot be loaded on a patched ROM**: `--load-state` fails with `snapshot: ROM SHA-1 mismatch (state was saved against a different ROM)` (the state records the ROM SHA-1). In-game mod tests must run from boot with a replay (or use real saves). Play's `q_*.replay` are state-relative; `r8.replay` is boot-relative.

### A.5 `lit_accept.json` — why 19 of 316 literal pools refused

`lit_accept.json` (scratch, generated from the same probe) lists 297 accepted and 19 refused pool words:
`0x080314B8` (obj pal), `0x0803173C`+`0x08031740` (name table + talent table, one function), `0x08031A18`+`0x08031A1C`, `0x080351E0`+`0x080351E4`, `0x08061EDC` (talent), `0x08081468`+`0x0808146C`, `0x08090704`, `0x08097C00`, `0x081327FC`, `0x08132994`, `0x08132B30`, `0x08132CCC`+`0x08132CD0`, `0x081538B8`+`0x081538C8` (bg/obj pal). My probe also refused `0x080314B4` (neighbour of 0x080314B8).
All 19 sit **inside a decoded instruction run** (pairs of adjacent words right after a `bl`/branch, or the two words of a function whose decode falls through into its pool). They are flagged code in the compile-time map; the refusal message names the lowest such byte. Deterministic per address. Consequence: to retarget a table whose one pool is refused, use **another accepted pool for the same table** (the name table is referenced from 18+ pools, only 5 refused; the talent table from many; obj/bg palettes from 23/7 pools), or relocate and repoint through an accepted pool. No table in the class/item/shop/help plan depends on a refused pool.

### A.6 Full new-content combo validation (`combo_full2.ips`, 1675 B, 66 records, 582 bytes changed)

**Correction (raised by classgrid):** an earlier `combo_full.ips` wrote the class rows at 0x08615350/3A8/400/458 — **wrong** (0x08615228+0x58*id for 60–63 is 0x086166C8/720/778/7D0; 0x08615350 is class 3's sparse +0x20 region). Those bytes were still class-table data so the validator accepted them, but they would have corrupted Ninja/Archer/Wizard. Rebuilt as `combo_full2.ips` with corrected rows; accepted:
`desktop: mod ...\vrun/mod/combo_full2.ips: IPS patch, 582 bytes changed, no code touched`
`[gbarecomp:runtime] rom_patched combo_full2.ips: IPS patch, 582 bytes changed, no code touched; sha1=a28e4e6422d053de8181d68e80c92001d246821b`

Contents (address set = the proposed data-only plan; record contents = the corrected plan's fields, class template preserved):
* class rows 60–63 at **0x086166C8, 0x08616720, 0x08616778, 0x086167D0** (existing template row, then: nid → clean free nid; +0x0A race = 1 human; +0x10 art id = 0x01 Soldier (0x14=20 is Priest(f)); +0x18 flags = 0x0007; +0x1C..+0x25 = Soldier's bytes `00 01 00 00 00 00 00 00 01 00`; +0x30 help = 696+k; keep +0x0B=0x2B, +0x16/17=07/07, +0x2C..+0x2F=04 32 00 02, +0x42=0x3C);
* grid tab0: relocated p1/p2/sl lists at 0x087D7100/0x087D7120/0x087D7140 (14→16, 14→16, 10→14 entries adding 60–63), table 0x0860E2A8/AC/B0/B4 updated;
* item rows 192–199 at 0x08618A60..0x08618B80 ({nid, price 0x0190, help 700+k, kind 0x0B, cat 0x05});
* T1 relocated to 0x087D7200 (39 recs copy + 8 new `{group 0, item 192..199}` after index 38 + terminator), 8-list at 0x087D7300 (old 8 + 192..199 + FF), T2 copy at 0x087D7340; 12 literal words retargeted: 0x08130E98, 0x08131284, 0x081316D0, 0x081317D8, 0x08131854 (T1), 0x081316CC, 0x08131850 (T2), 0x08130F64, 0x08131294, 0x081313C4 (8-list);
* 9 clean names + pointers (345, 354, 424, 469, 295, 329, 353, 366, 427; 3 of them reused for items 197–199) to strings at 0x087D7000; encoding A–Z=0x00..0x19, a–z=0x1A..0x33, 0xFF end;
* new help ids 696–707 at bank2 slack 0x0875C8E0 ("21 00" + "New"/"Item" + FF), sentinel u16 0x087598DC = 0x3174.
No refused address is touched (not 0x0860E100..0x0860E1D5, not 0x080314B4/B8, not 0x081538B8/C8, not 0x08044290). 12 distinct names need the pointer-table relocation (recomp) or 3 reuses.

---

## B. Recomp source sites that assume counts/bounds

All lines in the stock recomp's source, `src/` (not part of this repository). Recompiled from `generated/` (gbarecomp); a rebuilt recomp can change any of these.

### B.1 `kol_unit_data.cpp`

| Site | Assumption | Effect with new ids | Minimal change |
|---|---|---|---|
| :55-58 `kClassTable=usa(0x08615228)`, `kClassStride=88`, `kItemTable=usa(0x08616F60)`, `kItemStride=36`, `kTalentTable=usa(0x0861A8F0)`, `kTalentStride=64`, `kNamePtrs=usa(0x08623678)`, `kNameCount=489` | constants | 85+ class reads item table; `item_at` only ≤0xC7; talents 0..126 | if ROM tables are relocated/extended: update constants + counts; names: raise `kNameCount`/relocate with the pointer table |
| :127-132 `resolve_class` (reads `rec+0x09` base; no bound; `cls < kClassCount`? — it indexes unconditionally) | none (good) | works for 60–63 and for grown table once constant moved | none for 60–63; for 85+ keep table contiguous / relocate |
| :389 `read_name`: `if (name_id >= kNameCount) return;` | 489 names | free nids worth 489+ unreachable even if the table were extended | raise with the table; free nids 345/354/424/469/295/329/353/366/427 are within 489 and work today |
| :442-443, :462-481 `item_at`: ROM if `id <= kMaxRomItem` (0xC7), else made items at EWRAM `kMadeItems=0x02000D30` (side0) / `kMadeItemsOther=0x02001C60` (side1), stride 28 | 0..0xC7 ROM; 0xC8+ are made-item RAM rows | 192..199 read ROM rows 0x08618A60.. (work once the JP text is replaced); **200+ never read a ROM row** — the accessor bound `cmp #0xC7` is a code immediate | for >199: patch accessor (code mod + compiled in) and grow the table (relocate to free space; item table 192×36=6912 B; row 200 = 0x08618B80). Recomp `kMaxRomItem` must match |
| :514-516 `item_name` (via `item_at`), price/kind/category readers (:520-560) | via `item_at` | fine for 192..199 | none |
| :830-853 help banks: `kHelpBank=0x0874B6DC`, `kHelpBank2=0x0875976C`, `help_bank()/help_bank2()` via words 0x0802B260/0x0802B2C0 | 2 banks; ids 0..695 | ids 696+ → `help_text_at(bank2, h-0x200)` works provided the game bank accepts the new offset (see C.4) | none in recomp for 696+ (no count check in `help_text`; `help_text_at` has only a `rom_ok` guard :1424) |
| :1292-1294 `help_text`: h ≤ 0x1FF → bank1[h]; else bank2[h-0x200] | id split at 0x200 | new bank2 ids 696+ map fine | none |
| :440-460 `kMaxRomItem = 0xC7` (cited by items worker at :445) | matches accessor | must equal the code's bound | if code bound raised to N, set here too |
| :2812-2814 `item_category` (accepts ≤0xC7) | same | 192..199 fine | as above |
| :893-896, :964-965, :2248-2263 made-item fields (`kMadeStride=28`, `(id+0x38)&0xFF`) | made items 0xC8+ | unrelated to ROM rows; if the accessor's ROM branch grows to ≥200, made ids move up | adjust `kMadeItems` split together with code |
| `resolve_class` callers and class-name calls (242-260 name table is recompiled help names, not ROM) | — | fine | — |

### B.2 `kol_sheet.cpp`

* :48 `kMaxRomItem=0xC7`; :332-333 `item_icon`/`item_picture` allow `pic <= kMaxRomItem`; icons 192..199 exist as distinct non-empty art at `0x087243A8 + pic*128` (items worker). 192..199 display without change. 200+ need icon art added (ROM) and the bound raised with the code.
* :991-1010 shop/status calls `item_name/price/category` via the accessor → fine for 192..199.
* No class-count assumption in the sheet (all via `class_at`/resolve_class); 60..63 display as soon as records have names/art (art id `+0x10` = 60..63 → blank/placeholder tiles until new class art is added; needs recomp/ROM graphics work; for data-only, copy an existing art class id, e.g. 0x01 Soldier (0x14 = 20 = Priest(f)), to get visible sprites).

### B.3 `kol_shop*.cpp`, `kol_unit_list.cpp`, `kol_menu.cpp`, `kol_actions.cpp`

* `kol_shop_buy.cpp:73` `item_category(id)==2` (weapon) and the rest of the shop read via accessor; item ids 192–199 fine; T1/T2/8-list are data (see C.3). No hardcoded item count found in the shop grep.
* `kol_unit_list.cpp:232/307` / `kol_menu.cpp` `kHelps`/`kHelp` — unit-list rows come from the game's unit records; class ids are read via table, no 0..84 loop found in the greps (the only 0x55/0x54 hits were column/offset constants, not counts).
* `kol_menu.cpp:3422-3434` `kHelp[kZoneButtons]` = recomp UI help texts with fixed ids (not ROM-count dependent).
* No recomp iteration `for c in 0..84` or `for item in 0..191` exists in these greps; the recomp is id-driven. **The only true hard limits are the game's own instruction immediates** (item accessor 0xC7; class picture-layer switch >0x3F; the screen-15/grid structures) plus the single-table layout.
* **Game-side bounds a mod must patch (code → refused in data-only, needs rebuilt recomp + compiled code mod):**
  * item accessor `cmp r0,#0xC7 / bhi` @0x081437BA/BC and `cmp r2,#0xC7 / bhi` @0x08143B26/28 — ROM item ids >199 unreachable without patching these two compares (instruction bytes → refused).
  * class picture-layer call 0x08143530: ids >0x3F except 0x42..0x4C hit an infinite loop at 0x081435A8 → **new class ids must stay ≤0x3F** (60–63 fit); 85+ would loop/crash. (Patching 0x08143530 → code.)
  * screen-15 list builder 0x0804340C and grid builder 0x08044284: tables/lists are data (except the code-flagged list bytes), no id bound; builder outputs ≤54/≤32 entries.
  * help lookup: unknown game-side count check beyond bank2 sentinel; test new ids before relying on them.

---

## C. Free-space inventory (data-only additions)

Addresses are ROM addresses; file offsets = addr − 0x08600000.

### C.1 Class table `0x08615228..0x08616F60` (85 × 88 = 7480 B; full)

* Records 0..84. **Rows 60–63 are NOT empty**: base 0x08615228+0x58*id = **0x086166C8, 0x08616720, 0x08616778, 0x086167D0**. Template row 60 (0x58 B): `00 00 00 00 00 00 00 00 00 00 02 2b 00 01 00 00 3c 00 00 00 00 00 07 07 83 00 ...` = nid 0 ("None"), +0x0A race 2, +0x0B own 0x2B, +0x0C=0, +0x0D=1, +0x10 art id 60 (61/62/63 for the others), +0x16/17=07/07, +0x18 flags 0x0083 (bit 0x04 NOT set), +0x24..+0x2F = 01 00 00 ff ff ff 01 00 04 32 00 02, +0x30 help 0x35=53, +0x42=0x3C, tail `6e×6 1e 4b 34`. They are repurposable **in place** (nid/race/art/flags/help/requirement bytes); everything after +0x20 in each is spare. Ids 85+ would write into the item table → no build room; needs relocation of the whole table + retargeting its 17 literal pools (0x080332D8…0x0813FA58) + recomp constant.
* **WARNING:** 0x08615350/3A8/400/458 are class 3–6's sparse +0x20.. region — writing 88-byte records there corrupts Ninja/Archer/Wizard and leaves 60–63 as "None".
* Records with real data: 0–59, 64–84. Class 84 raw (for reference): `cf 01 18 00 21 12 60 02`; class 59 nid 467.
* Fields to change for 60–63: nid → clean free nid (name string); +0x0A race = 1 (human); +0x10 art id = 0x01 Soldier (0x14 = 20 = Priest(f)); +0x18 flags = 0x0007 (bit 0x04 mandatory for 0x0813B188); +0x1C..+0x25 = Soldier's `00 01 00 00 00 00 00 00 01 00`; +0x30 help = new help id. Keep the template's other bytes (0x0B own class 0x2B, +0x16/17, +0x2C..2F, +0x42). Full field map in classgrid/REPORT.md.

### C.2 Item table `0x08616F60..0x08618A60` (192 × 36 = 6912 B; full)

* Rows 0..191 live; row 191 = nid 408, price 2200, help 374, kind 11, cat 05, 00.
* Rows **192..199** (8 rows × 36 = 288 B = `0x08618A60..0x08618B80`) currently read **JP name text** (JP name-record head; row192 nid 371 etc.). Reusing them overwrites JP name records 0..17 (489 × 16-byte u16 records at 0x08618A60..0x0861A8F0; 0x08618A60: `73 01 19 00 00…`, 0x08618AFA: `6c 00 86 00 9b 00 92 00 04 00`). No u32 literal refs and no code scan hits → safe for a data-only USA mod if JP text is not needed; the JP game would lose those names.
* Icons 192..199: distinct art exists (0x087243A8 + pic*128 per items worker).
* `T1` (recruitment/shop table) `0x086224E4..0x08622580` (39 records `{u8 group, u8 item, u16 0}` + terminator `ff ff 00 00`), immediately followed by:
  * 8-item list `0x08622584..0x0862258C` = `5a 6e 79 85 a1 a2 b2 ff` (gated by `[[0x02029C50]+0x2080]` in 1..2),
  * `T2` `0x0862258C..0x08622614` (34 records ×4 B + terminator; magic shop table indexed with T1 at the same idx 0..33),
  * 8-byte table `0x08622618`.
  No slack: growing any needs relocation in free space + retargeting its literal words. **All relocatable words were accepted as data**: T1 at 0x08130E98, 0x08131284, 0x081316D0, 0x081317D8, 0x08131854; T2 at 0x081316CC, 0x08131850; 8-list at 0x08130F64, 0x08131294, 0x081313C4 (the `lit2.ips` test: 23 bytes, accepted, `no code touched`). Append new T1 records **after index 38** to preserve T1/T2 index pairing; a new T1 record is `{group 0, item 192+}` and item byte is unbounded (only ≤0xC7 reads the table).

### C.3 Name strings / name table

* Pool `0x08622A18..0x08623678`; pointer table `0x08623678..0x08623E1C` (489 u32). Strings are 0xFF-terminated inside the pool; 0x08622A18 = `0d 28 27 1e ff` ("None"), nid 1 `0f 2e 27 1c 21 ff`, …; **no two nids share an address** (so no dead-copy entries).
* nids used by classes 0..84 (0..467), items 0..191, talents 0..126: 361 ids referenced. Unused in those three tables: 128 ids. Code scan (Thumb LDR pools/immediates) found none used as hardcoded ids; a table-region u16 scan leaves **clean** unused nids: **345, 354, 424, 469** (strip placeholders 0x81 xx), **295, 329, 353, 366, 427** (words: 295 "Dhi", 329 "Tk", 353 "Snapdragn"-like), 366 "Use". 366 is probably a command label; 353 is an unused name-like string. **NOT clean**: 419 (referenced at 0x0860F06E), 476/477/479 (referenced at 0x0860E3B8/0x0860E3C4/0x0860E3A0 — tables at 0x0860E360 / 0x0860F060 hold many nids 417..488).
* Plan: 12 needed names (4 classes + 8 items) > 9 clean slots. Options: (a) repooint only slots referenced by *new* records and reuse other unused nids that are clean per-scan (only 9 verified) → data-only supports 4 classes + 5 items with new names, or 8 items with 3 names reused; (b) put new strings beyond the pool and extend the pointer table — pointer table is full to 0x08623E1C; relocating it requires retargeting its ~18 literal-pool words (all accepted in earlier batch: 0x08018384/0x080183B0/0x0801840E/0x0802B1E8/0x0802B1F4/0x0802B794/0x0802B906/0x0802B9F8/0x080316C6/0x080318BA/0x0803199E/0x080324A2/0x0803318A/0x08130840/0x08134B4E/0x08134CBE …) and raising `kNameCount` in a rebuilt recomp; or (c) overwrite dead/long strings in place (e.g. re-point a clean free nid to 0x087D7000 with a new 0xFF-terminated string, no table relocation) for the 9 clean nids, plus relocate the pointer table for more. The pool itself has ~no slack (489 ptrs; last string ends near 0x08623678).
* **kNameCount 489** in the recomp means new *ids* need a rebuilt recomp only if you extend the table; repointing existing clean nids to appended strings works in 1.5.0. Note also the class screen may show names from help/strings elsewhere; verify with classgrid.

### C.4 Help banks (verified layout)

* **Bank1** base `0x0874B6DC`, referenced from word `0x0802B260` (and only that word; 0x0802E338 is not a pointer). `u16` offsets, index = help id 0..511, sentinel `0xFFFF` at index 512 (`0x0874BADC`). First offset 0x402, last 0xE050 (id 511 at 0x0875972C, 64 bytes → ends exactly at bank2 base 0x0875976C). u16 offsets can only reach 0x0874B6DC+0xFFFF = 0x0875B6DB (inside bank2's text) — **bank1 entries cannot be placed in the 0x0875C8DE slack**.
* **Bank2** base `0x0875976C`, referenced from word `0x0802B2C0`; `u16` offsets, index 0..183 = help ids 512..695; sentinel `0xFFFF` at index 184 (`0x087598DC`); first offset 0x172, last 0x3146 (id 695 at 0x0875C8B2, 44 bytes → ends 0x0875C8DE). **Slack 0x0875C8DE..0x0875D99A** (NAVI bank base) = `0x10BC` = 4284 bytes, zero from 0x0875C8E0, zero literal refs → safe for new help entries. Bank2 offsets reach 0x0875D99A (offset 0x422E < 0xFFFF).
* NAVI bank 0x0875D99A; recomp menu strings `kHelps` 0x0875F4B6 etc. — leave alone.
* Entry format: 2 header bytes (`21 00` normal; `11 00` dummy) + text codes + `0xFF`. Dummy entries (`11 00 1d 2e 26 26 32 8d 8a ff`, "dummy…") at bank1 ids **0, 230, 238, 246, 254, 291–296, 384–399** and bank2 **588** (idx 76 at 0x0875AAE6). Lead's "free help ids 227–362, 364, 366, 368, 370, 375–378, 383–484, 496–512" is incorrect: those ids mostly have real text (emblem helps 329–362, class helps 364/366/368/370, equipment hints 376–378, emblems 383, stat/terrain/place help 400–511, 512–695 place/tile terms). True free/dummy: the list above; id 696 invalid (sentinel).
* Two usable data-only routes for new class/item help:
  * **(A) new bank2 ids 696+**: write sentinel at 0x087598DC = new offset (e.g. 0x3174 for 0x0875C8E0) and append entries at 0x0875C8E0.. up to 0x0875D99A (4284 B; ~40+ entries). Recomp `help_text` maps h≥0x200 → bank2[h-0x200]; game-side count check unverified → test in game (probably none: it reads the u16 table then the text; if it checks h<count it would need a compiled constant).
  * **(B) known-valid dummy ids 384–391**: the 16 dummies 384–399 form a contiguous 160-byte run 0x08756832..0x087568D2 (10 bytes each). Rewrite the u16 offsets for ids 384..391 (table at 0x0874B6DC+2*id = 0x0874B9DC) to point at custom entries inside that run (up to ~17–18 B each for 8 ids; header `21 00` + text + `FF`). No growth, already-valid ids; text strings from 383/400 style. Mix: use 384–388 (or 384–391) for class 60–63 + 2 items; use bank2 696+ for the rest if verified.
* Strip table `0x0860D088` (8 refs; data, accepted) is unrelated to help; 0x0860CB14 is **not** a help table: it lies inside an all-`0xFF` padding run **0x0860BFEE..0x0860CFEC** (~4094 B, zero refs; only 0x0860CFEC and onward are real tables referenced from 0x08013744/0x080137F4/0x0860D014…) — usable as free-ish space if a smaller hole is wanted.

### C.5 Appended space (clean, in-ROM)

* **ROM tail `0x087D6A2E..0x08800000` = 169,426 bytes**, all zero (last nonzero byte 0x087D6A2D), no refs, inside the 8 MB image. Use e.g. `0x087D7000` (aligned) for relocated lists, new strings, new helps, new T1/T2/8-list copies. 0x08800000+ also worked (palette/name test), but grows the file; the runtime accepts a grown ROM (`patched 16 MB` etc.), still prefer in-ROM tail for a clean BPS/IPS.
* Other zero runs (less useful, between data): 0x0872B71A..0x0872D1FC (6.8 KB), 0x087D3A50..0x087D5270 (6.2 KB). Don't use without verifying refs.
* 0x0860E100..0x0860E1D5 (code-flagged data, 214 B) — off limits for data-only.

---

## D. Plan: what 1.5.0 (data-only) can do vs what needs a rebuilt recomp

> **Superseded for the final build:** this plan was written before the build (it still assumes the
> second help bank's 696–704 ids). The finished rev7 uses the **26 spare help ids of bank1**
> (384–395 used, relocated to `0x087E0000`), names 489–491 through the relocated character-name
> pool at `0x087F0000`, and item slots 192–199; see `REV7.md` and `BUILD.md` for the final layout.

### D.1 Achievable in the 1.5.0 release exe via a single data-only patch (IPS/BPS; `.ips` simplest)

Deliverable: one `mod\<name>.ips` (or `--rom-patch`) dropped into `<data-dir>\mod\`; no code bytes. It plays as-is.

1. **4 new classes, ids 60–63** — existing template rows at **0x086166C8** (60), **0x08616720** (61), **0x08616778** (62), **0x086167D0** (63); 0x58 bytes each; do NOT write at 0x08615350/3A8/400/458 (that is class 3–6 +0x20 spare):
   * Edit each template row (keep the rest as found): nid `+0x00` → clean free nid with appended string; flags `+0x18` = 0x0007 (bit 0x04 mandatory for 0x0813B188); race `+0x0A` = 1 (human); `+0x10` art id = 0x01 (Soldier; existing class id; 0x14 = Priest(f)) so the class grid shows a real sprite; `+0x1C..+0x25` = Soldier's `00 01 00 00 00 00 00 00 01 00`; `+0x30` help id (new help, see 4). Keep `+0x0B` 0x2B, `+0x0D` 1, `+0x16/17` 07/07, `+0x2C..+0x2F` 04 32 00 02, `+0x42` 0x3C.
   * Class names: name pool strings appended in the tail (0x087D7000+); point free nids at them; or new name records only if accepted (not tested).
   * Make them selectable in the class grid: grid table 0x0860E2A8 (3 tabs × {p1,p2,sl,count}); relocate the affected list(s) to the tail with 60–63 added and update count (`0x0860E2B4` tab0 etc.) and pointers — all data (accepted; `g1/h1` test). Alternative: reuse safe id ≤0x3F.
   * Class screen 15: grid is the main route; screen-15 lists 0x0860E130.. are **blocked (code)**, so screen 15 shows only existing groups; if screen-15 presence is required, relocate a group's p1/p2 list to the tail (g1..g7 pointers accepted) and add the new class there; group0 p1 cannot be repointed.
   * Prerequisite: classgrid's requirement table (`0x0813B188` flags &4; `+0x1C..+0x25`) must be honored or the new class shows but cannot be used/changed — fill records accordingly.
2. **8 new items, ids 192–199** (rows 0x08618A60..0x08618B80):
   * Fill each 36-byte row `{nid, price, help, kind, cat, 0}` + remaining bytes as the game expects (row191 pattern: nid u16, price u16, help u16, kind u8, cat u8, 0); pick `kind/cat` from existing items (weapon/armor/consumable etc.); nid → free name nid with appended name; help → new help id (or dummy 384–391 text).
   * **Overwrites JP name records 0–17** at 0x08618A60..0x08618B80 (unreferenced in USA); accept the loss in JP text. Icons 192–199 already exist (0x087243A8 + pic*128).
   * Make them buyable: append T1 records (group 0 → in shop from start; group ≤ byte[0x020013BC]) **after index 38** before the terminator; grow T1 requires relocation: copy T1+8-list+T2 to tail (0x087D8000), append records after index 38, update terminator/8-list/T2 as needed, retarget the 12 literal words (0x08130E98, 0x08130F64, 0x08131284, 0x08131294, 0x081316CC, 0x081316D0, 0x081317D8, 0x08131850, 0x08131854, 0x08131C4? — exact accepted list in §A.3 / items worker's list: T1 5 words, T2 2, 8-list 3). Index pairing T1↔T2: keep 0..33 aligned; append after 38.
   * Optionally grow the 8-item list (gated list 0x08622584) similarly if needed.
3. **New names** (up to 9 clean nids): append `0xFF`-terminated strings at 0x087D7000+; write u32 pointer at 0x08623678 + 4*nid. Clean nids: 345, 354, 424, 469, 295, 329, 353, 366, 427. (Avoid 419/476/477/479.) If more names are needed: move the whole pointer table to the tail + extend (needs recomp `kNameCount`); or reuse names.
4. **New help text**: either (A) bank2 new ids 696+ — rewrite sentinel 0x087598DC to 0x3174 (0x0875C8E0) and append `21 00`+text+`FF` entries up to 0x0875D99A; or (B) the safe known-valid dummy ids 384–391: rewrite the 8 offsets at 0x0874B9DC+2*id and place entries in the 160-byte run 0x08756832..0x087568D2. For item/class help use whichever the help card was shown to read; test in game (open the help card / check `help_text_for`).
5. **Everything else data**: appended palettes/strings/relocated lists go in 0x087D7000..; do not touch instruction bytes or the code-flagged 0x0860E100..0x0860E1D5 / 0x080314A4..B8 / 0x081538B8,C8; check each retarget word with a probe first.

Validation: build the patch, drop in `<data-dir>\mod\`, run headless `--frames 5`; the log must say `no code touched`; a code byte shows the refusal message of §A.1. Verify in game from boot via a replay (savestates refuse patched ROMs): class grid/sheet (names, new items), shop (T1 new records), help card.

### D.2 Needs a rebuilt recomp (+ compiled-in code mod; not possible with the 1.5.0 exe alone)

* **Item ids ≥ 200**: the two accessor bounds (`cmp #0xC7` @0x081437BA/BC and @0x08143B26/28) are instruction bytes → change to e.g. 0xDF and compile in; relocate the item table (or extend 192→N rows; table is 6912 B full, rows 200+ overlap JP tail 0x08618B80..0x0861A8F0 which can hold 4 more item rows per 144 B — actually 0x0861A8F0 is talent table so only 0x1D70=7520 B = 208 rows max until 0x0861A8F0; but talent table follows: 0x0861A8F0..0x08622A18? talent 127×64=8128 B → ends 0x0861C8B0; lots of data after → easier relocate item table to tail). Update recomp `kItemTable`, `kMaxRomItem` (`kol_unit_data.cpp:445`), item bounds; icon art for new ids; T1/T2/8-list relocation as above.
* **Class ids ≥ 85**: class table relocation + 17 literal-word retargets; but the picture-layer switch (`id > 0x3F` except 0x42..0x4C → infinite loop at 0x081435A8) and the requirement/class logic may have other hardcoded switches; needs code patch + compiled-in; recomp `kClassTable` constants updated. `kNameCount` extended with the name table relocated.
* **Real new art for classes 60–63** (class-grid "art class id" `+0x10`, sprites, sheet palette/obj palette data 0x0861E288/0x0861DF68): base ROM has no art for 4 new classes → data-only can only borrow an existing art class; genuinely new class sprites need new graphics (recomp side / ROM art work in free tail + palette changes, or leave data-only placeholders).
* **New icons** for item ids beyond 199.
* **Screen-15 lists** (0x0860E130..0x0860E1D5) in-place edits: code-flagged; to add to existing groups in place, a rebuilt recomp would need the validator's code map corrected/relaxed or the list bytes moved (relocation of group pointers works data-only for g1–g7, so this is not a hard blocker).
* **Compiled-in translations/patches**: a mod that changes code only plays if compiled in (like Vietnamese/pt-br/CHS); a rebuilt recomp is required to ship new classes/items with any code changes as a single self-contained mod.

### D.3 Deliverable for the user (additive NEW classes/items, not replacements)

* 1.5.0 data-only: a single `.ips`/`.bps` mod adding **4 new classes (ids 60–63)** and **8 new items (192–199)** with new names (9 clean nids + reuse), new help texts (bank2 696+ or dummy 384–391), shop entries (T1 records after index 38), class-grid registration, custom palettes/stats — all validated `no code touched`. Limits: names ≤9 clean nids (or pointer-table relocation + recomp), help ids need in-game test for 696+, class art borrowed, item icons only 192–199, T1/T2 growth via relocation.
* Rebuilt recomp (source edits listed in B/D.2): lift item bound to allow ≥200 and class bound/art for ≥85, relocate tables, extend name/help counts, add real icon/sprite art; code region edits compiled in.

---

## E. Answers sent to peers

* **classgrid**: grid table 0x0860E2A8 + lists 0x0860E234.. and counts are **data** (accepted: g1/g4/h1/h3); only the table-pointer literal 0x08044290 and the screen-15 list bytes 0x0860E130..0x0860E1D5 are code-refused; group0 p1 at 0x0860E1D4 has 2 code bytes → blocked, g1..g7 pointers accepted. So: grid additions = relocate lists + pointers + count; screen-15 additions = relocate a group's list (g1..g7) or skip screen 15. Class 60–63 are existing template rows at 0x086166C8/720/778/7D0 (0x08615350 etc. is class 3–6 +0x20 — wrong; corrected in A.6, C.1, D.1); edit nid/race/art/flags/help in place: race 1, art 0x01 (Soldier; 0x14=Priest(f)), flags 0x0007, +0x1C..+0x25 = Soldier's `00 01 00 00 00 00 00 00 01 00`, +0x30 help.
* **items**: T1/T2/8-list literals **accepted** (lit2.ips 23 bytes `no code touched`; T1 5 words, T2 2, 8-list 3); item rows 192–199 accepted and readable; accessor bound 0xC7 is a code immediate (needs recomp); item icons 192–199 exist; new help: bank2 696+ (sentinel 0x087598DC, slack 0x0875C8DE..0x0875D99A, 4284 B) or known-valid dummy ids 384–391 in 0x08756832..0x087568D2; names: don't use 419/476/477/479 (referenced in tables 0x0860F060/0x0860E360); clean nids 345, 354, 424, 469 (+295, 329, 353, 366, 427); 12 names > 9 clean nids → allocate 4 class names + 5 item names and reuse 3 names or relocate the pointer table (requires recomp kNameCount).
* **lead**: see above; the 0x0860CB14 "512 u16 offsets" is actually part of the 0xFF padding 0x0860BFEE..0x0860CFEC; real help banks verified as bank1 0x0874B6DC (512 ids) and bank2 0x0875976C (184 ids, sentinel 0x087598DC, slack 4284 B); free help ids are only the dummy entries (bank1 0,230,238,246,254,291–296,384–399; bank2 588), not 227–362 etc.

## F. Files / scripts in scratch

* `run\` — test data dir (ROM copy, `mod\`, `mod_refused\`, `logs\last_run.log`).
* `vrun\` — probes dir (same).
* `ips.py`/`bps.py` — patch builders; `probe.py` — single-byte/range probe helper; `run.py` — headless runner; `combo.bps`, `base_26300.png`, `combo_26300.png` — in-game literal-retarget proof.
* `base\` — pristine ROM copy.
* Full raw logs of every probe remain in `vrun\logs\`, `run\logs\` at time of writing (rotated: keep copies if needed).

## 9. FINAL BUILD — final.ips (history: REV4/REV5; **CURRENT = REV6, §15**)

- CURRENT (REV6, lead m01051): `final.ips` (60948 B, sha1 `f32769d85c41e7c00f023b58af80794f70bbaeac`) / `final.bps` (62312 B, sha1 `58e149572296bebbc071eb22028318f77cbac27b`); patched ROM sha1 `098968c2500e34346bc7a0473491c06d24b483b8`; 58982 changed bytes, 1342 differing ranges. REV5 (m00965): `e1c5cf74…`/`5079680b…`; REV4 final (m00927): `16b286c9…`/`8ebd5c65…`. Earlier: REV1 `7fc94cd7…`/`4eb84c2c…`; REV2 `3d71481a…`/`af257152…` (art triple fix, §11); REV3 `ff7e40d4…`/`43de7f77…` (class 62 gate fix, §12); REV4-interim `8ca36b96…`/`e0cd6724…` (9-byte tags restore, superseded); REV4 final `16b286c9…`/`8ebd5c65…` = class 62 Soldier body + game-box help encoding (§13). The final artifacts are the ones in this folder. Details: BUILD.md; range list: final_report.txt.
- Validator (REV6): `desktop: mod .../mod/final.ips: IPS patch, 58982 bytes changed, no code touched`; `rom_patched final.ips: ... sha1=098968c2500e34346bc7a0473491c06d24b483b8`; rc=0. BPS re-run: `BPS patch, 58982 bytes changed, no code touched`, `rom_patched final.bps: ... sha1=098968c2500e34346bc7a0473491c06d24b483b8`; rc=0. (REV5: `58908 bytes changed`, ROM sha1 `5079680b…`; REV4: `58908 bytes changed`, ROM sha1 `8ebd5c65…`.)
- Boot: frames=200 with clean totkol.gba + mod/final.ips → rc=0, `final_pc=0x080008b6`, `unmapped=0`, `ppu_frames=200`; boot_final.png = ATLUS logo (sha1 `d9bebed5…`). 1200 frames: base (no mod) and patched both rc=0, `FULLY_STATIC`; base and `rev4_1200.png` byte-identical (sha1 `268a6ebeff31b8977178b298ea6fd5dce6f3dc21`) — no boot-time checksum/search reacts to the moved help bank; log has no bank/checksum warning. Direct patched totkol.gba in a data dir: does NOT boot (setup screen, SHA-1 mismatch), a patch file is required. Savestate: a base-ROM state whose header SHA-1 is rewritten to the patched one loads (state9_rev4 → `savestate_loaded ... pc=0x080007b0 frame=25000`, 300 frames, `state_rev4.png` == `state_battle.png`, sha1 `8c3fbf17…`).
- Content per lead FINAL SPEC v3 (history; current T1 = §15 REV6): classes 60-63 (templates 13/11/2/17; +0x08 = 1/1/2/2; art triples 0D/1C/8C, 0B/1A/8A, 0F/1E/8E, 12/21/91 = (a, a+15, a+127) for a=0D/0B/0F/12; gates +0x26..+0x2A = 00 ff ff ff 01 for all four, 62 overriding template 2's zeros; REV4: 62 body restored from Soldier: +0x2B..+0x2F = 00 05 23 01 01, +0x32..+0x41 = 00 00 0A 01 + 12 zeros, +0x4C..+0x57 = 64×7 05 64 37 00 00; stats as v3); grid tab0+tab1 both lists relocated (0x087D7100/0x087D7140, 18 each, counts 18); screen 15 only g7 relocated (0x087D7460/0x087D7480 = [30,31,74,60,61,62,63], count 7); items 192-196 (nids 295/329/353/366/427, prices 4400/3500/2800/3200/3200); T1 +5 records at 0x08622580, terminator 0x08622594; T2 relocated to 0x087D7200 (140 B); 8-list at 0x087D7300; names at 0x087D7000.
- DEVIATION (only one): help ids 384-392, not 696-704. Bank2 slack myth: 0x0875C8DE is the live bank3 table (64 refs), 0x0875D99A bank4 (28 refs); old bank2 reach has no free block; 3 of the 19 bank2 pool words are code-flagged (0x081292E0, 0x08133010, 0x08135728 = shop description, class-list help, roaming help card). All 18 bank1 pool words are accepted → bank1 relocated 0x0874B6DC → 0x087E0000 (table+sentinel+text copied, 9 new entries at 0x087EE090.., old-content blob 0xE090 B, new entries to 0x087EE7FB, full blob 0xE7FB B), dummy ids 384-392 repurposed; all 19 help-display screens read new bank1 for ids ≤0x1FF (including the 3 bad screens via their bank1 words). bank2/3/4 untouched. Text codes verified against bank1/bank2 corpus; ';' absent from the corpus (no code) → Dawnblade's one ';' written as '. ' + capital.
- Not verified by us in-game (no replay reached class/item/help screens within the time available; play's in-game test on rev5 confirmed classes/items/helps exist and the shop list issue that rev6 fixes). Risks: screen-15 allowed[] length, item icon/picture rows, help glyphs, T2/8-list. (Savestates CAN be used: see §11.)

## 10. Sources of truth for the free-space claims (corrections to §C/§E)

- 0x08618A60..0x0861A8F0 is NOT free: 16-byte JP name records (489 × 16 = 0x1E90). Rows 192-199 of the item table map onto its head; only the 5 rows 192-196 are used (and overwritten), 197-199 left as JP text.
- 0x0860CB14 (1024 B all FFFF) sits inside the FFFF padding 0x0860BFEE..0x0860CFEC; true data starts 0x0860CFEC (referenced). Usable as scratch only if no reader walks into it (none seen), but the safe free tail is 0x087D6A2E..0x087FFFFF (169426 B, all zero; last non-zero ROM byte 0x087D6A2D).
- Help bank: bank1 0x0874B6DC (ids 0..511, 513-u16 table with FFFF sentinel at 0x0874BADC, text 0x0874BADE..0x0875976C); bank2 0x0875976C (ids 512..695 = 184 entries, table 0x0875976C..0x087598DE where sentinel FFFF sits at index 184 = 0x087598DC overlapping entry 512's text; text 0x087598DE..0x0875C8DE); bank3 0x0875C8DE (warnings/other; 64 refs); bank4 0x0875D99A (NAVI; 28 refs). 0x0875C8DE..0x0875D99A is NOT slack. Dummy (10-B "dummy") help ids: bank1 0, 230, 238, 246, 254, 291-296, 384-399; bank2 588. New help must go in bank1 dummy ids (384-392 used) or a relocated bank.
- Validator boundary: per-byte instruction-aware. Literal-pool words are data UNLESS the bytes were decoded as instructions; 19/316 table-pointer pool words are code-flagged (list in §E / lit_accept.json); all 18 bank1 words, 16/19 bank2 words, T1/T2/8-list words, grid/name/help table words are data. Instruction bytes, the item accessor bound `cmp r0,#0xC7` (0x081437BA / 0x08143B26), class-grid builder 0x08044284/0x08044290, `cmp r5,#0x1FF` in help readers are code → only a rebuilt recomp can change them.

## 11. Savestates on a patched ROM; boot-time checks; rev2 art fix (answers to lead, 15:25)

1. Art triple (rev2): humans' triple is (a, a+15, a+127). 62 art 15 → `0F 00 / 1E 00 / 8E 00`; 63 art 18 → `12 00 / 21 00 / 91 00`. 60 (0D→1C/8C) and 61 (0B→1A/8A) unchanged. Only class rows carry an art triple; nothing else in the build used a 14/17 palette. Rebuilt final.ips + final.bps, re-validated (58803 bytes, no code touched), boot 200 frames OK; sha1s in §9 and BUILD.md; final_report.txt regenerated; copied to final\.
2. Savestate refusal — it is a ROM-hash check, hard-refused; renaming/moving does NOT help. Test command (patched run, mod/final.ips in `<data-dir>/mod/`):
   `KnightOfLodisRecomp.exe --data-dir run --load-state <absolute path>\state9 --frames 5 --no-window`
   → rc=1. Exact log line (`run\logs\last_run.log`):
   `[gbarecomp:runtime] --load-state "run\state9" failed: snapshot: ROM SHA-1 mismatch (state was saved against a different ROM)`
   A copy under another name (`renamed_state.state`) gives the identical line with its own path. The state file embeds the ROM identity: header = `GBAS` (47 42 41 53) + u32 version 2 + 40-char ASCII ROM SHA-1 at offset 0x8 (`...3835613436333230...` = "85a46320…"), then `CPU0` etc. No patch hash, no path/name dependence. Note: `--load-state` needs an ABSOLUTE path — the exe chdirs to `<data-dir>/logs`, so a relative path fails with `snapshot: cannot open for read`.
   WORKAROUND that works: take a COPY of the state, rewrite the 40 ASCII hex chars at offset 0x8 from the base sha1 `85a46320a31f16f5c6dda27fc094edd078dbe43d` to the patched sha1 `af257152712c55aa1019f884aa33b289ba18c29d` (`state9_rehashed.state`), pass it as an absolute path. Result: rc=0, log `savestate_loaded path="...\state9_rehashed.state" pc=0x080007b0 frame=25000`, `ppu_frames=25300` after 300 frames, `FULLY_STATIC`, battle renders normally (`state_battle.png`). So yes — base-ROM states can be used on the patched ROM by rehashing the state copy; the snapshot is otherwise accepted. (Unknown: whether a state whose RAM holds base-ROM-derived data interacts badly with new rows; base state at frame 25000 loaded and ran fine.) Recomp source for this check (gbarecomp `rom_patch`/state snapshot) is not on this machine; the offset-0x8 hash and the loaded result are empirical.
3. Boot behaviour: no sign of any help-bank/checksum break. 200 frames = ATLUS logo; 1200 frames base vs patched are byte-identical PNGs (`268a6ebe…`); rc=0, `unmapped=0`, `FULLY_STATIC`; the log contains no bank/help/checksum/hash warning (only `hd_audio` info lines).

## 12. REV3 — class 62 gate fix (classgrid's finding, 15:35; superseded by REV4, §13)

- classgrid read the patched ROM: class 62 Berserker had +0x26..+0x2A = `00 00 00 00 00` copied from template 2 (Soldier female placeholder row, which is all zeros). The ORIGINAL class 62 row in the base ROM is a real row: +0x26..+0x2F = `00 ff ff ff 01 00 04 32 00 02`. Predicate 0x0813A378 checks 6–8 test counters byte[unit+0x2C..+0x2E] <= class+0x27/+0x28/+0x29; with 00 00 00 only units whose three counters are all 0 could pick Berserker (any nonzero counter → WARNING). Fix: class 62 +0x26..+0x2A = `00 ff ff ff 01` (4 ROM bytes at 0x0861679F..0x086167A2: 00→ff/ff/ff/01; original class 62 already has these).
- class 62's +0x2B..+0x2F remain template 2's `00 00 00 00 00` (original class 62: `00 04 32 00 02`). No reader flagged by classgrid; if a later predicate uses +0x2B.. it should be set to the original's `00 04 32 00 02` (2-byte change, no relocation). 60/61/63 inherit `00 ff ff ff 01` from templates 13/11/17 (verified: all three +0x26..+0x2A = 00 ff ff ff 01).
- REV3 artifacts: final.ips 60637 B sha1 `ff7e40d47b07f7103b95c7d77f1d415c4ad9b52b`; final.bps sha1 `dc243541264f6899ac110494ff2d3dece1bdb519`; patched ROM sha1 `43de7f77fb5887880a1e6b52eac9cf57370df07f`. Changed bytes 58799 (was 58803: the 4 gate bytes now equal the base ROM's original class 62 bytes); 1298 differing ranges; final_report.txt regenerated.
- Validation: `desktop: mod .../mod/final.ips: IPS patch, 58799 bytes changed, no code touched`; `rom_patched final.ips: IPS patch, 58799 bytes changed, no code touched; sha1=43de7f77fb5887880a1e6b52eac9cf57370df07f`; rc=0.
- Boot: frames=200 rc=0, `final_pc=0x080008b6`, `unmapped=0`, `FULLY_STATIC`, boot_final.png (ATLUS logo). 1200 frames: patched vs base PNG byte-identical (`268a6ebeff31b8977178b298ea6fd5dce6f3dc21`).
- Also noting: classgrid's verification message quoted 63's art as 12/20/90 and 62 as 0F/1E/8E — the current file has 62 `0F 00 / 1E 00 / 8E 00` and 63 `12 00 / 21 00 / 91 00` (both `(a, a+15, a+127)`; 0F/1E/8E = art 15 = Valkyrie's real triple; 12/21/91 = art 18). Docs updated (BUILD.md, REPORT.md).
- Copies placed in this folder; messages sent to lead and classgrid.

## 13. REV4 final (lead m00927, 16:10) — class 62 Soldier body + game-box help encoding

- Lead m00927 superseded the interim 9-byte tags restore (classgrid m00871): (1) class 62's sparse-template body beyond +0x2B restored from real class 1 (Soldier): bytes at row+0x2B..+0x2F (0x086167A3..A7) = `00 05 23 01 01`; row+0x32..+0x41 (0x086167AA..B9) = `00 00 0A 01` + 12 zeros; row+0x4C..+0x57 (0x086167C4..CF) = `64 64 64 64 64 64 64 05 64 37 00 00`; everything else in 62 stays as rev3 (nid 0x01A8, art 0F/1E/8E, +0x26..+0x2A = 00 ff ff ff 01, growth 8C 08 04 01 1C 06 08 02 12 04). (2) Helps 384–392 re-encoded in the game's box format (2 lines/page; line 1 ends 0x88; line 2 ends 0x8E 0x8A; last page ends 0x8D 0x8A; 0xFF; header 21 00; space 0x89; `+` = 0x4B (0x41 is comma); `.`40 `,`41 `:`42 `'`46 `(`47 `)`48 `-`4C `~`4E; A–Z 00–19, a–z 1A–33, 0–9 34–3D; no other codes) with the new page/line texts; old rev3 texts (0x8E between phrases, `+`=0x41, overlong lines) replaced. Re-encoding matches lead's byte lengths exactly: 283, 264, 200, 262, 210, 177, 148, 170, 185; entries at bank1+offsets 0xE090, 0xE1AB, 0xE2B3, 0xE37B, 0xE481, 0xE553, 0xE604, 0xE698, 0xE742; blob 0xE7FB B ends 0x087EE7FB.
- Artifacts: final.ips 60747 B sha1 `16b286c99ebfb8f28189b7fcd2363493f6d4aa01`; final.bps sha1 `df625ca15987c805bcd37716ec9a79e2ab8c8d84`; patched ROM sha1 `8ebd5c651250c329eccad30246afdd129e076d51`; 58908 changed bytes, 1297 ranges; final_report.txt regenerated. Names/T1/T2/grids/items unchanged.
- Validation: `IPS patch, 58908 bytes changed, no code touched`, `rom_patched final.ips: ... sha1=8ebd5c651250c329eccad30246afdd129e076d51`, rc=0; BPS: `BPS patch, 58908 bytes changed, no code touched`, same sha1, rc=0.
- Boot: 200 frames rc=0 (`final_pc=0x080008b6`, unmapped=0, FULLY_STATIC, ATLUS logo); 1200 frames patched PNG byte-identical to base (`268a6ebe…`); rehashed state9 loads on rev4 final (300 frames, `state_rev4.png` == `state_battle.png`, `8c3fbf17…`).
- Verified rows: class 62 = `a8010000ffffffff0200013e000100000f001e008e000707070000010001000000000000000000ffffff010005230101820100000a010000000000000000000000008c0804011c0608021204646464646464640564370000`; help 384 first bytes `21 00 12 29 1e 25 25 1b 25 1a` ("Spellbl..."), ends `...1c 25 1a 2c 2c 40 8d 8a ff`; 385 ends `...1c 25 1a 2c 2c 40 8d 8a ff`; 386 `21 00 01 1e 2b 2c 1e 2b 24 1e` ("Berser..."); 387 `21 00 00 2b 1c 21 26 1a 20 1e` ("Archma..."); 388 `21 00 0e 27 1e 4c 21 1a 27 1d` ("One-ha..."); 389 `21 00 13 30 28 4c 21 1a 27 1d` ("Two-ha..."); 390 `21 00 11 28 1b 1e 89 2c 1e 30` ("Robe sewn"); 391 `21 00 00 89 2b 22 27 20 89 2c` ("A ring s"); 392 `21 00 13 30 28 4c 21 1a 27 1d` ("Two-ha...").
- Docs updated (BUILD.md, REPORT.md), final_report.txt regenerated, copies synced to `final\`; messages sent to lead and classgrid.


## 14. REV5 (lead m00965, 2026-12-28) — classes 62/63 +0x08 02→01 (male tree)

- Play's in-game test on rev3/rev4: the class-change predicate's check 4 blocks `+0x08`=02 classes for every `+0x08`=1 class (Alphonse, class 1, `+0x08`=1), so Berserker (62) and Archmage (63) were unreachable for the main character. REV5 changes ONLY `+0x08` (field 0x03) of class 62 (`0x08616778+0x08` = 0x08616780) and class 63 (`0x086167D0+0x08` = 0x086167D8) from `02` to `01`: row prefixes `a8010000 ffffffff 01 00 01 3e …` and `d5010000 ffffffff 01 00 01 3f …`. Nothing else changed vs REV4 (2 ROM bytes).
- Artifacts: final.ips 60747 B sha1 `e1c5cf7414936d83d1a8f5951777bc91f2a0b730`; final.bps 62147 B sha1 `d9d042b29766de98795d865855b5e43f96d3ce65`; patched ROM sha1 `5079680bec385a46a54afe422a591c4a0860c282`; 58908 changed bytes, 1297 ranges (2 bytes differ in value vs rev4). final_report.txt regenerated.
- Validation (1.5.0 exe, headless): IPS `desktop: mod .../run/mod/final.ips: IPS patch, 58908 bytes changed, no code touched`; `rom_patched final.ips: ... sha1=5079680bec385a46a54afe422a591c4a0860c282`; rc=0. BPS `BPS patch, 58908 bytes changed, no code touched`; `rom_patched final.bps: ... sha1=5079680bec385a46a54afe422a591c4a0860c282`; rc=0.
- Boot: 200 frames rc=0 (`final_pc=0x080008b6`, `unmapped=0`, `FULLY_STATIC`; `boot_final.png` = ATLUS logo); 1200 frames patched PNG byte-identical to stock (`268a6ebeff31b8977178b298ea6fd5dce6f3dc21`, `boot1200_rev5.png`); rehashed state9 (`state9_rev5.state`, header sha1 rewritten to `5079680b…`) loads: `savestate_loaded ... pc=0x080007b0 frame=25000`, 300 frames, `state_rev5.png` == `state_battle.png` (`8c3fbf176036f6f9f3253a85127c8610a470899d`).
- Verified rows from patched ROM: 62 `a8010000ffffffff0100013e000100000f001e008e000707070000010001000000000000000000ffffff010005230101820100000a010000000000000000000000008c0804011c0608021204646464646464640564370000`; 63 `d5010000ffffffff0100013f00010000120021009100070707000807000700004e5a4c000d0400ffffff010004230101830102060a0101000000420100000000000078051407140418071004695f5f5f5f5a5a0564640300`; 60/61 unchanged (`…0100013c…` / `…0100013d…`).
- Docs updated (BUILD.md header/artifacts/history/validation/boot/table/appendix; REPORT.md §9/§14), copies synced to this folder; lead/classgrid/play notified. Play to verify in-game.


## 15. REV6 (lead m01051, 2026-12-28 16:00) — T1 relocated: the new items show in the shop

- Finding (lead's tests, base state wm6e.state9 + full shop route): the shop's buy list reads T1 (0x086224E4)
  **contiguously from the start** — group-0 records (threshold 0x00) — and stops at the first record whose
  threshold byte exceeds the current shop level (Solea = 0x0a → stops at the 0x0d group). On rev5 the weapons tab
  showed only [Short Sword(1), Sciapplay's Staff(50), Short Bow(71), Tower Shield(82)], helms [124,125], items
  [165,169,175,176], armor [91,112] — only T1 group-0 items; the 5 records appended after the 0x27 group at
  0x08622580 were never reached. Editing group-0 records changed the list; tab switching is UP then LEFT/RIGHT.
- Change: T1 relocated to **0x087D7500** (180 B: 44 records + terminator `FF FF 00 00` at 0x087D75B0, ends
  0x087D75B4). Group 0 = [1,50,71,82,91,112,124,125,165,169,175,176, **192,193,194,195,196**] (17 records; the
  five new items sit inside group 0); groups 0x0d (6), 0x10 (9), 0x19 (5), 0x1f (6), 0x27 (1) unchanged; then
  `FF FF 00 00`. The 5 u32 occurrences of 0x086224E4 in the stock ROM — all literal-pool words — are retargeted to
  0x087D7500: 0x08130E98, 0x08131284, 0x081316D0, 0x081317D8, 0x08131854 (no other occurrences; 0 remain after
  patching). The ldr sites 0x08130E2C/0x08130E4C load the pool word at 0x08130E98 and are untouched (no
  instruction bytes changed); **no pool was refused by the validator**. The old T1 region 0x086224E4..0x08622597
  (old 39 records, 8-list, T2) is now untouched and unreferenced (base bytes remain; the old 8-list/T2 pool words
  were already retargeted in rev5). **This T1 change is what makes the new items show in the shop tabs.**
- Artifacts: final.ips 60948 B sha1 `f32769d85c41e7c00f023b58af80794f70bbaeac`; final.bps 62312 B sha1
  `58e149572296bebbc071eb22028318f77cbac27b`; patched ROM sha1
  `098968c2500e34346bc7a0473491c06d24b483b8`; 58982 changed bytes, 1342 differing ranges (range count inflated
  because zero bytes inside the 180 B T1 blob match the tail zeros; byte count is reliable). final_report.txt
  regenerated.
- Validation (1.5.0 exe, headless): IPS `desktop: mod .../run/mod/final.ips: IPS patch, 58982 bytes changed, no
  code touched`; `rom_patched final.ips: ... sha1=098968c2500e34346bc7a0473491c06d24b483b8`; rc=0. BPS `BPS patch,
  58982 bytes changed, no code touched`; `rom_patched final.bps: ... sha1=098968c2500e34346bc7a0473491c06d24b483b8`;
  rc=0.
- Boot: 200 frames rc=0 (`final_pc=0x080008b6`, `unmapped=0`, `FULLY_STATIC`; `boot_final.png` = ATLUS logo);
  1200 frames patched PNG byte-identical to stock (`268a6ebeff31b8977178b298ea6fd5dce6f3dc21`, `boot1200_rev6.png`);
  rehashed state9 (`state9_rev6.state`, header sha1 rewritten to `098968c2…`) loads: `savestate_loaded ...
  pc=0x080007b0 frame=25000`, 300 frames, `state_rev6.png` == `state_battle.png`
  (`8c3fbf176036f6f9f3253a85127c8610a470899d`).
- Everything else is byte-identical to REV5 (class rows, item rows, names, helps/bank1, grids, screen-15 g7,
  T2 @0x087D7200, 8-list @0x087D7300). Docs (BUILD.md header/artifacts/history/validation/boot/T1/appendix,
  REPORT.md §9/§15) updated; copies synced to this folder;
  lead notified with numbers; lead runs the shop test.
