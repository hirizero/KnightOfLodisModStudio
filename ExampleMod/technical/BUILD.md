# final.ips — BUILD

> **REV7 (2026-12-28) — current release build.** Everything below documents rev1–rev6
> (`final.ips`, 60,948 B). rev7 = rev6's classes 60–63, items 192–196, grid and helps
> 384–392, plus **items 197–199**, helps 393–395, three more records in shop T1 group 0,
> and **name ids 489–491** made by relocating the 830-entry character-name pool to
> `0x087F0000` (pointer table at `0x086254D8` retargeted). Rev7 files are
> `NewClassesAndItems.ips` (70,659 B, SHA-1 `286b834fc985dfb7a7e06a150241bad29ebf91eb`),
> `NewClassesAndItems.bps` (72,905 B, SHA-1 `d1a337698ab19432a9418e394f30d47b678dca10`),
> patched ROM SHA-1 `1144ee0a0f196f5959d1281751791dd02cdb0536`; 67,705 bytes changed in
> 2,263 ranges; loader log `IPS patch, 67705 bytes changed, no code touched`; boot dumps
> of stock / rev6 / rev7 byte-identical. The rev7 section (deltas with addresses, pool
> relocation, items/helps/T1, engine notes, rebuild recipe) is in [`REV7.md`](REV7.md);
> rev6's own build report is preserved as `final_report-rev6.txt`.

Built by the build worker's `build_final.py` (scratch tree, not kept) from the clean USA ROM
(sha1 `85a46320a31f16f5c6dda27fc094edd078dbe43d`), data bytes only (no code bytes).
Spec: lead's REV6 message (`m01051`, 2026-12-28), superseding REV5 (`m00965`), REV4 (`m00927`) and FINAL SPEC v3;
one deviation: help ids 384–392 instead of 696–704 (see "Help" below; 696–704 is impossible data-only — the
"bank2 slack" 0x0875C8DE is the live bank3 table).
REV6 vs REV5: ONLY the shop list — T1 (the buy-list table) is relocated to **0x087D7500** with the five new items
INSIDE group 0, because the shop's buy list reads T1 contiguously from the start and stops at the first record
whose threshold byte exceeds the current shop level (Solea = 0x0a → stops at the 0x0d group); the rev5 records
appended after the 0x27 group (0x08622580) were never read. **This T1 change is what makes the new items show in
the shop tabs.** REV5 content (still in force): `+0x08` (field 0x03) of classes 62 and 63 = `01` (male tree; all
four new classes enterable by Alphonse once requirements are met — play's in-game test on rev3/rev4: the
predicate's check 4 blocks `+0x08`=02 classes for every `+0x08`=1 class); class 62's body restored from real
class 1 (Soldier): `+0x2B..+0x2F` = `00 05 23 01 01`, `+0x32..+0x41` = `00 00 0A 01` + 12 zeros,
`+0x4C..+0x57` = `64 64 64 64 64 64 64 05 64 37 00 00`; helps 384–392 re-encoded in the game's box format
(2 lines/page, line 1 ends 0x88, line 2 ends 0x8E 0x8A, last page 0x8D 0x8A, 0xFF; `+` = 0x4B).

## Artifacts

| file | bytes | sha1 |
|---|---|---|
| `final.ips` | 60948 | `f32769d85c41e7c00f023b58af80794f70bbaeac` |
| `final.bps` | 62312 (literal-only BPS, same effect) | `58e149572296bebbc071eb22028318f77cbac27b` |
| patched ROM (both) | 8388608 | `098968c2500e34346bc7a0473491c06d24b483b8` |

Revision history: REV1 → REV2 changed the class 62/63 art triples to `(a, a+15, a+127)` (62 art 0F →
`0F 00 / 1E 00 / 8E 00`, 63 art 12 → `12 00 / 21 00 / 91 00`; 4 ROM bytes). REV2 → REV3 fixes class 62's
gate bytes +0x27..+0x2A to `ff ff ff 01` (4 ROM bytes; see Classes). REV3 → REV4 (lead m00927):
class 62 body restored from Soldier (+0x2B..+0x2F, +0x32..+0x41, +0x4C..+0x57) and helps 384–392 re-encoded in
the game's box format. REV4 → REV5 (lead m00965): class 62 and 63 `+0x08` `02` → `01` (2 ROM bytes; all four
new classes in the male tree so Alphonse can enter them). REV5 → REV6 (current, lead m01051): T1 relocated to
0x087D7500 with the five new items inside group 0; the 5 pool words holding 0x086224E4 retargeted; 0x08622580..
0x08622597 left untouched (old T1/8-list/T2 bytes remain in place, unreferenced). Patched ROM sha1 by revision:
REV1 `4eb84c2c…`, REV2 `af257152…`, REV3 `43de7f77…`, REV4 (interim tags restore) `e0cd6724…`, REV4 final/m00927
`8ebd5c65…`, REV5 `5079680b…`, REV6 `098968c2…`. Final `final.ips` sha1 by revision: REV1 `7fc94cd7…`, REV2
`3d71481a…`, REV3 `ff7e40d4…`, REV4 final `16b286c9…`, REV5 `e1c5cf74…`, REV6 `f32769d8…`.

