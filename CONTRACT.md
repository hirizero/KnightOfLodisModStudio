# Knight of Lodis Mod Studio — internal contract

Local web app for editing the USA ROM's **class** and **item** data (edit any vanilla class/item,
or create new ones) and building a data-only patch (IPS/BPS) the KoL Recomp loader accepts.

- `engine.py` — pure Python (stdlib only): read a stock ROM into the editable **model**, build a
  model back into a patched ROM + `.ips` + `.bps` + report, render item icons. Owner: `patch`.
- `studio.py` — stdlib HTTP server + launcher + installer. Owner: lead.
- `ui/` — single-page front end (vanilla HTML/CSS/JS, no CDN, offline). Owner: `ui`.

The base ROM is the USA ROM, sha1 `85a46320a31f16f5c6dda27fc094edd078dbe43d`, 8 MiB.
All edits are **data-only**: no instruction byte is ever written. The build writes data tables and
retargets the literal pointer words the game reads in its code pools (28 data words, 112 B, when
the help/T1/T2/8-list tables move); the recompiler's code check accepts those data words as data,
which is why the loader reports `no code touched`.

## Model

```json
{
  "schema": 1,
  "classes": { "0": ClassRec, ... "84": ClassRec },
  "items":   { "0": ItemRec,   ... "199": ItemRec },
  "stock":   { "0": [item ids...], "13": [...], "16": [...], "25": [...], "31": [...], "39": [...] }
}
```

`classes` always has 85 keys (0..84). Slots **60, 61, 62, 63** are the only slots that may hold a
created class (`new: true`); the other 81 are vanilla. `items` always has 200 keys (0..199). Slots
**192..199** are the only slots that may hold a created item (`new: true`); 0..191 are vanilla.
When a slot is empty (vanilla 60..63 are placeholder rows, vanilla 192..199 hold the JP name
text, which is not item data) the UI treats the record as "empty slot" (engine still returns a
record with `new:false`; the name text is whatever the bytes decode to — engine decides, see
below).

`stock` is the **item shop stock** (T1 table): key = tier (hex string without 0x: "0", "13",
"16", "25", "31", "39"), value = ordered list of item ids offered from that tier on. Vanilla:
`{"0":[1,50,71,82,91,112,124,125,165,169,175,176],"13":[2,27,34,79,126,191],
"16":[28,40,46,59,67,72,92,166,170],"25":[80,113,138,144,145],"31":[3,60,99,127,167,171],
"39":[139]}`. Tier 0 = every shop (Solea), higher tiers appear as the shop level rises.

**Unknown fields are errors, not silently ignored.** An unrecognised key anywhere the engine
reads the model — the top level, a class or item record, `stock`, `req`, `growth`, `combat` — is
rejected; the build returns `ok` false with an error naming the field and the allowed keys
(for example `unknown field 'zzz' in the model (allowed: schema, classes, items, stock)`). The
model's fields are the ones documented in this section (top level `schema`, `classes`, `items`,
`stock`; the ClassRec, ItemRec, `req`, `growth`, `combat` keys listed below; stock tiers `0`,
`13`, `16`, `25`, `31`, `39`). Two additions to what the records below show: (1) informational
keys are allowed and ignored by the engine, emitted by `default_model()` and preserved by the
editor — ClassRec may also carry `base`, `variant_of`, `counterpart`, `help_editable`; ItemRec
may also carry `id`, `name_is_strip`, `help_id`, `help_editable`; (2) keys starting with `_`
are ignored everywhere (the editor uses them for UI state). A stock key that is not a tier
keeps its own message: `stock: bad tier 'x'; tiers are 0, 13, 16, 25, 31, 39`.

### ClassRec

