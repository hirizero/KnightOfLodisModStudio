# rev7 mod — in-game QA report (Tactics Ogre: The Knight of Lodis, USA)

Date: 2026-12-28 evening (Europe/London). Tester: qa worker (no git touched; the evidence kept is in `build\qa\1.5.0\` (`out\`, `data\`, `ref\`), harness in `tools\qa\rev7-1.5.0\`, replays in `tools\qa\replays\`).

- Program: **Knight of Lodis Recomp 1.5.0** — `C:\Users\Matheus\Games\KnightOfLodisRecomp\Knight of Lodis Recomp\KnightOfLodisRecomp.exe`, headless (`--no-window`, SDL dummy drivers).
- Base ROM: `C:\Users\Matheus\Documents\Recomp\roms\GBA\Tactics Ogre - The Knight of Lodis (USA).gba` (sha1 `85a46320a31f16f5c6dda27fc094edd078dbe43d`).
- Mod under test: **rev7** = rev6 (4 new classes 60–63 Spellblade/Templar/Berserker/Archmage; items 192–196 Dawnblade/Thunderpike/Astral Robe/Sage's Ring/Earthshaker) **+ 3 new accessories 197 Frost Orb, 198 Storm Crest, 199 Ember Crest** (help ids 393–395, name ids 489–491, which required relocating the 830-entry character-name pool), all in starting shop stock tier 0.
  Used artifacts: `mods\ExampleMod\NewClassesAndItems.ips` (70659 B, sha1 `286b834fc985dfb7a7e06a150241bad29ebf91eb`, loaded as `mod\m.ips`), patched ROM sha1 `1144ee0a0f196f5959d1281751791dd02cdb0536` (checked the IPS sha1 matches; BPS not used).
- Screenshots added to `mods\NewClassesAndItems\screenshots\`: `15-…` … `24-…` (see end). Existing `01-…` … `14-…` untouched (hashes re-verified).

## Verdict at a glance

| # | Check | Verdict | Evidence |
|---|---|---|---|
| 1 | Items 197–199 in shop (names, prices, counters, help, buy flow) | **PASS** | 15, 16, 17, 18, 22, 23 |
| 2 | Recomp's own UI for name ids ≥ 489 | **KNOWN CAVEAT CONFIRMED**: item box name blank for 197–199; icon/price/stats/help text fine | 19 vs 20; 21 |
| 3 | rev6 shop/help replays re-run on rev7 vs r6 PNGs | **PASS** — 16/16 comparable outputs pixel-identical; 2 differ only where rev7 content changed (new accessory rows) | table below |
| 4 | Class-change path on rev7 | **PASS** — class grid opens (18 entries incl. 60–63), CHECK shows "Berserker"/"Templar", change to Templar completes (top card "Templar", unit class byte = 61) | cg_* outputs = rev6 grabs |
| 5 | Oddities / regressions | none new; see notes (help card 2-line truncation, 08/14 superseded, README notes) | below |

## How the runs were made (reproducible)

- **Data dir**: base ROM copied as `totkol.gba` + rev7 IPS as `mod\m.ips` (`qa\data\base`; each job gets a copy in `qa\data\<job>\`). Never the pre-patched ROM as `totkol.gba`.
- **States** (frame 60000, magic `GBAS`):
  - shop: `states\qa\s.state9` (war funds 0) and `states\qa\s_funds.state9` (war funds 999999), saved on rev6 sha1 `098968c2…`;
  - class: `states\qa\stB.state9` (copy of the rev6 `statB.state9` fixture; stats/emblems hacked so the new classes are allowed), saved on rev6 sha1.
  - `run.py` rewrites state identity bytes `[0x08:0x30]` to rev7 sha1 `1144ee0a0f196f5959d1281751791dd02cdb0536` before loading (no NUL).
- **Command** (one per job; `qa\run.py <jobs.json> <workers>`):
  `env SDL_VIDEODRIVER=dummy, SDL_AUDIODRIVER=dummy, GBARECOMP_HANG_WATCHDOG=0, GBARECOMP_INPUT_REPLAY=<replay>[, KOL_LIST_DUMP=<out\ld\name_%u.ppm>][, KOL_LIST_TAP=f:x:y,...]`
  `KnightOfLodisRecomp.exe --data-dir DIR --frames N --no-window --load-state STATE --dump-png OUT.png`
  `--frames N` is relative to the state's frame 60000 (target = 60000+N; 240×160 PNG). Replay keys are absolute frame numbers; each tap = press at f + release at f+6 (release `0x3ff`). Keys: R `0x2ff`, A `0x3fe`, UP `0x3bf`, DOWN `0x37f`, LEFT `0x3df`, RIGHT `0x3ef`, SELECT `0x3fb`.
- **Reading the screens**: 5 shop tabs (UP then LEFT/RIGHT; order weapons, armor, items, accessories, bucket); the accessories tab = 3rd (UP, then RIGHT×3); list scrolls with DOWN; SELECT opens the game's own HELP card. **The hand sprite bobs**, so a dump frame 100 off can differ in the hand only (e.g. `t_weap` equals r6 at target 64000 but differs by 66 px at bbox (0,36)-(15,43) at 63900/64100). r6's dump frames were therefore found by probing (see table).
- **Recomp second screen** (its own UI, not the GBA picture): `KOL_LIST_DUMP` writes the composed 248×216 (or 248×184) PPM when it changes; `KOL_LIST_TAP` feeds a 'tap' at `frame:px:py` relative to the first list frame (observed 60003). PPMs → PNG with PIL. Taps used: face 0 at (24,144), accessory slot at (180,80).
- **New replays** (`tools\qa\replays\`): `tab3_frost` (tab3 + DOWN 64300), `help_frost` (+ SELECT 64800), `help_storm` (+ DOWN 64350), `help_ember` (+ DOWN 64400), `buy_frost_a` (+ A 64400, 64900, 65300 = amount, amount-confirm, "1 Frost Orb for 2800 Goth?" dialog), `buy_frost_b` (+ A 65700 = Yes, 66300 = decline "buy more"), `buy_frost_c` (+ A 66900), `p_storm`/`p_ember2` (cursor on Storm/Ember Crest). r6 replays reused as-is from `kol_shop\r6` and `kol_swarm\play\pdir`.

---

## Check 1 — new items 197–199 in the shop: PASS

**15-shop-accessories-new-items.png** (`qa\out\tab3_4500.png`, state `s.state9`, `tab3.replay`, `--frames 4500` → target 64500):
accessories tab lists, top to bottom:
`Sage's Ring 0/ 0` · `Frost Orb 0/ 0` · `Storm Crest 0/ 0` · `Ember Crest 0/ 0` — all four names render correctly in the game's own list font, each with its icon (purple ring, blue orb, gold crest, red crest); `GOTH 3200` (Sage's Ring under the cursor); `WAR FUNDS 0` (this state has no funds). Counters 0/0 = tier-0 stock is all 0/0 in the r6 state (stock line 1/1 for Tower Shield is the pre-existing stock; new items start 0/0 and only change on purchase — see 18).

**Prices read in the game's own GOTH box / dialog**: **Frost Orb 2800** (17: dialog `"1 Frost Orb for 2800 Goth?"`, amount box `x 1 / 2800 / 2800 GOTH`; 19: `Need 2800 GOTH` → `Buy for 2800 GOTH`), **Sage's Ring 3200** (15/08 GOTH box, 20 `Buy for 3200 GOTH`), **Storm Crest 3000** (`qa\out\p_storm_4600.png`, target 64600, hand on the Storm Crest row), **Ember Crest 3000** (`qa\out\p_ember2_4700.png`, target 64700, hand on the Ember Crest row), **Earthshaker 3200** (09, rev6 rerun byte-identical on rev7). Not read in-game in this session: Dawnblade 4400, Thunderpike 3500, Astral Robe 2800 — their 05/07 GOTH boxes show the cursor item instead (Short Sword 360 / Hard Leather 540); rows and icons render on rev7 (05, 07), and the model gives 192 4400, 193 3500, 194 2800, 195 3200, 196 3200, 197 2800, 198 3000, 199 3000 — matching every price read in-game.

**Help cards (SELECT)** — the game's own card shows `HELP` + **name not on the card** (the name is in the list under the card; card text is a fixed 2-line box):
- 16-help-frost-orb.png (`qa\out\help_frost_4900.png`, `help_frost.replay`, `--frames 4900` → 64900): `An orb of ever-frozen water that` / `calms the mind and steadies`; list below shows `Storm Crest 0/ 0`, `Ember Crest 0/ 0` (cursor on Frost Orb).
- 22-help-storm-crest.png (`help_storm_4900.png`): `A crest like a forked bolt of` / `lightning, worn to quicken`; rows below Storm Crest, Ember Crest.
- 23-help-ember-crest.png (`help_ember_4900.png`): `A crest shaped like a leaping` / `flame, worn to lend the bearer's`; rows below Storm Crest, Ember Crest.
- So the game's 2-line HELP box shows the **name (in the list) and the first two lines** of each new item's help text. The remaining model lines (`…the bearer's spells. / Spell DEF 12. INT+4. / New accessory.`) do not fit the game's shop help box — exactly the same behaviour rev6 had for 192–196 (e.g. 13/14 show 2 of 6 lines). The **full** text is in `tools\kol_studio\tests\rev7_model.json` and is rendered in full by the recomp's own second-screen help card (21: `An orb of ever-frozen water that calms the mind and steadies the bearer's spells. Spell DEF 12. INT+4.` / `New accessory.`).

**Buy flow** — 17-buy-frost-orb.png / 18-after-buy-frost-orb.png (state `s_funds.state9`, 999999 G):
- `buy_frost_a` at `--frames 5600` (target 65600): shopkeeper dialog **`"1 Frost Orb for 2800 Goth?"`** with Yes/No, `GOTH 2800`, amount box `x 1 / 2800 / 2800 GOTH`, `WAR FUNDS 999999`, list behind (Storm Crest 0/0, Ember Crest 0/0; Sage's Ring/Frost Orb rows hidden by the dialog).
- `buy_frost_a` at `--frames 6100` (target 66100): `"Would you like to see anything else?"`, **`WAR FUNDS 997199`** (= 999999−2800) → `24-after-buy-dialog-funds-997199.png`.
- `buy_frost_b` at `--frames 6800` (target 66800, after A at 65700 = Yes and A at 66300 = decline): accessories list shows **`Frost Orb 0/ 1`** (stock counter went 0/0 → 0/1), other rows 0/0, `GOTH 2800`, **`WAR FUNDS 997199`** → `18-after-buy-frost-orb.png`. (Zoom crop `qa\out\zoom\after_list.png`.)
- The Frost Orb's **inventory/unit sheet** was not opened (see Inconclusive). The purchase is confirmed by the funds drop and the 0/1 stock counter, both in the game's own UI.

**Names from the relocated char-name pool (key risk)**: all render correctly in the game's own UI on rev7: items `Dawnblade`, `Thunderpike`, `Earthshaker`, `Astral Robe`, `Sage's Ring` (05/06/07/08→15/11-14), **`Frost Orb`, `Storm Crest`, `Ember Crest`** (15, 16, 17, 18, 22, 23 + dialogs), and the existing names `Short Sword`, `Tower Shield`, `Hard Leather`, `Leather Hat`, `Scipio's Staff`, `Short Bow`; characters `Alphonse`; classes `Soldier`, `Squire`, `Templar`, `Berserker`. No garbled/blank/wrong name was seen in the game's own screens.

## Check 2 — recomp's own UI for name ids 489+: CONFIRMED CAVEAT (documented, not a rev7 failure)

- Recomp code: `src\kol_unit_data.cpp:58` `kNameCount = 489`; `read_name` (`:389`, `if (name_id >= kNameCount) return;` → empty) backs `table_name` (`:431`), `shop_item_name` (`:2750`, used by the quantity-dialog title `name(&name, 96, 10)` at `kol_shop.cpp:237`, the script line `Shop name 0` at `:619`, the item sold message at `:720`, and the second-screen item box at `kol_sheet.cpp:972`). Items 197–199 use name ids 489–491 → the recomp draws **no name** for them wherever it draws an item name itself. The game's own list/dialog text is unaffected.
- Second-screen item box (recomp UI, 248×216, dumped with `KOL_LIST_DUMP` + `KOL_LIST_TAP`, state `s_funds.state9`, `tab3_frost.replay`/`tab3.replay`, tap face 0 at (24,144) then accessory slot at (180,80)):
  - `19-recomp-item-box-frost-orb-name-blank.png` (`qa\out\ld\tapF2b_64601.png`): **`[orb icon]` then a BLANK name**; `Buy for 2800 GOTH`; `Alphonse will replace [icon] Leather Hat`; stat deltas `INT +4`, `Spell DEF +4`, `Move −7`; Yes/No; Alphonse card below.
  - `20-recomp-item-box-sages-ring-for-comparison.png` (`tapS2b_64601.png`): identical box for Sage's Ring (name id < 489): **`[ring icon] Sage's Ring`**, `Buy for 3200 GOTH`, `INT +7`, `Spell DEF +7`, `Move −7`.
  - A→B diff between the two item boxes = only the icon, the name glyphs and the numbers/price: the name is the only thing missing for Frost Orb (icon, price, stat deltas all present). Earlier stage-1 captures (`qa\out\ld\tapF1_64451.png` = `[icon] (blank) … Need 2800 GOTH`, `tapS1_64451.png` = `Sage's Ring … Need 3200 GOTH`) show the same with no funds.
- Second-screen help card (recomp UI): `21-recomp-2nd-screen-help-frost-orb-full-text.png` (`qa\out\ld\helpf_64304.png`, 248×216, cursor on Frost Orb with `tab3_frost.replay`): the recomp card draws the **full** Frost Orb help text, reflowed: `An orb of ever-frozen water that calms the mind and steadies the bearer's spells. / Spell DEF 12. INT +4. / New accessory.` — no title (the recomp help card has `title == nullptr` by design, `kol_sheet.cpp:1206`), so no name is expected there. Same for Storm Crest (`qa\out\ld\helps_64354.png`).
- Also observed: while the game's own SELECT help card is open, the recomp second screen shows the roster card (Alphonse, 248×184) rather than the shop faces (`helpf_64806.ppm`); not a rev7 issue.
- Verdict: exactly the caveat the brief anticipated. **Not a regression** (name ids 489–491 are new in rev7 and exceed the recomp's 489-entry table); the game's own UI shows the names correctly. A recomp change (`kNameCount`/relocation) would be a separate repo change, out of this task's write scope.

## Check 3 — rev6 shop/help replays re-run on rev7 vs r6 PNGs: PASS

Same state, replay and target frame as the r6 grab (r6 frames matched by probing). `sha256` prefixes (full values in `qa\table.md`).

| r7 rerun (`build\qa\1.5.0\out\`) | r6 ref (`build\qa\1.5.0\ref\r6-shop\` unless noted) | r6 sha256 | r7 sha256 | equal | diff |
|---|---|---|---|---|---|
| t_helm_4000.png | t_helm.png | `634e0803b6b7fce1…` | `634e0803b6b7fce1…` | YES | 0 |
| t_weap_4000.png | t_weap.png | `d7dbd646de9a16cd…` | `d7dbd646de9a16cd…` | YES | 0 |
| t_armor_4000.png | t_armor.png | `f60efbe673db3acb…` | `f60efbe673db3acb…` | YES | 0 |
| t_items_4000.png | t_items.png | `5cffb98d8ab775f6…` | `5cffb98d8ab775f6…` | YES | 0 |
| dn1_4400.png | dn1.png | `9b8889dac25913d0…` | `9b8889dac25913d0…` | YES | 0 |
| dn5_4400.png | dn5.png | `fd728fcc3d8e4581…` | `fd728fcc3d8e4581…` | YES | 0 |
| dn6_4400.png | dn6.png | `13d36e4ea92f0a68…` | `13d36e4ea92f0a68…` | YES | 0 |
| dn7_4400.png | dn7.png | `13d36e4ea92f0a68…` | `13d36e4ea92f0a68…` | YES | 0 |
| help_dawn_4800.png | help_dawn.png | `1a3f4ce0891b4484…` | `1a3f4ce0891b4484…` | YES | 0 |
| help_earth_4800.png | help_earth.png | `f5fcdde648814422…` | `f5fcdde648814422…` | YES | 0 |
| help_armor_4900.png | help_armor.png | `f61422fc80488917…` | `f61422fc80488917…` | YES | 0 |
| help_hold_4700.png | help_hold.png | `dfb7f821b9a67952…` | `dfb7f821b9a67952…` | YES | 0 |
| buy4_6000.png | buy4.png | `a2048793f387c77d…` | `a2048793f387c77d…` | YES | 0 |
| cg_grid_9000.png | `pdir\st_rev6_grid.png` | `949ebb36b085cced…` | `949ebb36b085cced…` | YES | 0 |
| cg_check_9600.png | `pdir\st_rev6_check.png` | `581e920182bd5c3a…` | `581e920182bd5c3a…` | YES | 0 |
| cg_tm1_9200.png | `pdir\tm1.png` | `2c39f656f9f6cdf4…` | `2c39f656f9f6cdf4…` | YES | 0 |
| cg_tm2_9900.png | `pdir\tm2.png` | `4be65354bc982a10…` | `4be65354bc982a10…` | YES | 0 |
| **tab3_4500.png** | tab3.png | `852a57407ff59b87…` | `8dc5a43c5bb0819d…` | **no** | 1966 px bbox (0,26)-(229,151) |
| **help_ring_4900.png** | help_ring.png | `12932e3147da2812…` | `1ab6a19869acbc1f…` | **no** | 978 px bbox (16,64)-(151,96) |

(Diff count = number of differing pixels; bbox = PIL getbbox of the difference.)

- **16/16 comparable outputs are pixel-identical**, including the four class-grid screens, the weapons/armor/items tabs, DOWN-scroll shots and the help cards for 192–196. `t_items_4000.png` = r6 `t_items.png`; `chg.replay`'s checks in the r6 dir (`chg_after.png` = `chg_check.png` = `004c6fb3…`) were superseded by the dedicated class-state checks (4), which are byte-identical.
- **tab3**: the only difference is the rev7 list: the four accessory rows (Sage's Ring + Frost Orb + Storm Crest + Ember Crest) where r6 showed only Sage's Ring. That is the intended change → **`08-shop-accessories-sages-ring.png` is superseded on rev7**; use **15** instead. (08 remains a correct rev6 screenshot.)
- **help_ring**: the help card itself is pixel-identical (`A ring set with a philosopher's / stone. It calms the mind and`); the diff is below the card, where on rev7 the next rows `Storm Crest 0/0` and `Ember Crest 0/0` are visible (r6 showed an empty list; the card hides Sage's Ring/Frost Orb rows). → **`14-help-sages-ring.png` is still accurate for the card but its list area is stale for rev7**; mention/replace if screenshots are renumbered.
- Hand-bob probes (not failures): `help_earth` at target 64500/64600 differs from r6 only in the card's hand glyph, 93 px bbox (210,40)-(224,54) → equal at 64800/64900. `dn7` at target 64600 differs only in the hand, 82 px bbox (0,116)-(15,123) → equal at 64400.

**Repo screenshot status for rev7** (sha256 of `mods\NewClassesAndItems\screenshots\*`):
- 05 (t_weap), 06 (dn6), 07 (t_armor), 09 (buy3), 10 (buy4), 11 (help_dawn), 12 (help_earth), 13 (help_armor): **byte-identical on rev7 reruns** → accurate. (09/10 = rev6 Earthshaker buy; rev7's Frost Orb equivalents are 17/18/24.)
- 08 (tab3/accessories) and 14 (help_ring): content changed by the 3 new accessory rows → superseded/noted as above.
- 02, 03, 04 (class grid/check/after from rev5): **03/04 byte-identical to rev7 reruns**; 02 (r5g1, CHECK Berserker) differs from the rev7=rev6 grab (`cg_check_9600`/`st_rev6_check.png`) by **71 px at bbox (84,102)-(100,109)** only (a small cursor/hand glyph difference between the rev5 and rev6/rev7 grabs; the CHECK dialog and CLASS box "Berserker" are the same screen) → content valid, not a rev7 change.
- 01 (base 14-class grid, r5v1): base-ROM screen; not re-grabbed on rev7 (base class ids unchanged); it differs from `pdir\st_squire_grid.png` only in the class card/cursor (Soldier vs Squire).

## Check 4 — class-change path on rev7: PASS

State: `pdir\stB.state9` (stats 999 + emblems so classes 60–63 are allowed), replays from `pdir` (`st_rev6_grid`, `st_rev6_check`, `p_tm1`, `p_tm2`), `--frames 9000/9600/9200/9900` → targets 69000/69600/69200/69900.
- `cg_grid_9000.png` (`st_rev6_grid.replay`, target 69000): class grid opens, cursor on the Berserker slot, CLASS box **"Berserker"**, top card Soldier; identical to rev6 `st_rev6_grid.png`.
- `cg_check_9600.png` (`st_rev6_check.replay`, target 69600; grid moves + A at 69100 = open CHECK): **`CHECK  Change character's class?`** Yes/No, CLASS box **"Berserker"**, grid behind; identical to rev6 `st_rev6_check.png`.
- `cg_tm1_9200.png` (`p_tm1.replay`, target 69200; grid moves + DOWN at 68500 to Templar + A at 68800 = open CHECK): CHECK dialog with CLASS box **"Templar"** (cursor moved from Berserker to Templar); identical to rev6/rev5 `tm1.png` (= repo 03).
- `cg_tm2_9900.png` (`p_tm2.replay`, target 69900; `p_tm1` + A at 69300 = Yes): **class changed to Templar** — top card reads **"Templar"** (name under "Alphonse"), CLASS box "Templar", stats 999; identical to `tm2.png` (= repo 04). Memory dump at 69900 (`qa\out\cg_tm2.mem`, EWRAM at file offset 0, unit at 0x02000030 → offset 0x30): **unit+0x50 = 61 (0x3D = Templar)**; before the change (cg_grid/cg_check/cg_tm1) unit+0x50 = 1 (Soldier).
- Allowed-class list in EWRAM at 0x9FB8..0x9FC9 (18 entries, read from all four dumps): `01 03 05 07 09 0b 0d 0e 11 13 16 00 00 00 3c 3d 3e 3f` = [1,3,5,7,9,11,13,14,17,19,22,0,0,0,**60,61,62,63**] → 18 allowed slots, the four new classes 60–63 present. (The "count 0x573F" offset from the earlier notes did not reproduce as a count in rev7 dumps; the allowed list above is the direct evidence.)
- Names "Templar" and "Berserker" (and "Soldier") render correctly on rev7; no name regression from the char-name pool move. "Spellblade"/"Archmage" were not individually put under the cursor in this session (see Inconclusive).

## Check 5 — oddities / regressions

- No crash, hang, or timeout in any headless run (4 batches: 26 + 6 + 2 + 2 jobs, plus 6 early probes; all `rc=0`, ~17–42 s per run). No leftover `KnightOfLodisRecomp` process after the runs.
- Help cards: the game's shop help box is a fixed 2-line card; for the new items 197–199 it shows the first two lines of our text (16, 22, 23), plus the item name in the list; stat lines and "New accessory." are only visible in the model and in the recomp's own second-screen card (21). Same as rev6's 192–196 (13, 14) → not a new issue, but README/help-text expectations should not assume the whole text is visible at the shop.
- `08` and `14` of the existing screenshots no longer match rev7's accessories list (superseded by 15; 14's list area shows the new rows) — the rest of 01–14 remain valid (see Check 3).
- The recomp's shop item box (tap a face in the second screen) computes `INT +4 / Spell DEF +4 / Move −7` for Frost Orb vs Leather Hat in slot 3; stats/price/icons are present, only the item **name** is blank (Check 2). Note the recomp's tap-to-equip-slot flow lets an accessory go in any slot (`item_slot_takes`, `kol_unit_data.cpp:2770`, category 5), so tapping slot 3 means "replace Leather Hat" — that is the recomp's pre-existing design, not a rev7 behaviour.
- README (mod) says "Not exercised: sell tab, second stock tier, equipping new items" — the same limits apply here; those were not exercised.
- Bought Frost Orb stock counter 0/1 is the shop's stock line; the party item bag/inventory screen was not opened.

## Inconclusive / not verified

- Frost Orb in the **unit sheet / item bags** UI (not opened; only shop counter 0/1 and funds −2800 verified). The 2nd-screen item box (19) is the closest recomp "sheet" evidence.
- "Spellblade" (60) and "Archmage" (63) names were **not** individually shown under the cursor on rev7; evidence for them: present in the 18-entry allowed list (0x3c..0x3f), the rev7 class-grid/CHECK/after screens are pixel-identical to rev6's, and repo 02–04 come from the earlier rev5 check. The class-name rendering for 60–63 in rev6 was already verified (lead); no rev7 regression seen for 61/62 ("Templar"/"Berserker").
- Repo `01` base grid not re-grabbed on rev7 (base ROM unchanged; class ids 1–26 unchanged).
- Storm Crest/Ember Crest **purchase** not run (only Frost Orb); their prices (3000) were read from the GOTH box; their help cards were opened (22, 23). Stock counter for them remained 0/0.
- No graphical/interactive (windowed) run was attempted; everything was headless `--dump-png`/`KOL_LIST_DUMP` evidence.

## Deliverables

- Screenshots added to `C:\Users\Matheus\Documents\DeepSeek\Projects\KnightOfLodisRecomp\mods\NewClassesAndItems\screenshots\` (01–14 untouched):

| file | source (`qa\out\…`) | size | sha256 |
|---|---|---|---|
| 15-shop-accessories-new-items.png | tab3_4500.png | 240×160, 115433 B | `8dc5a43c5bb0819d076b4a8333399c232e05ec8ad2f415f540cba509ace5f769` |
| 16-help-frost-orb.png | help_frost_4900.png | 240×160, 115433 B | `c9028951f8528b6bcddd8121730cf4e0395a9ad14a7cdd57851801c2ed84cf15` |
| 17-buy-frost-orb.png | buy_frost_a_5600.png | 240×160, 115433 B | `428bcce68d896f498f26523b92ca3e64e914dcdd883d2ba1558e3658d384e83b` |
| 18-after-buy-frost-orb.png | buy_frost_b_6800.png | 240×160, 115433 B | `708217897f084ff7a98487dd453c646584e3e5d4f8b92b284b0febcd707e8e12` |
| 19-recomp-item-box-frost-orb-name-blank.png | ld\tapF2b_64601.png | 248×216, 8407 B | `b7648ac282e246d29dd04f31b4957f2c9f0737bca3954a77de429cbbcd72fa5e` |
| 20-recomp-item-box-sages-ring-for-comparison.png | ld\tapS2b_64601.png | 248×216, 8793 B | `de09355e5afac9b9410fdb0e98a5dd8283b8431d698cd9f47ae65e5e8800e513` |
| 21-recomp-2nd-screen-help-frost-orb-full-text.png | ld\helpf_64304.png | 248×216, 7221 B | `a1e604c1554caec97be5e7b339b0630de6f53a1334f7af13e76ed9f68d5d4fad` |
| 22-help-storm-crest.png | help_storm_4900.png | 240×160, 115433 B | `bb35d448b2fc886a26cfffdc886fe8cb7ffce16e218f04b8ac7694bc69c2ff46` |
| 23-help-ember-crest.png | help_ember_4900.png | 240×160, 115433 B | `222bea60f7b1b1a721d6590f04bb9e6a6819107cca911fffa0a18496d1813a3f` |
| 24-after-buy-dialog-funds-997199.png | buy_frost_a_6100.png | 240×160, 115433 B | `6c0d2304a6fe24581c1b0ca30495b0099e65876de1941323f534697d9bdfde89` |

- Scratch: harness `tools\qa\rev7-1.5.0\{run.py, gen_table.py, gen_jobs4.py, jobs2..5.json, table.md}`; replays `tools\qa\replays\`; outputs `build\qa\1.5.0\out\` (`*.png`, `ld\*`, `cg_*.mem`, `cg_*.txt`); data dirs `build\qa\1.5.0\data\`; r6 reference images `build\qa\1.5.0\ref\r6-shop\`; this report `docs\qa\1.5.0-mod\QA.md`.