The copies of that session's final artifacts are the ones in this folder and its parent.
`final_report.txt` = every ROM range written + ranges that differ + help/name maps (1342 differing ranges, 58982 bytes; the range count is inflated because zero bytes inside the 180 B T1 blob match the tail zeros — the byte count is the reliable one).

## Validation (`KnightOfLodisRecomp.exe` 1.5.0, headless, mod file in `<data-dir>/mod/`)

```
desktop: mod ...\patch\run/mod/final.ips: IPS patch, 58982 bytes changed, no code touched
rom_patched final.ips: IPS patch, 58982 bytes changed, no code touched; sha1=098968c2500e34346bc7a0473491c06d24b483b8
```
`final.bps` in the same place (re-run on REV6): `desktop: mod .../final.bps: BPS patch, 58982 bytes changed,
no code touched`, `rom_patched final.bps: ... sha1=098968c2500e34346bc7a0473491c06d24b483b8` (same ROM sha1).

## Boot check

- `--data-dir run --frames 200 --no-window --dump-png boot_final.png` with clean `totkol.gba` + `mod/final.ips`:
  rc=0, `final_pc=0x080008b6 unmapped=0 io_unhandled=0 steps=9 ppu_frames=200`, `FULLY_STATIC dispatch_misses=0`;
  `boot_final.png` = ATLUS logo (240x160), sha1 `d9bebed592da19cbf667a446ab44f4dd1bbb54fe`. Startup OK.
- Literal request "data-dir with patched totkol.gba" (no mod file): does NOT boot — the exe refuses the
  already-patched ROM (SHA-1 mismatch in setup) and sits on the setup screen (25 s timeout). A patch file is
  required; direct ROM edits are not a bypass. Savestates also refuse a patched ROM (ROM SHA-1 recorded).
- 1200 frames, base (no mod) vs patched: rc=0 both, `ppu_frames=1200`, `FULLY_STATIC`; base and patched PNGs are
  byte-identical (sha1 `268a6ebeff31b8977178b298ea6fd5dce6f3dc21`; re-checked on REV3, REV4 final (`rev4_1200.png`), REV5 (`boot1200_rev5.png`) and REV6 (`boot1200_rev6.png`), identical) — no boot-time
  checksum/search touches the moved help bank; the log has no bank/checksum warning (only `hd_audio` info).
- Savestate on a patched ROM: refused by ROM hash. Exact log line (rc=1):
  `[gbarecomp:runtime] --load-state "C:\...\patch\run\state9" failed: snapshot: ROM SHA-1 mismatch (state was saved against a different ROM)`.
  Same for renamed/moved copies (`renamed_state.state`). The state header is `GBAS` + u32 2 + a 40-char ASCII
  ROM SHA-1 at offset 0x8 (base `85a46320...`); renaming/moving cannot help. A COPY whose 40 hash chars are
  rewritten to the patched sha1 (and passed as an absolute path) loads and runs: `savestate_loaded ... pc=0x080007b0
  frame=25000`, 300 frames, battle renders normally (`state_battle.png`; re-checked on REV4 `state_rev4.png`,
  REV5 `state_rev5.png` and REV6 `state_rev6.png` == `state_battle.png`, sha1 `8c3fbf176036f6f9f3253a85127c8610a470899d`). (`--load-state` needs an absolute path:
  the exe chdirs to `<data-dir>/logs`, a relative path fails with `snapshot: cannot open for read`.)

## What is in the patch (all in the tail 0x087D6A2E..0x087FFFFF unless noted)