```json
{
  "id": 1, "new": false,
  "name": "Soldier", "name_is_strip": false,
  "help": "The basic class where all characters begin learns...\n...", "help_id": 1,
  "template": null,              // new classes: vanilla class id whose row is cloned
  "tree": 1,                     // 1 male, 2 female, 3 both        (class +0x08)
  "flags": 7,                    // u16 +0x18; bit 0x0004 = selectable in class change
  "race": 1,                     // +0x0A (1 human)
  "art_class": 1,                // class id whose art triple (+0x10/+0x12/+0x14) is used
  "req": { "hp": 0, "mp": 0, "str": 0, "int": 0, "agi": 0,
           "extra_a": 1, "extra_b": 0, "pre_a": 0, "pre_b": 0 },
  "growth": { "hp": [130, 8], "mp": [8, 2], "str": [24, 4], "int": [12, 4], "agi": [20, 5] },
  "combat": { "dmg_taken": 100, "resist": [100,100,100,100,100,100],
              "innate": 5, "weapon_power": 55, "x55": 55, "x56": 0 }
}
```

Map: `tree`→+0x08, `flags`→+0x18 u16, `race`→+0x0A, `art_class`→art triple (+0x10,+0x12,+0x14)
copied from that class's record, `req.hp`→+0x1E u16, `req.mp`→+0x20, `req.str`→+0x21,
`req.int`→+0x22, `req.agi`→+0x23, `req.extra_a`→+0x24, `req.extra_b`→+0x25, `req.pre_a`→+0x1C,
`req.pre_b`→+0x1D, `growth.{hp,mp,str,int,agi}` = `[base, growth]` pairs → +0x42..+0x4B in that
order, `combat.dmg_taken`→+0x4C, `combat.resist[0..5]`→+0x4D..+0x52, `combat.innate`→+0x53,
`combat.weapon_power`→+0x54, `combat.x55`→+0x55, `combat.x56`→+0x56.

`name` for a vanilla class whose name is a bitmap strip (`0x81 NN`): engine returns the text from
`kStripText[NN]` (in the stock recomp's source, `src/kol_unit_data.cpp`; not part of this
repository) with `name_is_strip: true`.
`help` is decoded text, lines separated by `\n` (page = 2 lines). If an undecodable code appears,
engine marks `help_editable: false` (UI shows a warning). Unedited strings are never rewritten.

### ItemRec

```json
{
  "id": 13, "new": false,
  "name": "Oracion", "name_is_strip": false,
  "help": "One-handed weapon (Virtue)...", "help_id": 54,
  "template": null,              // new items: vanilla item id whose row is cloned
  "price": 4400,                 // +0x02 u16
  "kind": 1,                     // +0x06: 1 sword,2 katana,3 thrust,4 axe,5 hammer,6 fan,
                                 //   7 wand,8 spear,9 whip,10 bow,11 shield,12 armour,13 robe,
                                 //   14 helm,15 boots,16 accessory,17 consumable
  "category": 1,                 // +0x08 (item_category; 1..5)
  "weight": 7,                   // +0x0B
  "phys": 71,                    // +0x0C (weapon power / armour phys DEF)
  "spell": 0,                    // +0x0D (spell power; bug base)
  "str": 8, "int": 0, "agi": 0,  // +0x13,+0x14,+0x15
  "def_pct": 0,                  // +0x16 s8
  "elem_res": [0,0,0,0,0,0]      // +0x17..+0x1C s8
}
```
Item rows also carry bytes +0x07, +0x09, +0x0A, +0x0E..+0x12, +0x1D..+0x35 — engine keeps those
from the vanilla/template row (not in the model).

### New content rules

- New class: engine writes row at `0x08615228 + 0x58*slot` = **template row copy**, then applies:
  `nid` → next free name id, `+0x04..+0x07 = FF FF FF FF`, `+0x08 = tree`, `+0x09 = 0`,
  `+0x0A = race`, `+0x0B = slot`, `+0x0C = 0`, `+0x0D = 1`, `+0x0E = 0`, art triple from
  `art_class`, `+0x16 = 7`, `+0x17 = 7`, `+0x18 = flags`, `+0x19 = 0`, `+0x1C..+0x25` from
  `req`, `+0x30 = new help id`, `+0x42..+0x4B` from `growth`, `+0x4C..+0x56` from `combat`.
  (Template row supplies the remaining bytes: +0x1A/+0x1B, +0x26..+0x2F, +0x32..+0x41, +0x57.)
  Template should be a non-sparse class (base +0x09 == 0, weapon_power != 0), e.g. 1,3,5,7,9,
  11,13,14,15,16,17,18,19,21,22 (engine's `default_model` might expose `templates` list; UI can
  hardcode 1,3,5,7,9,11,13,14,15,16,17,18,19,21,22 plus 33,34,49... — engine validates:
  template id in 1..59, non-sparse).
