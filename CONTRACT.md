# Knight of Lodis Mod Studio — internal contract

Local web app for editing the USA ROM's **class** and **item** data (edit any vanilla class/item,
or create new ones) and building a data-only patch (IPS/BPS) the KoL Recomp loader accepts.

- `engine.py` — pure Python (stdlib only): read a stock ROM into the editable **model**, build a
  model back into a patched ROM + `.ips` + `.bps` + report, render item icons. Owner: `patch`.
- `studio.py` — stdlib HTTP server + launcher + installer. Owner: lead.
- `ui/` — single-page front end (vanilla HTML/CSS/JS, no CDN, offline). Owner: `ui`.

The base ROM is the USA ROM, sha1 `85a46320a31f16f5c6dda27fc094edd078dbe43d`, 8 MiB.
All edits are **data-only**: the game's mod loader refuses patches that touch code bytes.

## Model

```json
{
  "schema": 1,
  "classes": { "0": ClassRec, ... "84": ClassRec },
  "items":   { "0": ItemRec,   ... "196": ItemRec },
  "stock":   { "0": [item ids...], "13": [...], "16": [...], "25": [...], "31": [...], "39": [...] }
}
```

`classes` always has 85 keys (0..84). Slots **60, 61, 62, 63** are the only slots that may hold a
created class (`new: true`); the other 81 are vanilla. `items` always has 197 keys (0..196). Slots
**192..196** are the only slots that may hold a created item (`new: true`); 0..191 are vanilla.
When a slot is empty (vanilla 60..63 are placeholder rows, vanilla 192..196 are garbage bytes)
the UI treats the record as "empty slot" (engine still returns a record with `new:false`;
name text will be `None`/"(empty)" — engine decides, see below).

`stock` is the **item shop stock** (T1 table): key = tier (hex string without 0x: "0", "13",
"16", "25", "31", "39"), value = ordered list of item ids offered from that tier on. Vanilla:
`{"0":[1,50,71,82,91,112,124,125,165,169,175,176],"13":[2,27,34,79,126,191],
"16":[28,40,46,59,67,72,92,166,170],"25":[80,113,138,144,145],"31":[3,60,99,127,167,171],
"39":[139]}`. Tier 0 = every shop (Solea), higher tiers appear as the shop level rises.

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
`kStripText[NN]` (src/kol_unit_data.cpp:159-370; NN = strip index) with `name_is_strip: true`.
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
- New class is added to the class-change grid: ids appended to the odd & even candidate lists,
  both tabs' counts become 14+N, and to screen-15 group 7 (g7 list = [30,31,74] + new ids, count
  3+N). Applies when at least one new class exists; otherwise the grid/g7 regions are untouched.
- New item: row at `0x08616F60 + 36*slot` = **template row copy**, then `nid` → next free name
  id, price, help id, kind, category, weight, phys, spell, str, int, agi, def_pct, elem_res.
- Name ids for new content: `[345, 354, 424, 469, 295, 329, 353, 366, 427]`, allocated in order:
  new classes (ascending slot) first, then new items (ascending slot). Max 4+5 = 9.
- Help ids for new content: `[384 + k]` (384..392), same order: new classes then new items.
- Names: new/changed name text → string written in the tail free space (free region
  `0x087D6A2E..0x08800000` confirmed all zero in stock ROM); the pointer at
  `0x08623678 + 4*nid` is set. Unchanged names are left alone.
- Helps: if any help text differs from vanilla or there is new content, **relocate help bank1**
  to the tail (table 512 u16 + `FF FF` + old text blob verbatim + appended new/edited entries;
  offsets = `0x402 + position_in_blob`; must stay `< 0x10000`). Retarget the 18 literal-pool words
  (see BUILD.md §Help: 0x0802B260, 0x0802B330, 0x08043D5C, 0x08044C30, 0x08046DB0, 0x0805FB94,
  0x08079564, 0x0807A608, 0x0807B67C, 0x0807C9AC, 0x0807DF78, 0x081281B0, 0x0812929C,
  0x0812C1FC, 0x08132F9C, 0x08135120, 0x081351B4, 0x081356C8 — engine should verify each word
  == 0x0874B6DC on the stock ROM). If nothing changed in helps and no new content: untouched.