### Classes 60–63 — rows 0x086166C8 / 0x08616720 / 0x08616778 / 0x086167D0 (0x58 B each)
Template whole row copied, then: `+0x00` nid, `+0x04..07` FF FF FF FF, `+0x08` group, `+0x09` 00, `+0x0A` 01,
`+0x0B` own id, `+0x0C` 00, `+0x0D` 01, `+0x0E` 00, art u16×3 at +0x10/+0x12/+0x14, `+0x16`=07, `+0x17`=07,
`+0x18`=07, `+0x19`=00, `+0x30` help (u16), `+0x42..0x4B` stats; `+0x1A..0x25`, `+0x26..0x2F`, `+0x32..0x41`,
`+0x4C..0x57` from template (reqs untouched).

| id | name | tpl | nid | +0x08 | art (+0x10/+0x12/+0x14) | stats +0x42..4B | help |
|---|---|---|---|---|---|---|---|
| 60 | Spellblade | 13 Swordmaster | 345 | 01 | 0D 00 / 1C 00 / 8C 00 | 76 06 10 05 12 04 14 05 14 05 | 384 |
| 61 | Templar | 11 Knight | 354 | 01 | 0B 00 / 1A 00 / 8A 00 | 8A 08 0C 03 16 06 0E 04 12 05 | 385 |
| 62 | Berserker | 2 (Soldier, female) | 424 | 01 | 0F 00 / 1E 00 / 8E 00 | 8C 08 04 01 1C 06 08 02 12 04 | 386 |
| 63 | Archmage | 17 Warlock | 469 | 01 | 12 00 / 21 00 / 91 00 | 78 05 14 07 14 04 18 07 10 04 | 387 |

REV5 (lead m00965): `+0x08` = **01** for 62 and 63 too (was 02) — the predicate's check 4 blocks `+0x08`=02
classes for every `+0x08`=1 class (Alphonse, class 1), so 62/63 were unreachable for the main character; all
four are now in the male tree. Row prefixes: 62 `a8010000 ffffffff 01 00 01 3e`, 63 `d5010000 ffffffff 01 00 01 3f`.
Nothing else changed vs REV4 (nid/art/growth/body/helps/items/names/tables identical).
Art triple rule: `(a, a+15, a+127)`; 60 a=0D, 61 a=0B, 62 a=0F, 63 a=12.
Gates `+0x26..+0x2A` = `00 ff ff ff 01` for all four: 60/61/63 inherit it from templates 13/11/17; 62 overrides
template 2's placeholder zeros (classgrid: predicate 0x0813A378 checks 6–8 read +0x27/+0x28/+0x29; zeros would
allow only units whose three counters are all 0. The ORIGINAL class 62 row in the base ROM also carries
`00 ff ff ff 01`).
REV4 (lead m00927; classgrid m00871 showed `+0x2B..+0x2F` and `+0x32..+0x35` are read via class-field accessor
0x0813FA44, fields 0x20..0x24 / 0x26..0x29, feeding stat/combat calc): template 2's sparse body is restored from
real class 1 (Soldier): `+0x2B..+0x2F` = `00 05 23 01 01`; `+0x32..+0x41` = `00 00 0A 01` + 12 zeros;
`+0x4C..+0x57` = `64 64 64 64 64 64 64 05 64 37 00 00`. Everything else in 62 stays as rev3 (nid 0x01A8, art
0F/1E/8E, gate `00 ff ff ff 01`, growth `8C 08 04 01 1C 06 08 02 12 04`).

### Grid (screen 33) — table 0x0860E2A8 (16 B/tab: p1, p2, sl, count u32)
- odd/male list (was 0x0860E234, 14) → 0x087D7100, 18: `[1,3,5,7,9,11,13,14,17,19,22,26,27,29,60,61,62,63]`
- even/female list (was 0x0860E250, 14) → 0x087D7140, 18: `[2,4,6,8,10,12,15,16,18,20,21,26,28,29,60,61,62,63]`
- tab0: p1=0x087D7100, p2=0x087D7140, count(u32@0x0860E2B4)=18; sl 0x0860E27C untouched.
- tab1: p1=0x087D7140, p2=0x087D7100, count(u32@0x0860E2C4)=18; sl 0x0860E292 untouched.
- tab2 untouched. Pairs at index 14..17 are (60,60),(61,61),(62,62),(63,63).