- New class is added to the class-change grid: ids appended to the odd & even candidate lists
  (N = number of new classes, at most 4 → 14+N = 18 entries), both tabs' counts become 14+N, and
  to screen-15 group 7 (g7 list = [30,31,74] + new ids, count 3+N). Applies when at least one
  new class exists; otherwise the grid/g7 regions are untouched.
- New item: row at `0x08616F60 + 36*slot` = **template row copy**, then `nid` → next free name
  id, price, help id, kind, category, weight, phys, spell, str, int, agi, def_pct, elem_res.
- Name ids for new content: the nine `FREE_NIDS` `[345, 354, 424, 469, 295, 329, 353, 366, 427]`
  are used first, in order: new classes (ascending slot) then new items (ascending slot). When
  those are used up, further names take **name ids 489–1318** (`NAME_EXT_IDS = 830`, ids
  `489 + k`): each costs one 4-byte pointer in the freed `0x08623E1C` region and a string in the
  tail blob. The ids cannot run out in practice: at most 285 distinct names can be needed in one
  build (12 new entries + 273 shared-name splits) against 839 available (9 + 830); the build would
  refuse ("no free name id left") only if they ever did. Using any id ≥ 489 triggers the
  character-name pool relocation (below).
- Help ids for new content: the 26 `NEW_HELP_IDS` — `384..399, 230, 238, 246, 254, 291..296` —
  same order: new classes then new items. Identical help texts share one id. If a new text needs
  an id and none is left, the build stops and names the entry; when an existing shared help id
  is edited alone and no spare is left, the build reports "help id N is shared and no spare help
  id is left".
- Names: new/changed name text → string written in the tail free space (free region
  `0x087D6A2E..0x08800000` confirmed all zero in stock ROM); the pointer at
  `0x08623678 + 4*nid` is set. Unchanged names are left alone.
- Name extension (only when some name id ≥ 489 is used): the 830-entry **character-name string
  pool** at `0x08623E1C` (5,820 B) is copied to the tail at `0x087F0000` (`TAIL_CHARNAMES`), all
  830 pointers at `0x086254D8` are retargeted to it, and the freed bytes (`0x08623E1C` on) are
  used as new name pointers, 4 bytes per id from 489 up (only the ids the model uses are
  written). The rest of the old pool stays in place, unreferenced.
- Helps: if any help text differs from vanilla or there is new content, **relocate help bank1**
  to the tail (table 512 u16 + `FF FF` + old text blob verbatim + appended new/edited entries;
  offsets = `0x402 + position_in_blob`; must stay `< 0x10000`). Retarget the 18 literal-pool words
  in the code region — data words the game reads, accepted by the recompiler's code check (see
  BUILD.md §Help: 0x0802B260, 0x0802B330, 0x08043D5C, 0x08044C30, 0x08046DB0, 0x0805FB94,
  0x08079564, 0x0807A608, 0x0807B67C, 0x0807C9AC, 0x0807DF78, 0x081281B0, 0x0812929C,
  0x0812C1FC, 0x08132F9C, 0x08135120, 0x081351B4, 0x081356C8 — engine should verify each word
  == 0x0874B6DC on the stock ROM). If nothing changed in helps and no new content: untouched.