- Stock: if `stock` equals the vanilla mapping (same groups, same order) and no new item is
  listed in it → T1/T2/8-list untouched. Otherwise relocate T1 (with the model's groups/order),
  T2 & the 8-item list, and retarget their pool words (BUILD.md §T1/T2/8-list: T1 words at
  0x08130E98, 0x08131284, 0x081316D0, 0x081317D8, 0x08131854; 8-list at 0x08130F64, 0x08131294,
  0x081313C4; T2 at 0x081316CC, 0x08131850).
- Tail layout (all zero in stock ROM; matches the validated rev6 layout so a rev6-equivalent
  model rebuilds the rev6 ROM byte-for-byte):
  names @0x087D7000 (0x200), T2 @0x087D7200 (140 B), 8-list @0x087D7300 (8 B), odd list
  @0x087D7420 (36 B), even list @0x087D7440 (36 B), g7 p1 @0x087D7460, g7 p2 @0x087D7480
  (u16 lists, 14 B each), T1 @0x087D7500 (≤ 0x1000), help bank1 @0x087E0000 (≤ 0x10000).
  All < 0x08800000. (Golden test: the rev6-equivalent model must rebuild patched ROM sha1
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
  for the last page); entry starts `21 00`, ends `0xFF` (build_final.py `enc_help_*`).
  Engine validates and returns clear `errors` for bad chars/overlong lines.

### Engine API (exact)

```python
BASE_SHA1 = "85a46320a31f16f5c6dda27fc094edd078dbe43d"
FREE_NIDS = [345, 354, 424, 469, 295, 329, 353, 366, 427]
NEW_CLASS_SLOTS = [60, 61, 62, 63]
NEW_ITEM_SLOTS = [192, 193, 194, 195, 196]
NEW_HELP_IDS = [384, 385, 386, 387, 388, 389, 390, 391, 392]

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
    # 64x64 RGBA PNG (16x16 icon scaled x4, nearest). Icon = picture index item_id:
    # header 0x08724208: u16 size 0x1A0; palette bank = u16[hdr+4+pic*2] >> 4; tiles =
    # hdr+0x1A0+pic*128 (128 B, 4bpp, 16x16, 2 tiles); colour i from palette at
    # 0x0861E288 + bank*32 + i*2 (BGR555 -> RGB888); colour 0 transparent alpha 0.
def template_classes(rom: bytes) -> list[int]   # valid clone templates (non-sparse classes)
def template_items(rom: bytes) -> list[int]     # valid item clone templates (1..191, name != None)
```

`build` must be deterministic (same model → same ROM/patch bytes), never write code bytes, and
validate that every changed range is one of the allowed data regions / pool words listed above.
Engine errors must be human-readable (they are shown in the UI).

## HTTP API (studio.py)

All JSON unless noted. Errors: `{"ok": false, "error": "..."}` with HTTP 200 (keep it simple).

- `GET /` → `ui/index.html`; `/app.js`, `/style.css` static; `/api/icon/<id>.png` → icon PNG.
- `GET /api/health` → `{"ok": true, "version": "..."}`
- `GET /api/rom/auto` → `{"candidates": [{"path","sha1","ok"}...]}` (search order below)
- `POST /api/rom` body `{"path": "..."}` → `{"ok", "rom": {"path","sha1"}, "model": {...}}`
  (matches path against auto candidates when `path` omitted; verifies sha1; on failure
  `{"ok": false, "error"}`).
- `POST /api/rom/upload` raw ROM bytes (application/octet-stream) → same as above (saved to
  `data/totkol.gba`).
- `POST /api/build` body `{"model": {...}}` → `{"ok", "errors": [...], "model_ok": bool,
  "report": {...}}` (no artifact bytes in JSON; artifacts written to
  `out/<base>.ips|.bps|.gba|report.txt`; the same report is returned).
- `POST /api/install` body `{"model": {...}, "name": "MyMod"}` → builds, copies `.ips` to
  `%APPDATA%\KnightOfLodisRecomp\mod\<name>.ips` (moves any other files in that folder to
  `mod\disabled\`), returns `{"ok", "install_path", "moved": [...], "report"}`.
- `GET /api/download/<ips|bps|rom|report>` → last build's file (Content-Disposition attachment).
- `GET /api/projects` → `{"projects": ["name", ...]}`; `POST /api/projects/<name>` body
  `{"model": {...}}`; `GET /api/projects/<name>` → `{"model": {...}}`; `DELETE`.
  (`autosave` is written by `build`).

## UI (ui/)

Single page, offline, dark theme, no external resources. Tabs/sections:
**Classes**, **Items**, **Shop stock**, **Build & Install**; header: app title, ROM status,
project actions (New / Open / Save as).
- Classes: searchable list of the 85 slots (slot 60–63: "Create class…" when not `new`), editor
  for the selected class: name, help (textarea; line-length hint + char counter), appearance
  dropdown (`art_class`), tree, flags (hex + "selectable in class change" note), race,
  requirements (hp/mp/str/int/agi + extra_a/extra_b/pre_a/pre_b), growth table (5 rows:
  base + per-level), combat fields. Buttons: Create in empty slot (template picker), Delete new
  class, Reset to vanilla. New classes badge "NEW".
- Items: searchable list of 197 slots (192–196: "Create item…" when not `new`), icon preview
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

`%APPDATA%\KnightOfLodisRecomp\totkol.gba`, `tools\kol_studio\data\totkol.gba`,
`%USERPROFILE%\Documents\Recomp\roms\GBA\*.gba`, `%USERPROFILE%\Downloads\*.gba`,
`%USERPROFILE%\Downloads\**\*.gba`, `%APPDATA%\KnightOfLodisRecomp\japan\*.gba`,
game folder searched at `C:\Users\Matheus\Games\KnightOfLodisRecomp\**\totkol.gba` if present
(only candidates whose sha1 is the base ROM are marked ok; others listed with their sha1).