### Screen 15 — only g7 (g0 untouched, as instructed)
- g7 p1/p2 lists `[30,31,74]` (0x0860E1CE, 3) → 0x087D7460 / 0x087D7480, 7 each: `[30,31,74,60,61,62,63]`
- pointers at 0x0860E228 / 0x0860E22C → new lists; count u16 at 0x0860E230 = 7. All accepted (no code-flagged bytes).

### Items 192–196 — rows 0x08618A60 + 36*(id-192) (overwrites JP text rows)
Whole 36-B template row copied; override `+0` nid u16, `+2` price u16, `+4` help u16.

| id | name | tpl | nid | price | help |
|---|---|---|---|---|---|
| 192 | Dawnblade | 13 Oracion | 295 | 4400 (0x1130) | 388 |
| 193 | Thunderpike | 61 Zephyrus | 329 | 3500 (0x0DAC) | 389 |
| 194 | Astral Robe | 113 Spell Robe | 353 | 2800 (0x0AF0) | 390 |
| 195 | Sage's Ring | 156 Amulet | 366 | 3200 (0x0C80) | 391 |
| 196 | Earthshaker | 43 Sanscion | 427 | 3200 (0x0C80) | 392 |

Rows 197–199 untouched (JP text).

### T1 / T2 / 8-item list
- **REV6: T1 relocated to 0x087D7500** (180 B: 44 records `{u8 group, u8 item, u16 0}` + terminator `FF FF 00 00` at
  0x087D75B0, ends 0x087D75B4). Group 0 (threshold 0x00, readable from the start) = `[1,50,71,82,91,112,124,125,
  165,169,175,176, 192,193,194,195,196]` (17 records; the five new items sit inside group 0); then the unchanged
  groups 0x0d (6: 2,27,34,79,126,191), 0x10 (9: 28,40,46,59,67,72,92,166,170), 0x19 (5: 80,113,138,144,145),
  0x1f (6: 3,60,99,127,167,171), 0x27 (1: 139); then `FF FF 00 00`. **Why: the shop reads T1 contiguously from the
  start and stops at the first record whose threshold exceeds the shop level (Solea 0x0a → stops at 0x0d); the
  rev5 appended records after 0x27 were never read.** The 5 u32 occurrences of 0x086224E4 in the stock ROM — all
  literal-pool words — are retargeted to 0x087D7500: 0x08130E98, 0x08131284, 0x081316D0, 0x081317D8, 0x08131854
  (0 occurrences of 0x086224E4 remain after patching). The ldr sites 0x08130E2C/0x08130E4C load the pool word at
  0x08130E98 and are untouched. 0x086224E4..0x08622597 (old T1, 8-list, T2) is left untouched and unreferenced.
- old 0x0862258C..0x08622617 (T2, 34 records + terminator, 140 B) copied to 0x087D7200..0x087D728C;
  pool words 0x081316CC, 0x08131850 → 0x087D7200. (T3 at 0x08622618 untouched.)
- 8-list `5A 6E 79 85 A1 A2 B2 FF` at 0x087D7300; pool words 0x08130F64, 0x08131294, 0x081313C4 → 0x087D7300.

### Names — strings at 0x087D7000, ptrs at 0x08623678 + 4*nid
Codes: A–Z 00–19, a–z 1A–33, space 89, `'` 46 (both verified in the existing name pool), 0xFF end.
`295 Dawnblade, 329 Thunderpike, 353 Astral Robe, 366 Sage's Ring, 427 Earthshaker, 345 Spellblade,
354 Templar, 424 Berserker, 469 Archmage`. (All 9 nids were unreferenced by class/item/talent records and clean
in the code/table scans; see REPORT.md §C.)

### Help — DEVIATION: ids 384–392, bank1 relocated to 0x087E0000 (NOT ids 696–704)
Why not 696–704: bank2's base is 0x0875976C with 184 entries (ids 512..695) and text ending 0x0875C8DE;
0x0875C8DE is NOT slack — it is the live bank3 offset table (64 code refs; 0x0875D99A = bank4, 28 refs).
Old bank2 reach 0x0875976C..0x0876976C has no free block. Relocating bank2 needs its 19 pool words changed,
but 3 are code-flagged by the validator (0x081292E0/E1/E2, 0x08133010, 0x08135728 = shop item description,
class-list help, roaming help card). All 18 bank1 pool words are accepted, so instead:
- bank1 (base 0x0874B6DC, 513-entry u16 table + sentinel at 0x0874BADC, text 0x0874BADE..0x0875976C) copied
  layout-identical to 0x087E0000: table 512 offsets + FFFF sentinel + text (0xDC8E B) at +0x402, old-content blob len 0xE090
  (ends 0x087EE090).