- Stock: if `stock` equals the vanilla mapping (same groups, same order) and no new item is
  listed in it → T1/T2/8-list untouched. Otherwise relocate T1 (with the model's groups/order),
  T2 & the 8-item list, and retarget their pool words — likewise data words in the code region
  (BUILD.md §T1/T2/8-list: T1 words at
  0x08130E98, 0x08131284, 0x081316D0, 0x081317D8, 0x08131854; 8-list at 0x08130F64, 0x08131294,
  0x081313C4; T2 at 0x081316CC, 0x08131850).
- Tail layout (all zero in stock ROM; matches the validated rev6 layout so a rev6-equivalent
  model rebuilds the rev6 ROM byte-for-byte). Source of truth: the `TAIL_*` block in
  `engine.py`; every allocation is below `TAIL_LIMIT` `0x08800000`:
  - names at `TAIL_NAMES` `0x087D7000` (room to `0x087D7100`; overflow at `TAIL_NAME_OVERFLOW`
    `0x087D8000`)
  - grid candidate lists: odd `TAIL_ODD` `0x087D7100` (18 u16 = 36 B) and even `TAIL_EVEN`
    `0x087D7140` (18 u16 = 36 B) — the new classes are appended to both
  - shop stock: T2 `TAIL_T2` `0x087D7200` (140 B), 8-item list `TAIL_EIGHT` `0x087D7300`
    (8 B), T1 `TAIL_T1` `0x087D7500` (≤ 0x1000 B)
  - screen-15 group 7 lists: p1 `TAIL_G7_P1` `0x087D7460` (14 B; `TAIL_G7_P1_BIG`
    `0x087D7400` when more than 16 entries) and p2 `TAIL_G7_P2` `0x087D7480` (u16 lists)
  - help bank1 relocated at `TAIL_HELP` `0x087E0000` (≤ 0x10000 B)
  - character-name pool at `TAIL_CHARNAMES` `0x087F0000` (5,820 B = 0x16BC), written only when
    a name id ≥ 489 is used (its 830 pointers at `0x086254D8` are retargeted)
  (Golden test: the rev6-equivalent model must rebuild patched ROM sha1
  `098968c2500e34346bc7a0473491c06d24b483b8`; see `tests/rev6_model.json`.)
- Empty diff: if the model equals the vanilla model, `build` returns `ok: true`, `ips: null`,
  `bps: null`, `rom: stock`, `report.changed_bytes = 0` and a note "nothing changed".
- Grid/screen-15/table writes (only when new classes exist): odd/even lists (18 u16 each,
  `odd + new_ids`, `even + new_ids`), tab0 p1/p2 ptrs at 0x0860E2A8/0x0860E2AC, tab0 count u32 at
  0x0860E2B4 = 14+N; tab1 p1/p2 at 0x0860E2B8/0x0860E2BC (swapped), tab1 count u32 at 0x0860E2C4 =
  14+N; g7 p1/p2 ptrs at 0x0860E228/0x0860E22C, count u16 at 0x0860E230 = 3+N.
- `kind` for items: new items are cloned from the template (their `category`/`kind` come from it
  unless edited).
- Text encoding: **name** chars: A-Z→0x00-0x19, a-z→0x1A-0x33, 0-9→0x34-0x3D, space→0x89,
  `'`→0x46, terminator 0xFF; max 16 chars, no other chars allowed.
  **help** lines: A-Z, a-z, 0-9, space→0x89, `.`=0x40, `,`=0x41, `:`=0x42, `'`=0x46, `(`=0x47,
  `)`=0x48, `+`=0x4B, `-`=0x4C, `~`=0x4E; each line ≤ 32 chars; page = 2 lines: line1 + `0x88`
  + line2, page ends `0x8E 0x8A`; a single-line page is just the line + `0x8E 0x8A` (or `0x8D 0x8A`
  for the last page); entry starts `21 00`, ends `0xFF` (the stock build's `enc_help_*`; the
  stock recomp's `build_final.py` and its source are not part of this repository).
  Engine validates and returns clear `errors` for bad chars/overlong lines.

### Engine API (exact)

```python
BASE_SHA1 = "85a46320a31f16f5c6dda27fc094edd078dbe43d"
FREE_NIDS = [345, 354, 424, 469, 295, 329, 353, 366, 427]
NEW_CLASS_SLOTS = [60, 61, 62, 63]
NEW_ITEM_SLOTS = list(range(192, 200))          # 192..199
NEW_HELP_IDS = list(range(384, 400)) + [230, 238, 246, 254, 291, 292, 293, 294, 295, 296]  # 26 spare ids
NAME_COUNT = 489
NAME_EXT_IDS = 830                              # name ids 489..1318 (the freed character-name pool)
ITEM_COUNT = 200                                # 0..191 vanilla, 192..199 new-item slots

def load_rom(path: str) -> dict
    # {"ok": bool, "path": str, "sha1": str, "error": str|None}
def default_model(rom: bytes) -> dict
    # full model (see above) with every vanilla field filled in; new-content slots have
    # new:false and filled fields (they are "empty" in the UI — UI decides from slot id/new).
def build(rom: bytes, model: dict) -> dict
    # {"ok": bool, "errors": [str], "ips": bytes|None, "bps": bytes|None, "rom": bytes|None,
    #  "report": {"sha1_base","sha1_patched","ips_sha1","bps_sha1","changed_bytes",
    #             "ranges": [[addr,len],...], "writes": [{"addr","len","label"}],
    #             "new_classes":[ids], "new_items":[ids],
    #             "name_ids":{nid:text}, "help_ids":{hid:label}, "notes":[str]}}
def icon_png(rom: bytes, item_id: int) -> bytes
    # item_id 0..199. 64x64 RGBA PNG (16x16 icon scaled x4, nearest). Icon = picture index item_id:
    # header 0x08724208: u16 size 0x1A0; palette bank = u16[hdr+4+pic*2] >> 4; tiles =
    # hdr+0x1A0+pic*128 (128 B, 4bpp, 16x16, 2 tiles); colour i from palette at
    # 0x0861E288 + bank*32 + i*2 (BGR555 -> RGB888); colour 0 transparent alpha 0.
def template_classes(rom: bytes) -> list[int]   # valid clone templates (non-sparse classes)
def template_items(rom: bytes) -> list[int]     # valid item clone templates (1..191, name != None)
def class_chibi_png(rom: bytes, class_id: int) -> bytes|None
    # 16x32 class-change-grid figure (RGBA PNG); None for classes with no decoded sprite
```

`build` must be deterministic (same model → same ROM/patch bytes), never write code bytes, and
never write instruction bytes (it writes data tables and retargets the 28 literal pointer words
the game reads in its code pools — 112 B when the help/T1/T2/8-list tables move — which the
recompiler's code check accepts as data), and validate that every changed range is one of the
allowed data regions / pool words listed above. Engine errors must be human-readable (they are
shown in the UI).

## HTTP API (studio.py)

All `/api/...` JSON responses unless noted. Handler/validation errors are `{"ok": false, "error":
"..."}` with HTTP 200; an unknown path is 404 (plain text), a wrong method 405 (JSON under
`/api/`, plain text elsewhere), a POST without a JSON content type 415 plain text (except
`/api/rom/upload`, which takes `application/octet-stream` or JSON). Every response carries
`Cache-Control: no-store`. Requests are local-only: the `Host` header must be loopback (else
403), and writes (POST/DELETE) with a foreign `Origin` or `Sec-Fetch-Site` are rejected (403).

- Static: `GET /` and `/index.html` → `ui/index.html`; `/app.js`, `/style.css`; `/favicon.ico`
  → 204.
- `GET /api/health` → `{"ok": true, "version": "1.0", "base_sha1": ..., "rom_loaded": bool,
  "rom_path": str|None, "engine": "ok"|"missing: ...", "engine_file": ...}`
- `GET /api/rom/auto` → `{"ok": true, "candidates": [{"path","sha1","ok"}...]}` (search order
  below; `sha1`/`ok` are read for files that exist).
- `POST /api/rom` body `{"path": "..."}` (or `?path=...`; a bare filename matches an auto
  candidate) → loads that ROM, or the first `ok` auto candidate when `path` is omitted; returns
  the `load_rom_bytes` result (`{"ok": true, "rom": {"path","sha1"}, "model": {...}, ...}`); on
  failure `{"ok": false, "error"}` (`ROM file not found`, `no stock ROM found`, ...).
- `POST /api/rom/upload` raw ROM bytes (`application/octet-stream`; JSON content type passes the
  guard but the body is still the raw ROM bytes) → same response as `POST /api/rom`; a valid
  stock USA ROM is saved to `data/totkol.gba` (a refused upload leaves the stored copy
  untouched).
- `POST /api/build` body `{"model": {...}, "name": "MyMod"}` (`name` optional) → `{"ok",
  "errors": [...], "report": {...}, "name": ...}` (no artifact bytes in JSON; artifacts written
  to `out/<name>.ips|.bps|.gba|report.txt`; the report is the `engine.build` report).
- `POST /api/install` body `{"model": {...}, "name": "MyMod"}` (`name` optional) → builds (as
  above), copies the `.ips` to `%APPDATA%\KnightOfLodisRecomp\mod\<name>.ips` (the test
  override `KOL_STUDIO_APPDATA` redirects `%APPDATA%`), moves other `.ips`/`.bps`/`.ups` files
  in `mod\` to `mod\disabled\`, returns `{"ok", "install_path", "moved": [...], "mod_dir",
  "report", "name"}`.
- `GET /api/download/<ips|bps|rom|report>` → last build's file (Content-Disposition attachment;
  the kind may also be given as `?kind=`; `txt` is the report too); missing/no build → 404 plain
  text.
- `GET /api/icon/<id>.png` → 64×64 item-icon PNG (`engine.icon_png`); bad id or no ROM → 404
  plain text.
- `GET /api/class-sprite/<id>.png` → 16×32 class-chibi PNG (`engine.class_chibi_png`); a class
  with no decoded sprite or no ROM → 404 plain text.
- `GET /api/projects` → `{"ok": true, "projects": ["name", ...]}`; `POST
  /api/projects/<name>` body `{"model": {...}}` → `{"ok", "name", "saved_at"}`; `GET
  /api/projects/<name>` → `{"ok", "name", "saved_at", "model": {...}}`; `DELETE
  /api/projects/<name>` → `{"ok": true}` or error. (`autosave` is written by a build.)

## UI (ui/)

Single page, offline, dark theme, no external resources. Tabs/sections:
**Classes**, **Items**, **Shop stock**, **Build & Install**; header: app title, ROM status,
project actions (New / Open / Save as).
- Classes: searchable list of the 85 slots (slots 60–63: "Create class…" when not `new`), editor
  for the selected class: name, help (textarea; line-length hint + char counter), appearance
  dropdown (`art_class`), tree, flags (hex + "selectable in class change" note), race,
  requirements (hp/mp/str/int/agi + extra_a/extra_b/pre_a/pre_b), growth table (5 rows:
  base + per-level), combat fields. Buttons: Create in empty slot (template picker), Delete new
  class, Reset to vanilla. New classes badge "NEW".
- Items: searchable list of 200 slots (192–199: "Create item…" when not `new`), icon preview
  (`/api/icon/<id>.png`), editor: name, help, price, kind (labelled dropdown), category, weight,
  phys, spell, str/int/agi, def_pct, elem_res[6]; "Shop stock" tier select for this item
  (none / tier "0", "13", "16", "25", "31", "39"); Create (template picker), Delete, Reset.
- Shop stock: six tiers, each with its ordered item list (remove, change tier) + add item.
- Build & Install: Build patch (show report: OK, changed bytes, sha1s, notes; errors red),
  Install into game (shows path; explains mod folder), download .ips / .bps / patched .gba,
  brief instructions how to enable/remove the mod and where saves go.
- On load: `GET /api/rom/auto`; if a candidate is `ok`, auto-load it & show model; else show a
  "Choose ROM" panel with path input + file upload; New/Open/Save use `/api/projects`.
- Keep it robust: guard against unsaved-changes loss (a simple dirty flag + confirm on New/Open),
  show loading/disabled states while a build runs (~seconds).

## Auto-detect ROM candidates (studio.py)

`%APPDATA%\KnightOfLodisRecomp\totkol.gba`, `data\totkol.gba` (this folder),
`%USERPROFILE%\Documents\Recomp\roms\GBA\*.gba`, `%USERPROFILE%\Downloads\*.gba`,
`%USERPROFILE%\Downloads\**\*.gba` (first 40), `%APPDATA%\KnightOfLodisRecomp\japan\*.gba`, then
a `Games\**\totkol.gba` search under the user profile and `C:\Games` if present (only candidates
whose sha1 is the base ROM are marked ok; others are listed with their sha1).