- 9 new entries appended at 0x087EE090..: ids 384..392; table u16 entries [384..392] rewritten to new offsets
  (0xE090, 0xE1AB, 0xE2B3, 0xE37B, 0xE481, 0xE553, 0xE604, 0xE698, 0xE742); blob len 0xE7FB ends 0x087EE7FB.
  Entry = `21 00` + body + `FF`; body = pages of 2 lines (line 1 ends `88`, line 2 ends `8E 8A`; the last page's
  line 2 ends `8D 8A`; a one-line page = text + `8E 8A` / `8D 8A`). These 9 ids were "dummy" placeholders
  (old offsets 0xB156..; text `dummy`), unused by any class/item/talent record or table scan.
- ids: 384 Spellblade, 385 Templar, 386 Berserker, 387 Archmage, 388 Dawnblade, 389 Thunderpike,
  390 Astral Robe, 391 Sage's Ring, 392 Earthshaker (texts = lead's m00927 page/line texts).
- 18 pool words → 0x087E0000: 0x802b260, 0x802b330, 0x8043d5c, 0x8044c30, 0x8046db0, 0x805fb94, 0x8079564,
  0x807a608, 0x807b67c, 0x807c9ac, 0x807df78, 0x81281b0, 0x812929c, 0x812c1fc, 0x8132f9c, 0x8135120,
  0x81351b4, 0x81356c8 (includes the 3 bad screens' bank1 words 0x0812929C/0x08132F9C/0x081356C8 → all 19
  help-display screens read the new bank1 for ids ≤0x1FF). bank2/3/4 untouched → existing helps unchanged.
- Encoding codes (lead m00927): A–Z 00–19, a–z 1A–33, 0–9 34–3D, space 89, `.`=40 `,`=41 `:`=42 `'`=46 `(`=47
  `)`=48 `+`=4B `-`=4C `~`=4E; page format as above; no other codes (`;` absent from corpus, not used).
  Re-encoding lands exactly on lead's byte lengths: 384=283, 385=264, 386=200, 387=262, 388=210, 389=177,
  390=148, 391=170, 392=185; max line 32. (Old rev3 texts with 0x8E between phrases and `+`=0x41 replaced.)
- Recomp reads bank1 via pool word 0x0802B260 (retargeted) → new base; help_text(h ≤ 0x1FF) = bank1[h] → new
  offset → new text. No recomp change needed for this.

## In-game status
- REV5 was tested in-game by play: the four classes are enterable by Alphonse, the item rows/names/helps exist,
  and the class-change/static-predicate behaviour holds (check 4 passes +0x08=01 targets).
- REV6 fixes the shop: the new items now appear because T1 was relocated with them inside group 0 (shop list
  reads T1 contiguously from the start and stops at the first threshold above the shop level). Lead diagnosed
  this on rev5 (weapons tab showed only [1,50,71,82,91,112,124,125,165,169,175,176]); lead runs the shop test on
  rev6.
- Earlier combo test (palette literal retarget + appended 0x08800000 data, boot replay r8) showed compiled code
  does read retargeted pool words and appended ROM data at run time.
- Not verified by us in-game: help text rendering with the chosen codes (classgrid verified the decode on the
  patched ROM), item icon/picture rows from templates, screen-15 allowed[] list length (g7 now 7), T2/8-list
  behaviour, requirements/gates per template beyond play's rev5 test.

Appendix: resulting rows (from the patched ROM)
class 60 @086166c8: 59010000ffffffff0100013c000100000d001c008c0007070700020700070000005f006f0f0e00ffffff012006230101800101060a01010220005d0143140000000076061005120414051405695f5f5f5f556405735a0500
class 61 @08616720: 62010000ffffffff0100013d000100000b001a008a000707070001060006000000330035070d00ffffff012105230101810101070a010103210000000000000000008a080c0316060e0412055f646464645a6905645a0000
class 62 @08616778: a8010000ffffffff0100013e000100000f001e008e000707070000010001000000000000000000ffffff010005230101820100000a010000000000000000000000008c0804011c0608021204646464646464640564370000
class 63 @086167d0: d5010000ffffffff0100013f00010000120021009100070707000807000700004e5a4c000d0400ffffff010004230101830102060a0101000000420100000000000078051407140418071004695f5f5f5f5a5a0564640300
item 192 @08618a60: 27013011840101050101012447000500470000000800000000000000fb00010000000000
item 193 @08618a84: 4901ac0d850108010202022846000100000000000000000000fb00000000000000000000
item 194 @08618aa8: 6101f00a86010d00030000030c0f0000000000000500fc00000000000000000000000000
item 195 @08618acc: 6e01800c87011000050000010014000000000f0007000000000000000000000000000000
item 196 @08618af0: ab01800c880105030201011f4c000310000f0000000000fb000000000000000000000000
T1 @087D7500: 00010000003200000047000000520000005b000000700000007c0000007d000000a5000000a9000000af000000b0000000c0000000c1000000c2000000c3000000c400000d0200000d1b00000d2200000d4f00000d7e00000dbf0000101c000010280000102e0000103b00001043000010480000105c000010a6000010aa00001950000019710000198a000019900000199100001f0300001f3c00001f6300001f7f00001fa700001fab0000278b0000ffff0000
8-list @087D7300: 5a6e7985a1a2b2ff
T2 first 16 @087D7200: 00030000000a00000010000000170000
T2 last 16  @087D727C: 271e000027260000272f0000ffff0000
grid odd  @087D7100: 010003000500070009000b000d000e001100130016001a001b001d003c003d003e003f00
grid even @087D7140: 02000400060008000a000c000f0010001200140015001a001c001d003c003d003e003f00
g7 lists  @087D7460/80: 1e001f004a003c003d003e003f00 / 1e001f004a003c003d003e003f00
names @087D7000: 031a30271b251a1d1eff13212e271d1e2b2922241eff002c2d2b1a258911281b1eff121a201e462c8911222720ff041a2b2d212c211a241e2bff12291e25251b251a1d1eff131e2629251a2bff011e2b2c1e2b241e2bff002b1c21261a201eff
names ptrs @08623678+4*nid:
  nid 295: 00707d08
  nid 329: 0a707d08
  nid 353: 16707d08
  nid 366: 22707d08
  nid 427: 2e707d08
  nid 345: 3a707d08
  nid 354: 45707d08
  nid 424: 4d707d08
  nid 469: 57707d08
help bank1 table[384..392] @087E0300: 90e0abe1b3e27be381e453e504e698e642e7
help bank1 new texts @087EE090..087EE7FB (entry = 21 00 + body + FF; lengths incl. header and 8D 8A FF;
2 lines/page, line 1 ends 88, line 2 ends 8E 8A, last page 8D 8A; single-line last pages for 389/391/392):
  id 384 @087ee090 off=0xe090 len=283: 210012291e25251b251a1d1e2c891b251e271d892c30282b1d29251a328930222d21882c282b1c1e2b324189301e1a2f222720891a2d2d1a1c24892c291e25252c8e8a1b1e2d301e1e27892c30221f2d891b251a1d1e892c2d2b22241e2c408813211e222b891b1a251a271c1e1d892d2b1a222722272089261a241e2c8e8a2d211e26891d1e1a1d2532891a2d891c25282c1e892b1a27201e891a271d881a1b251e892d28892c2e2929282b2d891a2525221e2c8930222d218e8a261a20221c891f2b2826892d211e891f2b28272d4088161e1a29282742891230282b1d41890a1a2d1a271a8947121311893d39418e8a0006088935353541890128282489281f890827222d221a2d22282748880d1e30891c251a2c2c408d8aff
  id 385 @087ee1ab off=0xe1ab len=264: 2100131e2629251a2b2c891a2b1e89212825328924272220212d2c8930212888202e1a2b1d892d211e89301e1a24891a271d892c26222d1e892d211e8e8a30221c241e1d8930222d21891b251a1d1e891a271d892c291e2525408813211e32891a2b1e892c2d2e2b1d221e2b892d211a27890a272220212d2c8e8a1a271d89202b28308922272d28891f282b26221d1a1b251e881f2b28272d4c2522271e891d1e1f1e271d1e2b2c408e8a161e1a29282742891230282b1d418913212b2e2c2d222720891230282b1d884712131189393541890006088939374189000b084c0b4e0d418e8a0a272220212d462c89021e2b2d221f221c1a2d1e48880d1e30891c251a2c2c408d8aff
  id 386 @087ee2b3 off=0xe2b3 len=200: 2100011e2b2c1e2b241e2b2c891a2b1e891f1e1a2b251e2c2c88301a2b2b22282b2c89302128891c211a2b201e8922272d288e8a1b1a2d2d251e8930222d21893022251d891a1b1a271d282741882d2b1a1d22272089261a20221c891f282b892b1a30892c2d2b1e27202d21408e8a13211e222b891f1e2b281c22282e2c891a2d2d1a1c242c89202b2830881d1e1a1d25221e2b8930222d21891e2f1e2b3289251e2f1e25408e8a161e1a29282742891230282b1d418900311e880d1e30891c251a2c2c408d8aff
  id 387 @087ee37b off=0xe37b len=262: 2100002b1c21261a201e2c8930221e251d892d211e891d1e1e291e2c2d882c1e1c2b1e2d2c89281f89261a20221c41891c2826261a271d2227208e8a2d211e892c2d2b2827201e2c2d892c291e25252c8930222d21891e1a2c1e408813211e32891a2b1e891f2b1a222589222789261e251e1e41891b2e2d8e8a2d211e222b892622271d2c891a271d890c0f89292828252c88202b2830891f1a2c2d1e2b892d211a27891a89161a2b25281c24462c408e8a161e1a29282742891230282b1d89470c0f893b3c4189121311893d344188080d13893b3a4189000b084c0b4e0d418913211e890f1e27891a271d8e8a2d211e891230282b1d48880d1e30891c251a2c2c408d8aff
  id 388 @087ee481 off=0xe481 len=210: 21000e271e4c211a271d1e1d89301e1a292827894715222b2d2e1e4840880f28301e2b893b354089080d134b3c4189011a271e891104124b39408e8a00892b1a1d221a272d892c30282b1d892c1a221d892d28892128251d882d211e891f222b2c2d89252220212d89281f891d1a3027408e8a082d2c891b1e1a2b1e2b462c892622271d89222c892c211a2b291e271e1d408813211e8930221c241e1d892b1e1c282225891f2b282689222d2c891e1d201e408e8a011a27222c21891e1f1f1e1c2d40880d1e3089301e1a292827408d8aff
  id 389 @087ee553 off=0xe553 len=177: 21001330284c211a271d1e1d8929221e2b1c22272089160f0d89471622271d4840880f28301e2b893b344089041a2b2d21891104124b39408e8a00892c291e1a2b892d211a2d89212e262c8930222d21892d211e892f28221c1e88281f892d211e892c2d282b2641892c1a221d892d28892c2d2b22241e8e8a1b1e1f282b1e892d211e892d212e271d1e2b89211a2c891f2227222c211e1d882b282525222720408e8a0d1e3089301e1a292827408d8aff
  id 390 @087ee604 off=0xe604 len=148: 210011281b1e892c1e3027891f2b2826892d212b1e1a1d2c89281f882c2d1a2b252220212d892d211a2d89202e221d1e891e1a1c218e8a22271c1a272d1a2d22282740890427211a271c1e2c892c291e2525880f161140890f07181289030405893536418912291e25258e8a0304058935394089080d134b3941890f071812891104124b3840880d1e30891a2b26282b408d8aff
  id 391 @087ee698 off=0xe698 len=170: 210000892b222720892c1e2d8930222d21891a8929212225282c2829211e2b462c882c2d28271e4089082d891c1a25262c892d211e892622271d891a271d8e8a301a2b1d2c89281f1f89291e2d2b221f221c1a2d222827408812291e2525890304058936344089080d134b3b408e8a00891f1a2f282b222d1e89281f892c1c2128251a2b2c891a271d882c291e25251c1a2c2d1e2b2c408e8a0d1e30891a1c1c1e2c2c282b32408d8aff
  id 392 @087ee742 off=0xe742 len=185: 21001330284c211a271d1e1d89211a26261e2b8947041a2b2d214840880f28301e2b893b3a40890228271f2e2c222827891e1f1f1e1c2d408e8a00891c2825282c2c1a2589211a26261e2b893021282c1e891b25283088261a241e2c892d211e892f1e2b3289202b282e271d892d2b1e261b251e408e8a082d89222c892c1a221d892d2889211a2f1e891c2b1a1c241e1d892d211e880d1e2d211e2b30282b251d462c89201a2d1e408e8a0d1e3089301e1a292827408d8aff
