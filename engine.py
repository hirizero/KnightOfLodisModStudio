"""Knight of Lodis Mod Studio engine (stdlib only, Python 3.12).

Reads the stock USA ROM (``totkol.gba``, sha1 85a46320...) into an editable
model of its 85 class records, 200 item records and the item-shop stock;
builds a model back into a patched ROM + IPS + BPS + report (data bytes
only: the recomp's mod loader refuses patches that touch code), and renders
item icons as 64x64 RGBA PNGs (and the class-change grid chibi as a 16x32 RGBA PNG).
See CONTRACT.md.

Space: new classes can go in 4 unused rows (60-63), new items in 8 rows
(192-199), and names use 9 unused vanilla name ids plus the 830 ids
(489-1318) freed by relocating the character-name pool.  Everything the
studio builds is a data-only patch that works on the stock 1.5.0 program.

Offsets and encodings follow BUILD.md and the validated rev6 build
(``build_final.py``); the tail layout is the rev6 one.  Note: the odd/even
class-change lists live at 0x087D7100 / 0x087D7140 (an earlier draft of the
contract put them at 0x087D7420 / 0x087D7440, which would overlap and does
not match the rev6 ROM).

Layout (all addresses are ROM bus addresses; file offset = addr - 0x08000000):

    class rows   0x08615228 + 0x58*id     id 0..84; new classes: 60..63
    item rows    0x08616F60 + 36*id       id 0..191 vanilla, 192..199 new-item slots
    name ptrs    0x08623678 + 4*nid       nid 0..488
    help bank1   0x0874B6DC               512 u16 offsets, FFFF, text blob
    help bank2   0x0875976C               184 entries (ids 512..695)
    grid table   0x0860E2A8               per tab: p1, p2, sl, u32 count
    screen-15    g7 ptrs 0x0860E228/0x0860E22C, u16 count 0x0860E230
    T1 stock     0x086224E4               records {tier, item, 0, 0}, FFFF terminator
    T2 magic     0x0862258C               140 B (34 records + terminator)
    8-item list  0x08622584               magic-shop item ids, FF terminated
    tail         0x087D6A2E..0x08800000   free in the stock ROM; rev6 layout:
                 names 0x087D7000, odd 0x087D7100, even 0x087D7140,
                 T2 0x087D7200, 8-list 0x087D7300, g7 p1/p2 0x087D7460/0x087D7480
                 (p1 moves to 0x087D7400 when g7 has more than 16 entries),
                 T1 0x087D7500, help bank1 0x087E0000

The module never writes code bytes: every write is checked against the
allowed data regions below before a single byte is placed.

Model notes (engine decisions):
  * ``name`` / ``help`` are the decoded text; ``help_id`` is informational for
    vanilla records (the engine keeps the row's id unless the help text is
    shared with another record that keeps a different text, in which case the
    edited record gets a new help id from the unused ids 384..399, 230, 238,
    246, 254, 291..296; 26 in all).  Same for name ids: a record whose name id is shared
    (e.g. classes 50/51 "Swordmaster") gets a new id from FREE_NIDS when only
    it is renamed.
  * ``name_is_strip`` describes the vanilla record; edited/new names are
    always plain text.
  * ``art_class``: the class whose stock art triple (+0x10/+0x12/+0x14) the
    record uses; 0 means all-zero art.  Vanilla records default to the class
    itself (or the first class with the same triple).
  * help text = lines separated by "\n"; every 2 lines form one page in the
    game's help box (line 1 ends 0x88, line 2 ends 0x8E 0x8A; the last page
    ends 0x8D 0x8A).  A help written by the game with single-line pages in
    the middle (27 stock helps) keeps its lines but is re-paginated in pairs
    if it is edited.  Helps that contain runtime controls (figure / character
    name / escape codes) decode with {?} / {name} and ``help_editable: false``.
  * Name fonts: A-Z a-z 0-9 space ' - ; the help font also accepts
    ! ? & = " … plus the contract's . , : ' ( ) + - ~.
  * Unknown fields are validation errors.  The model holds only the keys in
    MODEL_KEYS; a class record only CLASS_KEYS; an item record only ITEM_KEYS;
    ``req`` / ``growth`` / ``combat`` only REQ_KEYS / GROWTH_KEYS / COMBAT_KEYS
    (see the constants below).  Build reports any other key as
    "unknown field ... (allowed: ...)" naming the field and its location, so a
    misspelled field cannot silently fall back to its default.  Keys starting
    with "_" are reserved for comments and are ignored at every level (the
    model, class/item records, req/growth/combat, stock, and the classes/items
    maps).  ``stock`` is a flat ``{tier: [item ids]}`` map: an unknown tier is
    reported as ``stock: bad tier ...``; ``name_ids`` / ``help_ids`` exist
    only in the build report (output), not in the model.
"""

import binascii
import hashlib
import struct
import zlib

# ── contract constants ──────────────────────────────────────────────────────
BASE_SHA1 = "85a46320a31f16f5c6dda27fc094edd078dbe43d"
ROM_BASE = 0x08000000
ROM_SIZE = 0x800000
SCHEMA = 1

FREE_NIDS = [345, 354, 424, 469, 295, 329, 353, 366, 427]
# New-class slots.  60..63 are unused "None" placeholder rows that are
# <= 0x3F, so the stock class-picture routine handles them and they work as
# data-only edits on the stock 1.5.0 program.
NEW_CLASS_SLOTS = [60, 61, 62, 63]
# New-item slots.  192..199 are the eight spare rows inside the stock item
# table (0x08616F60..0x08618A60); the stock 1.5.0 accessor reads them as
# made items (0xC8..0xCB) only when a mod does NOT write their names (which
# moves the name table); when the rows are written, the stock code reads them
# fine as ROM rows (icons 192..199 exist).
NEW_ITEM_SLOTS = list(range(192, 200))
# 26 unused help ids: the 16 dummy entries 384..399 and the 10 dummy entries
# 230, 238, 246, 254, 291..296.  (Vanilla class 75 uses 372 and several
# vanilla classes/items use 0, so those two dummies are NOT free.)  New
# classes take them in slot order first, then new items, then shared vanilla
# helps that had to be split.  A mod that needs more unique help texts than
# that has to share help cards (identical help texts share one help id).
NEW_HELP_IDS = list(range(384, 400)) + [230, 238, 246, 254, 291, 292, 293, 294, 295, 296]
# Stock 2nd help bank (help ids 0x200..0x2B7): read only, for showing help texts.
HELP_BANK2 = 0x0875976C
HELP_BANK2_COUNT = 184

# ── ROM tables ──────────────────────────────────────────────────────────────
CLASS_TABLE = 0x08615228
CLASS_STRIDE = 0x58
CLASS_COUNT = 85
ITEM_TABLE = 0x08616F60
ITEM_STRIDE = 36
ITEM_COUNT = 200                              # 0..191 vanilla, 192..199 new-item slots
NAME_PTRS = 0x08623678
NAME_COUNT = 489
# Name ids 489+ are the freed bytes of the character-name string pool that
# sits right after the name table (0x08623E1C..0x086254D8, 830 strings whose
# u32 pointer table is at 0x086254D8..0x086261D0, the game's kCharNames).
# When a name id >= 489 is used the build copies that pool to the tail and
# retargets all 830 pointers; the name pointers 489.. then live in the
# vacated bytes.  The original pool bytes are kept where they are (nothing
# points at them any more).
CHARP_POOL = 0x08623E1C
CHARP_PTRS = 0x086254D8
CHARP_COUNT = 830
TAIL_CHARNAMES = 0x087F0000
NAME_EXT_IDS = 830                            # ids 489..1318 (all of the freed pool)

T1_OLD = 0x086224E4
T2_OLD = 0x0862258C
T2_LEN = 0x8C
EIGHT_OLD = 0x08622584
T1_POOLS = [0x08130E98, 0x08131284, 0x081316D0, 0x081317D8, 0x08131854]
T2_POOLS = [0x081316CC, 0x08131850]
EIGHT_POOLS = [0x08130F64, 0x08131294, 0x081313C4]

OLD_HELP_BASE = 0x0874B6DC
OLD_HELP_TEXT = 0x0874BADE
OLD_HELP_END = 0x0875976C
HELP_POOLS = [0x0802B260, 0x0802B330, 0x08043D5C, 0x08044C30, 0x08046DB0,
              0x0805FB94, 0x08079564, 0x0807A608, 0x0807B67C, 0x0807C9AC,
              0x0807DF78, 0x081281B0, 0x0812929C, 0x0812C1FC, 0x08132F9C,
              0x08135120, 0x081351B4, 0x081356C8]

GRID_TABLE = 0x0860E2A8
GRID_ODD_OLD = 0x0860E234
GRID_EVEN_OLD = 0x0860E250
GRID_G7_OLD = 0x0860E1CE
G7_PTR1 = 0x0860E228
G7_PTR2 = 0x0860E22C
G7_COUNT = 0x0860E230
GRID_TAB0_P1 = 0x0860E2A8
GRID_TAB0_P2 = 0x0860E2AC
GRID_TAB0_COUNT = 0x0860E2B4
GRID_TAB1_P1 = 0x0860E2B8
GRID_TAB1_P2 = 0x0860E2BC
GRID_TAB1_COUNT = 0x0860E2C4

# rev6 tail layout (validated; all inside the free 0x087D6A2E..0x08800000)
TAIL_NAMES = 0x087D7000
TAIL_NAMES_END = 0x087D7100       # room before the odd list; overflow -> 0x087D8000
TAIL_ODD = 0x087D7100             # 18 u16 = 36 B
TAIL_EVEN = 0x087D7140            # 18 u16 = 36 B
TAIL_T2 = 0x087D7200              # 140 B
TAIL_EIGHT = 0x087D7300           # 8 B
TAIL_G7_P1 = 0x087D7460           # 14 B (rev6 position; used while g7 <= 16 entries)
TAIL_G7_P1_BIG = 0x087D7400       # g7 p1 when g7 has more than 16 entries (up to 48)
TAIL_G7_P2 = 0x087D7480           # 14 B (room up to 0x087D7500: 64 entries)
TAIL_T1 = 0x087D7500              # <= 0x1000 B
TAIL_NAME_OVERFLOW = 0x087D8000   # names that do not fit before the odd list
TAIL_HELP = 0x087E0000            # <= 0x10000 B
TAIL_LIMIT = 0x08800000

# unused help ids that may receive a reassigned vanilla help (see module notes)
HELP_REASSIGN_IDS = list(range(384, 400)) + [230, 238, 246, 254, 291, 292, 293, 294, 295, 296]

# ── strip names (kStripText, src/kol_unit_data.cpp:159-370) ─────────────────
STRIP_TEXT = [
    '"Firedrake Sword"',
    '"Sword of Tiamat"',
    '"Dragon Gem Sword"',
    '"Peridot Sword"',
    '"Needle of Light"',
    '"Earth Dragon Axe"',
    '"Bloody Cleaver"',
    '"Hammer of Tears"',
    '"Mystic Hammer"',
    '"Hyacinth Fan"',
    '"Gypsy Queen"',
    '"Scipplay\'s Staff"',
    '"Ripple\'s Staff"',
    '"Earth Javelin"',
    '"Osric\'s Spear"',
    '"Leviathan Mail"',
    '"Leather Whip"',
    '"Rapture Rose"',
    '"Thunder Bow"',
    '"Sandstorm Bow"',
    '"Composite Bow"',
    '"Tower Shield"',
    '"Dragon Shield"',
    '"Thunder Shield"',
    '"Flame Shield"',
    '"Saint\'s Shield"',
    '"Chocolate Shield"',
    '"Hard Leather"',
    '"Thunder Chain"',
    '"Flame Leather"',
    '"Earth Leather"',
    '"Saint\'s Garb"',
    '"Cursed Garment"',
    '"Heavy Armor"',
    '"Peregrine Mail"',
    '"Phoenix Mail"',
    '"Nathalork Mail"',
    '"Dragon Armor"',
    '"Grincer Coat"',
    '"Candy Armor"',
    '"Robe of the Wise"',
    '"Cloak of Oath"',
    '"Robe of Abyss"',
    '"Pure-White Dress"',
    '"Cloak of Authority"',
    '"Leather Hat"',
    '"Plumed Headband"',
    '"Sherwood Hat"',
    '"Winged Shoes"',
    '"Circlet of Wisdom"',
    '"Greasy Boots"',
    '"Forest Boots"',
    '"Ring of Flight"',
    '"Ring of Flotation"',
    '"Armlet of Agility"',
    '"Firedrake Ring"',
    '"Dragon Eyes"',
    '"Ring of the Dead"',
    '"Necklace of Resist"',
    '"Pearl Necklace"',
    '"Cassowary Feather"',
    '"Glass Pumpkin"',
    '"Sacrificial Doll"',
    '"Sacred Stone of Bliss"',
    '"Transferring Stone"',
    '"Healing Leaf"',
    '"Healing Seed"',
    '"Healing Salve"',
    '"Healing Essence"',
    '"Magic Leaf"',
    '"Magic Seed"',
    '"Magic Salve"',
    '"Magic Essence"',
    '"Revive Stone"',
    '"Savage Bugle"',
    None,  # null
    '"Reincarnation"',
    '"Sword Emblem"',
    '"Crown of Intellect"',
    '"Stone of Swiftness"',
    '"Tome of Discipline"',
    '"Urn of Chaos"',
    '"Mirror of the Gods"',
    '"Sorcerer\'s Cup"',
    '"Altar of Resurrection"',
    '"Dragon Tamer"',
    '"Beast Tamer"',
    '"Angel Knight"',
    '"Thunder Dragon"',
    '"Red Dragon"',
    '"Earth Dragon"',
    '"Blue Dragon"',
    '"Dragon Zombie"',
    '"Undead Soldier"',
    '"Undead Wizard"',
    '"Undead Knight"',
    '"Dark Stalker"',
    '"Hell Gigantes"',
    None,  # null
    '"??? (Unknown)"',
    '"Fallen Angel"',
    '"Sacred Demon"',
    None,  # null
    '"Ignis Fatuus"',
    '"Lightning Bow"',
    '"Thunder Arrow"',
    '"Magic Missile"',
    None,  # null
    '"Shuriken Barrage"',
    '"Pelting Fury"',
    '"Summon Darkness"',
    '"Thunder Flare"',
    None,  # null
    '"Magic Barrage"',
    '"Summon Golem"',
    '"Ray of Paralysis"',
    '"Molten Blade"',
    '"Petrifying Cloud"',
    '"Slumber Mist"',
    '"Poison Squall"',
    None,  # null
    '"Resurrection"',
    None,  # null
    '"Poignant Melody"',
    '"Fairy\'s Embrace"',
    '"Energy Transfer"',
    '"Maximum Heal"',
    '"Maximum Charge"',
    '"Maximum Restore"',
    '"Reincarnation"',
    '"Sage\'s Wisdom"',
    '"Enlightenment"',
    '"Summon Element"',
    '"Summon Tempest"',
    '"Harnella\'s Influence"',
    '"Zoshonel\'s Influence"',
    '"Berthe\'s Influence"',
    '"Grueza\'s Influence"',
    '"Thunder Breath"',
    '"Poison Breath"',
    '"Rotten Breath"',
    '"Petrifying Breath"',
    '"Strangling Tentacles"',
    '"Swallow\'s Daze"',
    '"Day of Reckoning"',
    '"Transmigration"',
    '"Dragon\'s Scale"',
    '"Animal Hunter"',
    '"The Pen and the Sword"',
    '"Gibe of Fallen Angel"',
    '"Philosopher\'s Stone"',
    '"Self Preservation"',
    None,  # null
    '"Vixen\'s Whisper"',
    '"Broken Heart"',
    '"Knight\'s Certificate"',
    '"Book of Initiation"',
    '"Heavenly Spirit"',
    '"Embodiment of Desires"',
    '"Archangel\'s Feather"',
    '"The Cycle of Life"',
    '"Mark of the Elite"',
    '"Lucky Soldier"',
    '"Mark of Valor"',
    '"Veteran Soldier"',
    '"Relix\'s Emblem"',
    '"Ripple\'s Emblem"',
    '"Grozz Nuy\'s Emblem"',
    '"Ostorea South"',
    '"Ostorea West"',
    '"Throne Room"',
    '"Angel\'s Headstone"',
    '"Hall of Conviction"',
    '"Garden of Memories"',
    None,  # null
    '"Seraph\'s Plume"',
    '"Sombra"',
    '"Branca"',
    '"Trueno"',
    '"Trevas"',
    '"Oceano"',
    '"The End of Summer"',
    '"After the Sunset"',
    '"The Last Battle"',
    '"Numida Chronology"',
    '"Epic of Tinea"',
    '"Cave Exploration"',
    '"Batraal Chronology"',
    '"Tundra Geology"',
    '"Southern Cross"',
    '"Armlet of Wisdom"',
    None,  # null
    None,  # null
    None,  # null
    None,  # null
    None,  # null
    None,  # null
    None,  # null
    None,  # null
    None,  # null
    None,  # null
    None,  # null
    None,  # null
    '"Sherwood Bow"',
    '"Earth Shield"',
    '"Divine Radiance"',
    '"Cursed Existence"',
    '"Hall of Corruption"',
    '"Lesser Daemon"',
]


# ── text code maps ──────────────────────────────────────────────────────────
_NAME_DEC = {}
for _i in range(26):
    _NAME_DEC[0x00 + _i] = chr(65 + _i)
    _NAME_DEC[0x1A + _i] = chr(97 + _i)
for _i in range(10):
    _NAME_DEC[0x34 + _i] = chr(48 + _i)
_NAME_DEC[0x89] = " "
_NAME_DEC[0x46] = "'"
_NAME_DEC[0x4C] = "-"
_NAME_ENC = {v: k for k, v in _NAME_DEC.items()}

_NAME_MAX = 16
_NAME_ALLOWED = "A-Z a-z 0-9 space ' -"

_HELP_DEC = {}
for _i in range(26):
    _HELP_DEC[0x00 + _i] = chr(65 + _i)
    _HELP_DEC[0x1A + _i] = chr(97 + _i)
for _i in range(10):
    _HELP_DEC[0x34 + _i] = chr(48 + _i)
_HELP_DEC.update({
    0x3E: "!", 0x3F: "?", 0x40: ".", 0x41: ",", 0x42: ":", 0x43: "&",
    0x46: "'", 0x47: "(", 0x48: ")", 0x4B: "+", 0x4C: "-", 0x4E: "~",
    0x4F: "=", 0x51: '"', 0x52: "\u2026", 0x89: " ",
})
_HELP_ENC = {v: k for k, v in _HELP_DEC.items()}
_HELP_LINE_MAX = 32
_HELP_ALLOWED = "A-Z a-z 0-9 space . , : ' ( ) + - ~ ! ? & = \" \u2026"


# ── small helpers ───────────────────────────────────────────────────────────
def _p16(v):
    return struct.pack("<H", v & 0xFFFF)


def _p32(v):
    return struct.pack("<I", v & 0xFFFFFFFF)


def _u16(rom, addr):
    return struct.unpack_from("<H", rom, addr - ROM_BASE)[0]


def _u32(rom, addr):
    return struct.unpack_from("<I", rom, addr - ROM_BASE)[0]


def _bytes(rom, addr, n):
    o = addr - ROM_BASE
    return bytes(rom[o:o + n])


def _s8(v):
    return v - 256 if v >= 128 else v


def _as_rom(rom):
    if isinstance(rom, (bytes, bytearray, memoryview)):
        return bytes(rom)
    raise ValueError("ROM must be bytes")


def _check_base(rom):
    """Return the stock ROM bytes or raise ValueError."""
    rom = _as_rom(rom)
    if len(rom) != ROM_SIZE:
        raise ValueError("ROM is %d bytes; the stock USA ROM is %d bytes" % (len(rom), ROM_SIZE))
    sha = hashlib.sha1(rom).hexdigest()
    if sha != BASE_SHA1:
        raise ValueError("ROM sha1 is %s, not the stock USA ROM (%s)" % (sha, BASE_SHA1))
    return rom


# ── text decode / encode ────────────────────────────────────────────────────
def _name_decode(rom, nid):
    """Decode a name id -> (text or None, is_strip)."""
    if not isinstance(nid, int) or not (0 <= nid < NAME_COUNT + NAME_EXT_IDS):
        return None, False
    ptr = _u32(rom, NAME_PTRS + 4 * nid)
    if not (ROM_BASE <= ptr < ROM_BASE + len(rom)):
        return None, False
    b = _bytes(rom, ptr, 48)
    if b and b[0] == 0x81:
        idx = b[1] if len(b) > 1 else -1
        if 0 <= idx < len(STRIP_TEXT) and STRIP_TEXT[idx] is not None:
            return STRIP_TEXT[idx], True
        return None, True
    out = []
    for c in b:
        if c == 0xFF:
            break
        out.append(_NAME_DEC.get(c, "?"))
    text = "".join(out)
    return (text if text else None), False


def _encode_name(name):
    """Encode a name -> (bytes or None, error or None)."""
    if not isinstance(name, str) or name == "":
        return None, "name is empty"
    if len(name) > _NAME_MAX:
        return None, "name is %d characters; the game's name field holds %d" % (len(name), _NAME_MAX)
    out = bytearray()
    for ch in name:
        c = _NAME_ENC.get(ch)
        if c is None:
            hint = ""
            if ch == '"':
                hint = ("; the stock quest-item names display in quotes because the game stores them as strip strings, "
                        "a custom name is plain text without quotes")
            return None, "name contains %r, which the game's name font cannot store (allowed: %s)%s" % (ch, _NAME_ALLOWED, hint)
        out.append(c)
    out.append(0xFF)
    return bytes(out), None


def _help_decode(rom, hid):
    """Decode a help id -> (text or None, editable)."""
    if not isinstance(hid, int) or hid < 0:
        return None, False
    if hid <= 0x1FF:
        base, idx = OLD_HELP_BASE, hid
    else:
        base, idx = HELP_BANK2, hid - 0x200
        if idx >= HELP_BANK2_COUNT:
            return None, False
    try:
        off = _u16(rom, base + 2 * idx)
    except Exception:
        return None, False
    if off == 0xFFFF or (base == OLD_HELP_BASE and off >= 0xE090):
        return None, False
    try:
        entry = _bytes(rom, base + off, 400)
    except Exception:
        return None, False
    if len(entry) < 4 or entry[0] == 0xFF:
        return None, False
    body = entry[2:]
    end = body.find(b"\xff")
    if end < 0:
        return None, False
    body = body[:end]
    lines = []
    cur = []
    line = []
    editable = True
    i = 0
    n = len(body)
    while i < n:
        c = body[i]
        if c == 0x80:            # figure placeholder + 1 arg byte
            line.append("{?}")
            editable = False
            i += 2
            continue
        if c == 0x81:            # escape code + 1 arg byte (renders nothing)
            editable = False
            i += 2
            continue
        if c == 0x87:            # character name placeholder + 1 arg byte
            line.append("{name}")
            editable = False
            i += 2
            continue
        if c == 0x88:            # end of line 1 of a page
            cur.append("".join(line))
            line = []
            i += 1
            continue
        if c in (0x8D, 0x8E) and i + 1 < n and body[i + 1] == 0x8A:   # page end
            cur.append("".join(line))
            line = []
            lines.extend(cur)
            cur = []
            i += 2
            if c == 0x8D:        # last page: anything after it is ignored
                break
            continue
        ch = _HELP_DEC.get(c)
        if ch is None:
            ch = "\ufffd"
            editable = False
        line.append(ch)
        i += 1
    if line or cur:
        cur.append("".join(line))
        lines.extend(cur)
    if not lines:
        return None, False
    return "\n".join(lines), editable


def _encode_line(line):
    out = bytearray()
    for ch in line:
        c = _HELP_ENC.get(ch)
        if c is None:
            return None, ch
        out.append(c)
    return bytes(out), None


def _encode_help(text):
    """Encode help text -> (entry bytes or None, [errors])."""
    if not isinstance(text, str):
        return None, ["help text is missing or not a string"]
    t = text.replace("\r\n", "\n").replace("\r", "\n")
    while t.endswith("\n"):
        t = t[:-1]
    if t == "":
        return None, ["help text is empty"]
    lines = t.split("\n")
    errs = []
    enc = []
    for i, ln in enumerate(lines, 1):
        if ln == "":
            errs.append("help line %d is empty; remove the blank line or add text" % i)
            enc.append(None)
            continue
        if len(ln) > _HELP_LINE_MAX:
            errs.append("help line %d is %d characters; the help box holds %d per line" % (i, len(ln), _HELP_LINE_MAX))
        b, bad = _encode_line(ln)
        if bad is not None:
            errs.append("help line %d: character %r is not in the game's help font (allowed: %s)" % (i, bad, _HELP_ALLOWED))
            enc.append(None)
        else:
            enc.append(b)
    if errs:
        return None, errs
    body = bytearray()
    npages = (len(enc) + 1) // 2
    for p in range(npages):
        page = enc[2 * p:2 * p + 2]
        end = b"\x8d\x8a" if p == npages - 1 else b"\x8e\x8a"
        if len(page) == 1:
            body += page[0] + end
        else:
            body += page[0] + b"\x88" + page[1] + end
    return b"\x21\x00" + bytes(body) + b"\xff", []


# ── stock-ROM snapshot ──────────────────────────────────────────────────────
class _Stock:
    """Facts read from the stock ROM that default_model() and build() share."""

    def __init__(self, rom):
        self.rom = rom
        self.class_rows = [_bytes(rom, CLASS_TABLE + CLASS_STRIDE * c, CLASS_STRIDE) for c in range(CLASS_COUNT)]
        self.item_rows = [_bytes(rom, ITEM_TABLE + ITEM_STRIDE * i, ITEM_STRIDE) for i in range(ITEM_COUNT)]
        self.art = {c: struct.unpack_from("<HHH", self.class_rows[c], 0x10) for c in range(CLASS_COUNT)}
        self.art_by_class = {c: t for c, t in self.art.items() if t != (0, 0, 0)}
        self.nid_class = [_u16_from(r, 0) for r in self.class_rows]
        self.nid_item = [_u16_from(r, 0) for r in self.item_rows]
        self.help_id_class = [_u16_from(r, 0x30) for r in self.class_rows]
        self.help_id_item = [_u16_from(r, 4) for r in self.item_rows]
        self.odd = list(struct.unpack_from("<14H", rom, GRID_ODD_OLD - ROM_BASE))
        self.even = list(struct.unpack_from("<14H", rom, GRID_EVEN_OLD - ROM_BASE))
        # Each class-change grid column pairs one male-tree class (the "odd"
        # list) with its female version (the "even" list): (1,2) (3,4) ...,
        # (13,15) Swordmaster/Valkyrie, (14,16) Dragoon/Siren, (17,18)
        # Warlock/Witch, (19,20), (22,21), (26,26), (27,28), (29,29).
        # Same-id columns (Lich 26, Ghost 29) have no counterpart class.
        self.pair = {}
        for a, b in zip(self.odd, self.even):
            if a != b and 0 < a < CLASS_COUNT and 0 < b < CLASS_COUNT:
                self.pair[a] = b
                self.pair[b] = a
        self.g7 = list(struct.unpack_from("<3H", rom, GRID_G7_OLD - ROM_BASE))
        self.t1 = {}
        i = T1_OLD
        for _ in range(256):
            b = _bytes(rom, i, 4)
            if b[0] == 0xFF and b[1] == 0xFF:
                break
            self.t1.setdefault(b[0], []).append(b[1])
            i += 4
        self.t2 = _bytes(rom, T2_OLD, T2_LEN)
        self.eight = _bytes(rom, EIGHT_OLD, 8)
        self.help_table = list(struct.unpack_from("<512H", rom, OLD_HELP_BASE - ROM_BASE))
        self.help_blob = _bytes(rom, OLD_HELP_TEXT, OLD_HELP_END - OLD_HELP_TEXT)
        self._help_cache = {}
        self.templates_c = [c for c in range(1, 60)
                            if self.class_rows[c][0x09] == 0 and _u16_from(self.class_rows[c], 0x54) != 0]
        self.templates_i = [i for i in range(1, 192) if _name_decode(rom, self.nid_item[i])[0] is not None]
        self.class_recs = [self._make_class(c) for c in range(CLASS_COUNT)]
        self.item_recs = [self._make_item(i) for i in range(ITEM_COUNT)]

    def help(self, hid):
        if hid not in self._help_cache:
            self._help_cache[hid] = _help_decode(self.rom, hid)
        return self._help_cache[hid]

    def _make_class(self, cid):
        row = self.class_rows[cid]
        nid = self.nid_class[cid]
        name, strip = _name_decode(self.rom, nid)
        hid = self.help_id_class[cid]
        htext, hed = self.help(hid)
        triple = self.art[cid]
        matches = [c for c in sorted(self.art_by_class) if self.art_by_class[c] == triple]
        art_class = cid if cid in matches else (matches[0] if matches else 0)
        # +0x09 = "variant of": rows 2,4,6,8,10,12,20 (and 28, 38, 39) are
        # aliases of the class they name; e.g. class 2 is the female Soldier
        # (tree 2, +0x09 = 1, no own stats). 0xFF marks the 64/65 placeholders.
        base = row[0x09]
        variant_of = base if (0 < base < CLASS_COUNT and base != cid) else None
        return {
            "id": cid, "new": False,
            "name": name, "name_is_strip": bool(strip),
            "help": htext, "help_id": hid, "help_editable": bool(hed),
            "template": None,
            "tree": row[0x08],
            "base": base,
            "variant_of": variant_of,
            "counterpart": self.pair.get(cid),
            "flags": _u16_from(row, 0x18),
            "race": row[0x0A],
            "art_class": art_class,
            "req": {
                "hp": _u16_from(row, 0x1E), "mp": row[0x20], "str": row[0x21],
                "int": row[0x22], "agi": row[0x23],
                "extra_a": row[0x24], "extra_b": row[0x25],
                "pre_a": row[0x1C], "pre_b": row[0x1D],
            },
            "growth": {
                "hp": [row[0x42], row[0x43]], "mp": [row[0x44], row[0x45]],
                "str": [row[0x46], row[0x47]], "int": [row[0x48], row[0x49]],
                "agi": [row[0x4A], row[0x4B]],
            },
            "combat": {
                "dmg_taken": row[0x4C], "resist": [row[0x4D + i] for i in range(6)],
                "innate": row[0x53], "weapon_power": row[0x54],
                "x55": row[0x55], "x56": row[0x56],
            },
        }

    def _make_item(self, iid):
        row = self.item_rows[iid]
        nid = self.nid_item[iid]
        name, strip = _name_decode(self.rom, nid)
        hid = self.help_id_item[iid]
        htext, hed = self.help(hid)
        return {
            "id": iid, "new": False,
            "name": name, "name_is_strip": bool(strip),
            "help": htext, "help_id": hid, "help_editable": bool(hed),
            "template": None,
            "price": _u16_from(row, 2),
            "kind": row[0x06], "category": row[0x08], "weight": row[0x0B],
            "phys": row[0x0C], "spell": row[0x0D],
            "str": row[0x13], "int": row[0x14], "agi": row[0x15],
            "def_pct": _s8(row[0x16]),
            "elem_res": [_s8(row[0x17 + i]) for i in range(6)],
        }


def _u16_from(row, off):
    return struct.unpack_from("<H", row, off)[0]


# ── public API: ROM / model ─────────────────────────────────────────────────
def load_rom(path):
    """Load a ROM file and check it is the stock USA ROM."""
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError as e:
        return {"ok": False, "path": str(path), "sha1": None, "error": "cannot read ROM: %s" % e}
    sha = hashlib.sha1(data).hexdigest()
    if len(data) != ROM_SIZE:
        return {"ok": False, "path": str(path), "sha1": sha,
                "error": "not the USA ROM: file is %d bytes (expected %d)" % (len(data), ROM_SIZE)}
    if sha != BASE_SHA1:
        return {"ok": False, "path": str(path), "sha1": sha,
                "error": "not the USA ROM: sha1 is %s (expected %s)" % (sha, BASE_SHA1)}
    return {"ok": True, "path": str(path), "sha1": sha, "error": None}


def default_model(rom):
    """Full editable model decoded from the stock ROM."""
    rom = _check_base(rom)
    st = _Stock(rom)
    return {
        "schema": SCHEMA,
        "classes": {str(r["id"]): r for r in st.class_recs},
        "items": {str(r["id"]): r for r in st.item_recs},
        "stock": {str(t): list(v) for t, v in sorted(st.t1.items())},
    }


def template_classes(rom):
    """Valid class clone templates: non-sparse vanilla classes 1..59."""
    return list(_Stock(_check_base(rom)).templates_c)


def template_items(rom):
    """Valid item clone templates: items 1..191 with a name."""
    return list(_Stock(_check_base(rom)).templates_i)


# ── build helpers ───────────────────────────────────────────────────────────
def _fail(errors):
    return {"ok": False, "errors": list(errors), "ips": None, "bps": None, "rom": None, "report": None}


def _allowed_write(addr, length):
    end = addr + length

    def inside(a, b):
        return a <= addr and end <= b

    if inside(CLASS_TABLE, CLASS_TABLE + CLASS_STRIDE * CLASS_COUNT):
        return True
    if inside(ITEM_TABLE, ITEM_TABLE + ITEM_STRIDE * ITEM_COUNT):
        return True
    if inside(NAME_PTRS, NAME_PTRS + 4 * NAME_COUNT):
        return True
    if inside(NAME_PTRS, CHARP_PTRS):          # extended name pointers (ids 489+)
        return True
    if inside(CHARP_PTRS, CHARP_PTRS + 4 * CHARP_COUNT):
        return True                            # retargeted character-name table
    if inside(G7_PTR1, G7_PTR1 + 12):          # g7 p1/p2 pointers + u16 count
        return True
    if inside(GRID_TABLE, GRID_TABLE + 0x30):  # 3 tabs x 16 B
        return True
    for p in T1_POOLS + T2_POOLS + EIGHT_POOLS + HELP_POOLS:
        if inside(p, p + 4):
            return True
    if inside(0x087D6A2E, TAIL_LIMIT):
        return True
    return False


class _Writes:
    def __init__(self):
        self.items = []

    def add(self, addr, data, label):
        data = bytes(data)
        if not data:
            return
        if not _allowed_write(addr, len(data)):
            raise RuntimeError("refusing write outside the allowed data regions: %08x..%08x (%s)" % (addr, addr + len(data), label))
        self.items.append((addr, data, label))


def _bps_num(n):
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n == 0:
            out.append(b | 0x80)
            return bytes(out)
        out.append(b)
        n -= 1


def _bps_patch(src, dst):
    """Literal-only BPS (same encoding as the rev6 final.bps)."""
    out = bytearray(b"BPS1")
    out += _bps_num(len(src)) + _bps_num(len(dst)) + _bps_num(0)
    i = 0
    n = min(len(src), len(dst))
    while i < n:
        if src[i] == dst[i]:
            j = i
            while j < n and src[j] == dst[j]:
                j += 1
            out += _bps_num(((j - i) - 1) << 2 | 0)          # SourceRead
            i = j
        else:
            j = i
            while j < n and src[j] != dst[j]:
                j += 1
            out += _bps_num((j - i - 1) << 2 | 1) + dst[i:j]  # TargetRead
            i = j
    if len(dst) > n:
        out += _bps_num((len(dst) - n - 1) << 2 | 1) + dst[n:]
    out += struct.pack("<I", zlib.crc32(src) & 0xFFFFFFFF)
    out += struct.pack("<I", zlib.crc32(dst) & 0xFFFFFFFF)
    out += struct.pack("<I", zlib.crc32(bytes(out)) & 0xFFFFFFFF)
    return bytes(out)


def _ips_patch(writes):
    """IPS from the sorted writes; each write split into <= 0x8000 B records."""
    out = bytearray(b"PATCH")
    for addr, data, _label in writes:
        off = addr - ROM_BASE
        i = 0
        while i < len(data):
            chunk = data[i:i + 0x8000]
            o = off + i
            out += bytes([(o >> 16) & 0xFF, (o >> 8) & 0xFF, o & 0xFF])
            out += struct.pack(">H", len(chunk)) + chunk
            i += len(chunk)
    out += b"EOF"
    return bytes(out)


# ── validation helpers ──────────────────────────────────────────────────────
def _rec(table, key):
    v = table.get(str(key))
    if v is None:
        v = table.get(key)
    return v


def _get_int(errs, where, obj, key, lo, hi, default):
    v = obj.get(key) if isinstance(obj, dict) else None
    if isinstance(v, bool) or not isinstance(v, int):
        errs.append("%s: %s must be a whole number %d..%d (got %r)" % (where, key, lo, hi, v))
        return default
    if not (lo <= v <= hi):
        errs.append("%s: %s is %d; allowed %d..%d" % (where, key, v, lo, hi))
        return default
    return v


def _get_list(errs, where, obj, key, n, lo, hi, default):
    v = obj.get(key) if isinstance(obj, dict) else None
    if not isinstance(v, (list, tuple)) or len(v) != n:
        errs.append("%s: %s must be a list of %d numbers %d..%d" % (where, key, n, lo, hi))
        return list(default)
    out = []
    for i, x in enumerate(v):
        if isinstance(x, bool) or not isinstance(x, int) or not (lo <= x <= hi):
            errs.append("%s: %s[%d] is %r; allowed %d..%d" % (where, key, i, x, lo, hi))
            out.append(default[i] if i < len(default) else 0)
        else:
            out.append(x)
    return out


def _sub(errs, where, obj, key):
    v = obj.get(key) if isinstance(obj, dict) else None
    if not isinstance(v, dict):
        errs.append("%s: %s must be an object" % (where, key))
        return {}
    return v


def _check_slot_keys(errs, table, count, what):
    seen = set()
    for k in table:
        if isinstance(k, str) and k.startswith("_"):
            continue  # a _-prefixed key is a comment, not a slot
        kk = None
        if isinstance(k, int) and not isinstance(k, bool):
            kk = k
        elif isinstance(k, str) and k.isdigit():
            kk = int(k)
        if kk is None or not (0 <= kk < count):
            errs.append("model.%s has an unknown slot %r" % (what, k))
        else:
            seen.add(kk)
    missing = [i for i in range(count) if i not in seen]
    if missing:
        shown = ", ".join(str(m) for m in missing[:8]) + (" ..." if len(missing) > 8 else "")
        errs.append("model.%s is missing slot(s): %s" % (what, shown))


# ── unknown-key checking ────────────────────────────────────────────────────
# What build() reads at each level of the model.  The informational keys that
# follow are never read by the engine, but default_model() emits them and the
# editor round-trips them, so they are part of the model shape:
#   id, name_is_strip  the record's slot and whether the vanilla name is a
#                      strip-encoded one (the engine derives both itself)
#   help_id            informational for vanilla records (see Model notes)
#   help_editable      false when the vanilla help cannot be edited
#   base, variant_of, counterpart   vanilla class metadata (default_model)
MODEL_KEYS = ("schema", "classes", "items", "stock")
CLASS_KEYS = (
    "new", "name", "help", "tree", "flags", "race", "art_class", "req",
    "growth", "combat", "template", "id", "name_is_strip", "help_id",
    "help_editable", "base", "variant_of", "counterpart",
)
ITEM_KEYS = (
    "new", "name", "help", "template", "price", "kind", "category", "weight",
    "phys", "spell", "str", "int", "agi", "def_pct", "elem_res", "id",
    "name_is_strip", "help_id", "help_editable",
)
REQ_KEYS = ("pre_a", "pre_b", "hp", "mp", "str", "int", "agi", "extra_a", "extra_b")
GROWTH_KEYS = ("hp", "mp", "str", "int", "agi")
COMBAT_KEYS = ("dmg_taken", "resist", "innate", "weapon_power", "x55", "x56")


def _check_keys(errs, obj, allowed, where=None):
    """Append an error for every key of obj that is not allowed.

    where is None for the top-level model; otherwise a location such as
    "class 5", "class 5: req" or "item 3".  Keys starting with "_" are
    reserved for comments and are always ignored.  Linear in len(obj).
    """
    for key in obj:
        if isinstance(key, str) and key.startswith("_"):
            continue
        if key in allowed:
            continue
        listing = ", ".join(allowed)
        if where is None:
            errs.append("unknown field %r in the model (allowed: %s)" % (key, listing))
        else:
            errs.append("%s: unknown field %r (allowed: %s)" % (where, key, listing))


# ── build ───────────────────────────────────────────────────────────────────
def build(rom, model):
    """Validate a model against the stock ROM and build the patch.

    Returns {"ok", "errors", "ips", "bps", "rom", "report"}; never raises.
    """
    try:
        return _build(rom, model)
    except Exception as e:  # a malformed model must never crash the server
        return _fail(["internal error: %s: %s" % (type(e).__name__, e)])


def _build(rom, model):
    errs = []
    if not isinstance(rom, (bytes, bytearray, memoryview)):
        return _fail(["base ROM must be bytes"])
    rom = bytes(rom)
    if len(rom) != ROM_SIZE:
        return _fail(["base ROM is %d bytes; the stock USA ROM is %d" % (len(rom), ROM_SIZE)])
    sha_base = hashlib.sha1(rom).hexdigest()
    if sha_base != BASE_SHA1:
        return _fail(["base ROM sha1 is %s, not the stock USA ROM (%s)" % (sha_base, BASE_SHA1)])
    if not isinstance(model, dict):
        return _fail(["model must be a JSON object"])
    if model.get("schema", SCHEMA) != SCHEMA:
        return _fail(["unsupported model schema %r; expected %d" % (model.get("schema"), SCHEMA)])
    _check_keys(errs, model, MODEL_KEYS)
    classes = model.get("classes")
    items = model.get("items")
    stock_in = model.get("stock")
    if not isinstance(classes, dict) or not isinstance(items, dict) or not isinstance(stock_in, dict):
        errs.append("model must have the objects: classes, items, stock")
        return _fail(errs)

    stock = _Stock(rom)
    # older projects (before the extra item slots 197..199 existed) lack
    # those slots: fill them with the stock records, which the build leaves
    # untouched while they are not marked new
    for s in range(192, 200):
        if s not in items and str(s) not in items:
            items[str(s)] = stock.item_recs[s]
    _check_slot_keys(errs, classes, CLASS_COUNT, "classes")
    _check_slot_keys(errs, items, ITEM_COUNT, "items")

    # ── shop stock ──────────────────────────────────────────────────────
    tiers = {}
    vanilla_tiers = {0, 13, 16, 25, 31, 39}
    for k, v in stock_in.items():
        if isinstance(k, str) and k.startswith("_"):
            continue  # a _-prefixed key is a comment, not a tier
        n = None
        if isinstance(k, bool):
            n = None
        elif isinstance(k, int):
            n = k
        elif isinstance(k, str):
            try:
                n = int(k, 0)
            except ValueError:
                n = None
        if n is None or n not in vanilla_tiers:
            errs.append("stock: bad tier %r; tiers are 0, 13, 16, 25, 31, 39" % (k,))
            continue
        if n in tiers:
            errs.append("stock: tier %d is given twice" % n)
            continue
        if not isinstance(v, list):
            errs.append("stock: tier %d must be a list of item ids" % n)
            continue
        got = []
        for x in v:
            if isinstance(x, bool) or not isinstance(x, int) or not (0 <= x < ITEM_COUNT):
                errs.append("stock: tier %d lists %r; item ids are 0..199" % (n, x))
                continue
            got.append(x)
        tiers[n] = got
    for t in sorted(vanilla_tiers):
        if t not in tiers:
            errs.append("stock: tier %d is missing (use [] for an empty tier)" % t)
    seen_items = {}
    for t in sorted(tiers):
        for iid in tiers[t]:
            if iid in seen_items:
                errs.append("stock: item %d is listed more than once (tiers %d and %d)" % (iid, seen_items[iid], t))
            else:
                seen_items[iid] = t

    # ── classes ─────────────────────────────────────────────────────────
    cls_data = []
    for cid in range(CLASS_COUNT):
        rec = _rec(classes, cid)
        where = "class %d" % cid
        if not isinstance(rec, dict):
            errs.append("%s: record is missing or not an object" % where)
            cls_data.append(None)
            continue
        _check_keys(errs, rec, CLASS_KEYS, where)
        is_new = rec.get("new", False)
        if not isinstance(is_new, bool):
            errs.append("%s: new must be true or false" % where)
            is_new = False
        if is_new and cid not in NEW_CLASS_SLOTS:
            errs.append("%s: only the new-class slots (60-63) may hold a new class" % where)
            is_new = False
        name = rec.get("name")
        if not isinstance(name, str) or name == "":
            errs.append("%s: name is missing" % where)
            name = ""
        else:
            # unedited vanilla names are never rewritten: they may be strip
            # strings (quoted quest names, longer than 16); only a new or
            # changed name has to fit the text name font and 16 chars
            if is_new or name != stock.class_recs[cid]["name"]:
                _, nerr = _encode_name(name)
                if nerr:
                    errs.append("%s: %s" % (where, nerr))
        help_text = rec.get("help")
        if not isinstance(help_text, str):
            errs.append("%s: help text is missing" % where)
            help_text = ""
        tree = _get_int(errs, where, rec, "tree", 1 if is_new else 0, 3, 1)
        flags = _get_int(errs, where, rec, "flags", 0, 0xFFFF, 0)
        race = _get_int(errs, where, rec, "race", 0, 255, 1)
        art_class = _get_int(errs, where, rec, "art_class", 0, 84, 0)
        if art_class != 0 and art_class not in stock.art_by_class:
            errs.append("%s: art_class %d has no artwork; use 0 (none) or a class 1..63" % (where, art_class))
        req = _sub(errs, where, rec, "req")
        _check_keys(errs, req, REQ_KEYS, where + ": req")
        pre_a = _get_int(errs, where, req, "pre_a", 0, 255, 0)
        pre_b = _get_int(errs, where, req, "pre_b", 0, 255, 0)
        hp = _get_int(errs, where, req, "hp", 0, 0xFFFF, 0)
        mp = _get_int(errs, where, req, "mp", 0, 255, 0)
        str_ = _get_int(errs, where, req, "str", 0, 255, 0)
        int_ = _get_int(errs, where, req, "int", 0, 255, 0)
        agi = _get_int(errs, where, req, "agi", 0, 255, 0)
        extra_a = _get_int(errs, where, req, "extra_a", 0, 255, 0)
        extra_b = _get_int(errs, where, req, "extra_b", 0, 255, 0)
        gr = _sub(errs, where, rec, "growth")
        _check_keys(errs, gr, GROWTH_KEYS, where + ": growth")
        growth = {}
        for k in ("hp", "mp", "str", "int", "agi"):
            growth[k] = _get_list(errs, where, gr, k, 2, 0, 255, [0, 0])
        cb = _sub(errs, where, rec, "combat")
        _check_keys(errs, cb, COMBAT_KEYS, where + ": combat")
        dmg = _get_int(errs, where, cb, "dmg_taken", 0, 255, 0)
        resist = _get_list(errs, where, cb, "resist", 6, 0, 255, [0] * 6)
        innate = _get_int(errs, where, cb, "innate", 0, 255, 0)
        wp = _get_int(errs, where, cb, "weapon_power", 0, 255, 0)
        x55 = _get_int(errs, where, cb, "x55", 0, 255, 0)
        x56 = _get_int(errs, where, cb, "x56", 0, 255, 0)
        tpl = None
        if is_new:
            tpl = rec.get("template")
            if isinstance(tpl, bool) or not isinstance(tpl, int) or tpl not in stock.templates_c:
                errs.append("%s: template %r is not a cloneable class; pick one of the non-sparse vanilla classes from template_classes()" % (where, tpl))
                tpl = stock.templates_c[0]
        base_help = stock.class_recs[cid]["help"]
        if is_new or help_text != base_help:
            _, herrs = _encode_help(help_text)
            for e in herrs:
                errs.append("%s: %s" % (where, e))
        cls_data.append({
            "is_new": is_new, "name": name, "help": help_text, "template": tpl,
            "tree": tree, "flags": flags, "race": race, "art_class": art_class,
            "req": {"hp": hp, "mp": mp, "str": str_, "int": int_, "agi": agi,
                    "extra_a": extra_a, "extra_b": extra_b, "pre_a": pre_a, "pre_b": pre_b},
            "growth": growth,
            "combat": {"dmg_taken": dmg, "resist": resist, "innate": innate,
                       "weapon_power": wp, "x55": x55, "x56": x56},
        })

    # ── items ───────────────────────────────────────────────────────────
    item_data = [None] * 256
    present = set()
    for k in items:
        if isinstance(k, str) and k.isdigit():
            present.add(int(k))
        elif isinstance(k, int) and not isinstance(k, bool):
            present.add(k)
    item_ids = list(range(ITEM_COUNT))
    for iid in item_ids:
        rec = _rec(items, iid)
        where = "item %d" % iid
        if not isinstance(rec, dict):
            errs.append("%s: record is missing or not an object" % where)
            continue
        _check_keys(errs, rec, ITEM_KEYS, where)
        is_new = rec.get("new", False)
        if not isinstance(is_new, bool):
            errs.append("%s: new must be true or false" % where)
            is_new = False
        if is_new and iid not in NEW_ITEM_SLOTS:
            errs.append("%s: only slots 192..199 may hold a new item" % where)
            is_new = False
        name = rec.get("name")
        if not isinstance(name, str) or name == "":
            errs.append("%s: name is missing" % where)
            name = ""
        else:
            if is_new or name != stock.item_recs[iid]["name"]:
                _, nerr = _encode_name(name)
                if nerr:
                    errs.append("%s: %s" % (where, nerr))
        help_text = rec.get("help")
        if not isinstance(help_text, str):
            errs.append("%s: help text is missing" % where)
            help_text = ""
        tpl = None
        if is_new:
            tpl = rec.get("template")
            if isinstance(tpl, bool) or not isinstance(tpl, int) or tpl not in stock.templates_i:
                errs.append("%s: template %r is not a cloneable item; use an item 1..191" % (where, tpl))
                tpl = stock.templates_i[0]
        price = _get_int(errs, where, rec, "price", 0, 0xFFFF, 0)
        kind = _get_int(errs, where, rec, "kind", 0, 255, 1)
        category = _get_int(errs, where, rec, "category", 0, 255, 1)
        weight = _get_int(errs, where, rec, "weight", 0, 255, 0)
        phys = _get_int(errs, where, rec, "phys", 0, 255, 0)
        spell = _get_int(errs, where, rec, "spell", 0, 255, 0)
        s_str = _get_int(errs, where, rec, "str", 0, 255, 0)
        s_int = _get_int(errs, where, rec, "int", 0, 255, 0)
        s_agi = _get_int(errs, where, rec, "agi", 0, 255, 0)
        def_pct = _get_int(errs, where, rec, "def_pct", -128, 127, 0)
        elem_res = _get_list(errs, where, rec, "elem_res", 6, -128, 127, [0] * 6)
        base_help = stock.item_recs[iid]["help"]
        if is_new or help_text != base_help:
            _, herrs = _encode_help(help_text)
            for e in herrs:
                errs.append("%s: %s" % (where, e))
        item_data[iid] = {
            "is_new": is_new, "name": name, "help": help_text, "template": tpl,
            "price": price, "kind": kind, "category": category, "weight": weight,
            "phys": phys, "spell": spell,
            "str": s_str, "int": s_int, "agi": s_agi,
            "def_pct": def_pct, "elem_res": elem_res,
        }

    if errs:
        return _fail(errs)

    new_cls = [cid for cid in NEW_CLASS_SLOTS if cls_data[cid]["is_new"]]
    new_itm = [iid for iid in NEW_ITEM_SLOTS if item_data[iid] is not None and item_data[iid]["is_new"]]
    cnt, nint = len(new_cls), len(new_itm)
    notes = []
    for t in sorted(tiers):
        for iid in tiers[t]:
            if iid in NEW_ITEM_SLOTS and not item_data[iid]["is_new"]:
                errs.append("stock: tier %d lists item %d, which is not a new item (slots 192..199 hold no "
                            "usable vanilla record; mark the item new first)" % (t, iid))
    if errs:
        return _fail(errs)

    # ── name ids: new content, then edits of shared name ids ────────────
    nid_of = {}
    name_blob = []      # (nid, text, label) in tail placement order
    ptr_for = {}        # nid -> text (pointer written to the new string)
    name_ids = {}
    free_nids = list(FREE_NIDS)
    extra_next = NAME_COUNT
    used_extra = []

    def alloc_nid(label):
        """Next name id: the unused vanilla ids first, then 489, 490, ..."""
        nonlocal extra_next
        if free_nids:
            return free_nids.pop(0)
        if extra_next >= NAME_COUNT + NAME_EXT_IDS:
            errs.append("%s: no free name id left (the %d unused vanilla ids and %d extended ids are all in use)"
                        % (label, len(FREE_NIDS), NAME_EXT_IDS))
            return None
        nid = extra_next
        extra_next += 1
        used_extra.append(nid)
        return nid

    for k, cid in enumerate(new_cls):
        nid_of[("class", cid)] = alloc_nid("new class %d" % cid)
    for j, iid in enumerate(new_itm):
        nid_of[("item", iid)] = alloc_nid("new item %d" % iid)
    # name layout: new items (ascending slot) first, then new classes
    for j, iid in enumerate(new_itm):
        nid = nid_of[("item", iid)]
        if nid is not None:
            name_blob.append((nid, item_data[iid]["name"], "new item %d name" % iid))
    for k, cid in enumerate(new_cls):
        nid = nid_of[("class", cid)]
        if nid is not None:
            name_blob.append((nid, cls_data[cid]["name"], "new class %d name" % cid))
    groups = {}
    for cid in range(CLASS_COUNT):
        if cid in new_cls:
            continue
        groups.setdefault(stock.nid_class[cid], []).append(("class", cid, cls_data[cid]["name"]))
    for iid in range(ITEM_COUNT):
        if iid in new_itm:
            continue
        groups.setdefault(stock.nid_item[iid], []).append(("item", iid, item_data[iid]["name"]))
    for nid in sorted(groups):
        recs = sorted(groups[nid], key=lambda r: (0 if r[0] == "class" else 1, r[1]))
        base = _name_decode(rom, nid)[0]
        texts = [r[2] for r in recs]
        if all(t == texts[0] for t in texts):
            keep_text = texts[0]
            keepers = recs
            others = []
        else:
            keep_text = base if any(t == base for t in texts) else texts[0]
            keepers = [r for r in recs if r[2] == keep_text]
            others = [r for r in recs if r[2] != keep_text]
        for r in keepers:
            nid_of[(r[0], r[1])] = nid
        if keep_text != base:
            name_blob.append((nid, keep_text, "%s %d name" % (keepers[0][0], keepers[0][1])))
            ptr_for[nid] = keep_text
        new_for_text = {}
        for r in others:
            t = r[2]
            if t not in new_for_text:
                nn = alloc_nid("%s %d (shared name id %d)" % (r[0], r[1], nid))
                if nn is None:
                    new_for_text[t] = None
                else:
                    new_for_text[t] = nn
                    name_blob.append((nn, t, "%s %d name (new name id %d)" % (r[0], r[1], nn)))
                    ptr_for[nn] = t
                    notes.append("%s %d: name id %d is shared; moved to new name id %d" % (r[0], r[1], nid, nn))
            nn = new_for_text[t]
            nid_of[(r[0], r[1])] = nn if nn is not None else nid

    # ── help ids: new content, then edits of shared help ids ────────────
    hid_of = {}
    help_entries = []   # (hid, text, label) in tail placement order
    help_ids = {}

    def add_help(hid, text, label):
        help_entries.append((hid, text, label))
        help_ids[hid] = label

    # Stock helps first: group vanilla classes/items by help id and settle what
    # each id will show (kept as it is or edited). New content then reuses any
    # kept text by exact match, else takes the next spare help id; with none
    # left the model is told to reuse an existing text. 26 spare help ids fit
    # 4 new classes and 8 new items, and sharing a help card (identical help
    # texts share one help id) leaves room for a few more.
    hgroups = {}
    for cid in range(CLASS_COUNT):
        if cid in new_cls:
            continue
        hgroups.setdefault(stock.help_id_class[cid], []).append(("class", cid, cls_data[cid]["help"]))
    for iid in range(ITEM_COUNT):
        if iid in new_itm:
            continue
        hgroups.setdefault(stock.help_id_item[iid], []).append(("item", iid, item_data[iid]["help"]))
    kept_text = {}
    others_plan = []
    for hid in sorted(hgroups):
        recs = sorted(hgroups[hid], key=lambda r: (0 if r[0] == "class" else 1, r[1]))
        base = stock.help(hid)[0]
        texts = [r[2] for r in recs]
        if all(t == texts[0] for t in texts):
            keep_text = texts[0]
            keepers = recs
            others = []
        else:
            keep_text = base if any(t == base for t in texts) else texts[0]
            keepers = [r for r in recs if r[2] == keep_text]
            others = [r for r in recs if r[2] != keep_text]
        kept_text[hid] = keep_text
        for r in keepers:
            hid_of[(r[0], r[1])] = hid
        if keep_text != base:
            add_help(hid, keep_text, "%s %d help" % (keepers[0][0], keepers[0][1]))
        if others:
            others_plan.append((hid, others))

    reuse = {}
    for hid in sorted(kept_text):
        reuse.setdefault(kept_text[hid], hid)
    free_helps = list(NEW_HELP_IDS)
    used_new_help = set()

    def alloc_help(text, label):
        """A help id showing text: an existing kept text's id, else the next spare id."""
        if text in reuse:
            return reuse[text]
        if not free_helps:
            errs.append("%s: no free help id left (all %d spare help ids are in use); give this entry the exact "
                        "help text of another item or class to share its help card" % (label, len(NEW_HELP_IDS)))
            return NEW_HELP_IDS[-1]
        hid = free_helps.pop(0)
        used_new_help.add(hid)
        reuse[text] = hid
        add_help(hid, text, label)
        return hid

    for k, cid in enumerate(new_cls):
        hid_of[("class", cid)] = alloc_help(cls_data[cid]["help"], "new class %d help" % cid)
    for j, iid in enumerate(new_itm):
        hid_of[("item", iid)] = alloc_help(item_data[iid]["help"], "new item %d help" % iid)

    # a shared vanilla help that gets split moves to the next free id: the 26
    # stock spare ids first, then the extended second-bank ids
    assign_pool = [i for i in NEW_HELP_IDS if i not in used_new_help]
    for hid, others in others_plan:
        new_for_text = {}
        for r in others:
            t = r[2]
            if t not in new_for_text:
                if not assign_pool:
                    errs.append("%s %d: help id %d is shared and no spare help id is left (all %d spare help ids "
                                "are in use)" % (r[0], r[1], hid, len(NEW_HELP_IDS)))
                    new_for_text[t] = None
                else:
                    nn = assign_pool.pop(0)
                    new_for_text[t] = nn
                    add_help(nn, t, "%s %d help" % (r[0], r[1]))
                    notes.append("%s %d: help id %d is shared; moved to new help id %d" % (r[0], r[1], hid, nn))
            nn = new_for_text[t]
            hid_of[(r[0], r[1])] = nn if nn is not None else hid

    if errs:
        return _fail(errs)

    # ── writes ──────────────────────────────────────────────────────────
    wr = _Writes()

    if new_cls:
        odd2 = stock.odd + new_cls
        even2 = stock.even + new_cls
        n = len(odd2)
        wr.add(TAIL_ODD, struct.pack("<%dH" % n, *odd2), "class-change odd list (%d)" % n)
        wr.add(TAIL_EVEN, struct.pack("<%dH" % n, *even2), "class-change even list (%d)" % n)
        wr.add(GRID_TAB0_P1, _p32(TAIL_ODD) + _p32(TAIL_EVEN), "grid tab0 p1/p2 pointers")
        wr.add(GRID_TAB0_COUNT, _p32(n), "grid tab0 count")
        wr.add(GRID_TAB1_P1, _p32(TAIL_EVEN) + _p32(TAIL_ODD), "grid tab1 p1/p2 pointers")
        wr.add(GRID_TAB1_COUNT, _p32(n), "grid tab1 count")
        g7 = stock.g7 + new_cls
        g7_p1 = TAIL_G7_P1 if len(g7) <= 16 else TAIL_G7_P1_BIG
        wr.add(g7_p1, struct.pack("<%dH" % len(g7), *g7), "screen-15 g7 p1 list (%d)" % len(g7))
        wr.add(TAIL_G7_P2, struct.pack("<%dH" % len(g7), *g7), "screen-15 g7 p2 list (%d)" % len(g7))
        wr.add(G7_PTR1, _p32(g7_p1), "screen-15 g7 p1 pointer")
        wr.add(G7_PTR2, _p32(TAIL_G7_P2), "screen-15 g7 p2 pointer")
        wr.add(G7_COUNT, _p16(len(g7)), "screen-15 g7 count")
        notes.append("class-change grid and screen-15 group 7 extended with %d new class(es)" % len(new_cls))

    # class rows
    for cid in range(CLASS_COUNT):
        d = cls_data[cid]
        if d["is_new"]:
            row = bytearray(stock.class_rows[d["template"]])
            row[0x00:0x02] = _p16(nid_of[("class", cid)])
            row[0x04:0x08] = b"\xff\xff\xff\xff"
            row[0x08] = d["tree"]
            row[0x09] = 0
            row[0x0A] = d["race"]
            row[0x0B] = cid
            row[0x0C] = 0
            row[0x0D] = 1
            row[0x0E] = 0
            row[0x16] = 7
            row[0x17] = 7
            row[0x19] = 0
        else:
            row = bytearray(stock.class_rows[cid])
            row[0x08] = d["tree"]
            row[0x0A] = d["race"]
        row[0x00:0x02] = _p16(nid_of[("class", cid)])
        row[0x10:0x16] = struct.pack("<HHH", *stock.art_by_class.get(d["art_class"], (0, 0, 0)))
        row[0x18:0x1A] = _p16(d["flags"])
        r = d["req"]
        row[0x1C] = r["pre_a"]
        row[0x1D] = r["pre_b"]
        row[0x1E:0x20] = _p16(r["hp"])
        row[0x20] = r["mp"]
        row[0x21] = r["str"]
        row[0x22] = r["int"]
        row[0x23] = r["agi"]
        row[0x24] = r["extra_a"]
        row[0x25] = r["extra_b"]
        row[0x30:0x32] = _p16(hid_of[("class", cid)])
        g = d["growth"]
        row[0x42:0x44] = bytes(g["hp"])
        row[0x44:0x46] = bytes(g["mp"])
        row[0x46:0x48] = bytes(g["str"])
        row[0x48:0x4A] = bytes(g["int"])
        row[0x4A:0x4C] = bytes(g["agi"])
        c = d["combat"]
        row[0x4C] = c["dmg_taken"]
        row[0x4D:0x53] = bytes(c["resist"])
        row[0x53] = c["innate"]
        row[0x54] = c["weapon_power"]
        row[0x55] = c["x55"]
        row[0x56] = c["x56"]
        row = bytes(row)
        if row != stock.class_rows[cid]:
            wr.add(CLASS_TABLE + CLASS_STRIDE * cid, row, "class %d row" % cid)

    # item rows
    for iid in item_ids:
        d = item_data[iid]
        row = bytearray(stock.item_rows[d["template"]] if d["is_new"] else stock.item_rows[iid])
        row[0x00:0x02] = _p16(nid_of[("item", iid)])
        row[0x02:0x04] = _p16(d["price"])
        row[0x04:0x06] = _p16(hid_of[("item", iid)])
        row[0x06] = d["kind"]
        row[0x08] = d["category"]
        row[0x0B] = d["weight"]
        row[0x0C] = d["phys"]
        row[0x0D] = d["spell"]
        row[0x13] = d["str"]
        row[0x14] = d["int"]
        row[0x15] = d["agi"]
        row[0x16] = d["def_pct"] & 0xFF
        for k in range(6):
            row[0x17 + k] = d["elem_res"][k] & 0xFF
        row = bytes(row)
        if row != stock.item_rows[iid]:
            wr.add(ITEM_TABLE + ITEM_STRIDE * iid, row, "item %d row" % iid)

    # shop stock
    ser = b"".join(bytes([t, iid, 0, 0]) for t in sorted(tiers) for iid in tiers[t])
    vanilla_ser = b"".join(bytes([t, iid, 0, 0]) for t in sorted(stock.t1) for iid in stock.t1[t])
    if ser != vanilla_ser:
        for iid in new_itm:
            if iid not in seen_items:
                notes.append("note: new item %d is not listed in stock; it will not be sold in any shop" % iid)
        wr.add(TAIL_T1, ser + b"\xff\xff\x00\x00", "T1 shop stock table relocated (records + terminator)")
        for a in T1_POOLS:
            if _u32(rom, a) != T1_OLD:
                raise RuntimeError("stock ROM check failed: T1 pool word at %08x" % a)
            wr.add(a, _p32(TAIL_T1), "T1 pool word @%08x" % a)
        wr.add(TAIL_T2, stock.t2, "T2 magic-shop table copy (140 B incl. terminator)")
        for a in T2_POOLS:
            if _u32(rom, a) != T2_OLD:
                raise RuntimeError("stock ROM check failed: T2 pool word at %08x" % a)
            wr.add(a, _p32(TAIL_T2), "T2 pool word @%08x" % a)
        wr.add(TAIL_EIGHT, stock.eight, "8-item magic-shop list copy")
        for a in EIGHT_POOLS:
            if _u32(rom, a) != EIGHT_OLD:
                raise RuntimeError("stock ROM check failed: 8-list pool word at %08x" % a)
            wr.add(a, _p32(TAIL_EIGHT), "8-list pool word @%08x" % a)
        notes.append("shop stock changed: T1, T2 and the 8-item list relocated to the tail; 10 pool words retargeted")
    else:
        for iid in new_itm:
            if iid not in seen_items:
                notes.append("note: new item %d is not listed in stock; it will not be sold in any shop" % iid)

    # names
    if name_blob:
        primary = bytearray()
        overflow = bytearray()
        pos = TAIL_NAMES
        mode = 0
        for nid, text, _label in name_blob:
            b, nerr = _encode_name(text)
            if nerr:
                errs.append("name id %d: %s" % (nid, nerr))
                continue
            if mode == 0 and pos + len(b) > TAIL_NAMES_END:
                mode = 1
                pos = TAIL_NAME_OVERFLOW
            if pos + len(b) > TAIL_HELP:
                errs.append("the edited/new names do not fit in the tail free space")
                break
            ptr_for[nid] = pos
            if mode == 0:
                primary += b
            else:
                overflow += b
            pos += len(b)
        if primary:
            wr.add(TAIL_NAMES, bytes(primary), "name strings")
        if overflow:
            wr.add(TAIL_NAME_OVERFLOW, bytes(overflow), "name strings (overflow)")
        for nid, text, _label in name_blob:
            name_ids[nid] = text
        for nid in sorted(ptr_for):
            wr.add(NAME_PTRS + 4 * nid, _p32(ptr_for[nid]), "name pointer nid %d" % nid)
        # extended name ids (489+) live in the vacated character-name string
        # pool: move the 830 strings to the tail and retarget every pointer
        if any(nid >= NAME_COUNT for nid in ptr_for):
            pool = _bytes(rom, CHARP_POOL, CHARP_PTRS - CHARP_POOL)
            wr.add(TAIL_CHARNAMES, pool, "character-name string pool relocated (%d B)" % len(pool))
            raw = struct.unpack_from("<%dI" % CHARP_COUNT, rom, CHARP_PTRS - ROM_BASE)
            for p in raw:
                if not (CHARP_POOL <= p < CHARP_PTRS):
                    raise RuntimeError("stock ROM check failed: character-name pointer %08x is outside its pool" % p)
            delta = TAIL_CHARNAMES - CHARP_POOL
            wr.add(CHARP_PTRS, b"".join(_p32(p + delta) for p in raw),
                   "character-name pointer table retargeted (%d entries)" % CHARP_COUNT)
            notes.append("name ids 489+ used: the 830 character-name strings were moved to 0x087F0000 "
                         "and their pointer table retargeted; name pointers 489.. use the freed bytes "
                         "after the name table")

    # helps: the 26 stock spare ids live in bank1 (512 u16 offsets + FFFF + old
    # text + new/edited entries, relocated to TAIL_HELP).
    bank1_entries = list(help_entries)
    if bank1_entries:
        new_table = list(stock.help_table)
        body = bytearray(stock.help_blob)
        for hid, text, _label in bank1_entries:
            b, herrs = _encode_help(text)
            if herrs:
                errs.extend("help id %d: %s" % (hid, e) for e in herrs)
                continue
            off = 0x402 + len(body)
            if off >= 0x10000:
                errs.append("the help texts do not fit in the help bank (offset passes 0xFFFF)")
                break
            new_table[hid] = off
            body += b
        blob = struct.pack("<512H", *new_table) + b"\xff\xff" + bytes(body)
        if TAIL_HELP + len(blob) > TAIL_CHARNAMES:
            errs.append("the relocated help bank does not fit in the tail free space (0x087E0000..0x087F0000, "
                        "left for the character-name pool); shorten help texts or share one help card between entries")
        else:
            wr.add(TAIL_HELP, blob, "relocated help bank1: 512 u16 offsets + FFFF + old text + %d new/edited entries" % len(bank1_entries))
            for a in HELP_POOLS:
                if _u32(rom, a) != OLD_HELP_BASE:
                    raise RuntimeError("stock ROM check failed: help bank1 pool word at %08x" % a)
                wr.add(a, _p32(TAIL_HELP), "help bank1 pool word @%08x" % a)
            notes.append("help bank1 relocated to 0x087E0000; 18 pool words retargeted")

    if errs:
        return _fail(errs)

    # ── assemble ────────────────────────────────────────────────────────
    ws = list(wr.items)
    ws.sort(key=lambda w: w[0])
    for i in range(1, len(ws)):
        if ws[i - 1][0] + len(ws[i - 1][1]) > ws[i][0]:
            return _fail(["internal error: two writes overlap at %08x" % ws[i][0]])
    if not ws:
        return {
            "ok": True, "errors": [], "ips": None, "bps": None, "rom": rom,
            "report": {
                "sha1_base": sha_base, "sha1_patched": sha_base,
                "ips_sha1": None, "bps_sha1": None,
                "changed_bytes": 0, "ranges": [], "writes": [],
                "new_classes": [], "new_items": [],
                "name_ids": {}, "help_ids": {}, "notes": ["nothing changed"],
            },
        }
    target = bytearray(rom)
    for addr, data, _label in ws:
        o = addr - ROM_BASE
        target[o:o + len(data)] = data
    target = bytes(target)
    ips = _ips_patch(ws)
    bps = _bps_patch(rom, target)

    changed = 0
    ranges = []
    start = None
    for i in range(ROM_SIZE):
        if target[i] != rom[i]:
            changed += 1
            if start is None:
                start = i
        elif start is not None:
            ranges.append([ROM_BASE + start, i - start])
            start = None
    if start is not None:
        ranges.append([ROM_BASE + start, ROM_SIZE - start])

    report = {
        "sha1_base": sha_base,
        "sha1_patched": hashlib.sha1(target).hexdigest(),
        "ips_sha1": hashlib.sha1(ips).hexdigest(),
        "bps_sha1": hashlib.sha1(bps).hexdigest(),
        "changed_bytes": changed,
        "ranges": ranges,
        "writes": [{"addr": a, "len": len(d), "label": l} for a, d, l in ws],
        "new_classes": new_cls,
        "new_items": new_itm,
        "name_ids": name_ids,
        "help_ids": help_ids,
        "notes": notes,
    }
    return {"ok": True, "errors": [], "ips": ips, "bps": bps, "rom": target, "report": report}


# ── item icons ──────────────────────────────────────────────────────────────
_ICON_HDR = 0x08724208
_ICON_PAL = 0x0861E288


def icon_png(rom, item_id):
    """64x64 RGBA PNG of an item's icon (item_icon in src/kol_sheet.cpp).

    Picture number = item id (0..205; the archive's last two pictures, 206
    and 207, are empty). 2x2 tiles of 8x8 4bpp (src/kol_item_icons.inc,
    loaded at 0x087243A8);
    palette bank = high nibble of the byte at hdr+4+pic*2; palette
    0x0861E288.  Colour 0 is transparent.
    """
    if isinstance(item_id, bool) or not isinstance(item_id, int) or not (0 <= item_id < ITEM_COUNT):
        raise ValueError("item id %r is out of range 0..%d" % (item_id, ITEM_COUNT - 1))
    pic = item_id
    rom = bytes(rom)
    if len(rom) < ROM_SIZE:
        raise ValueError("ROM is %d bytes; expected the full %d-byte ROM" % (len(rom), ROM_SIZE))
    hdr = _ICON_HDR
    size = _u16(rom, hdr)
    bank = rom[hdr - ROM_BASE + 4 + 2 * pic] >> 4
    pal_off = _ICON_PAL - ROM_BASE + (bank & 0xF) * 32
    pal = []
    for i in range(16):
        v = struct.unpack_from("<H", rom, pal_off + 2 * i)[0]
        r = ((v & 31) * 255) // 31
        g = (((v >> 5) & 31) * 255) // 31
        b = (((v >> 10) & 31) * 255) // 31
        pal.append((r, g, b, 0 if i == 0 else 255))
    tiles = _bytes(rom, hdr + size + 128 * pic, 128)
    idx = [[0] * 16 for _ in range(16)]
    for q in range(4):
        tx = 8 if (q & 1) else 0
        ty = 8 if (q >> 1) else 0
        for y in range(8):
            for x in range(8):
                b = tiles[q * 32 + y * 4 + (x >> 1)]
                c = (b >> 4) if (x & 1) else (b & 0x0F)
                idx[ty + y][tx + x] = c
    raw = bytearray()
    for y in range(16):
        row = bytearray()
        for x in range(16):
            row += bytes(pal[idx[y][x]]) * 4
        # PNG filter byte 0 per scanline; each 16x16 source row becomes 4
        raw += (b"\x00" + bytes(row)) * 4
    return _png_encode(64, 64, bytes(raw))


# ── class chibi (the 16x32 figure on the class-change grid) ─────────────────
# The class-change grid caches 11 class sprites in OBJ VRAM tile slots
# 512 + 16*k (k = 0..10).  The grid list of the unit's tab picks which class
# goes in which slot (male units: kOddList 0x0860E234, female units:
# kEvenList 0x0860E250, 14 entries in the stock ROM, 18 once the build adds
# the new classes 60..63).  Entries past index 10 reuse slot 10's sprite:
# new classes 60..63 show class 22's chibi on the male grid (class 21's on
# the female grid).  The sprites are raw 256-byte 16x32 blocks in a packed
# sheet at 0x0831A8A4, in class order (class 1 = 0x0831A8A4, class 3 =
# 0x083201E4, ...; 8 tiles of 32 bytes: the upper 16x16 then the lower
# 16x16, each 2x2 row-major).  The grid draws them with the bright OBJ
# palette 0 at 0x0861E0E8 (OBJ palette 4 holds the same colours halved and
# is what the unit's own current-class cell uses).
_CHIBI_PAL = 0x0861E0E8
CHIBI_SLOTS = 11
CHIBI_MALE_LIST = [1, 3, 5, 7, 9, 11, 13, 14, 17, 19, 22, 26, 27, 29, 60, 61, 62, 63]
CHIBI_FEMALE_LIST = [2, 4, 6, 8, 10, 12, 15, 16, 18, 20, 21, 26, 28, 29, 60, 61, 62, 63]
CHIBI_OFFSETS = {
    1: 0x0831A8A4, 3: 0x083201E4, 5: 0x083239E4, 7: 0x08327984,
    9: 0x0832C404, 11: 0x0832FE64, 13: 0x083350C4, 14: 0x08337484,
    17: 0x0833D2E4, 22: 0x083478E4,
    # class 19's block is split in the ROM: its first two tiles (the top
    # 8 rows) sit at 0x08341E44, the other six at 0x08342744
    19: (0x08341E44, 0x08342744),
}
# classes whose grid cell has no sprite of its own in the fixed strip and
# falls back to the 11th slot's sprite (class 22 on the male list; class 28
# is not on the male list and falls back to class 21's, not decoded)
CHIBI_REUSE = {26: 22, 27: 22, 29: 22, 60: 22, 61: 22, 62: 22, 63: 22}


def class_chibi_source(class_id):
    """Which sprite the class-change grid shows for ``class_id``.

    Returns ``{"source": class id or None, "reused": bool, "decoded": bool}``.
    ``source`` is the class whose sheet block the grid draws: the class
    itself for a class in the first 11 entries of its grid list (male units:
    the odd list, female units: the even list), class 22 for the classes
    that land past slot 10 (26..29 and the new classes 60..63) and None when
    the class is in neither grid list (monsters, unused rows, class 0).
    ``decoded`` is False when the source block is not in CHIBI_OFFSETS.
    """
    if isinstance(class_id, bool) or not isinstance(class_id, int) or not (0 <= class_id < CLASS_COUNT):
        raise ValueError("class id %r is out of range 0..%d" % (class_id, CLASS_COUNT - 1))
    for lst in (CHIBI_MALE_LIST, CHIBI_FEMALE_LIST):
        if class_id in lst:
            if lst.index(class_id) < CHIBI_SLOTS:
                return {"source": class_id, "reused": False, "decoded": class_id in CHIBI_OFFSETS}
            owner = lst[CHIBI_SLOTS - 1]
            if class_id in CHIBI_REUSE:
                owner = CHIBI_REUSE[class_id]
            return {"source": owner, "reused": True, "decoded": owner in CHIBI_OFFSETS}
    return {"source": None, "reused": False, "decoded": False}


def class_chibi_png(rom, class_id):
    """16x32 RGBA PNG of the class-change grid chibi for a class id.

    Same 4bpp tiles + BGR555 palette -> RGB decoding as icon_png, but the
    sprite is 16x32 (8 tiles: 2x2 upper 16x16 then 2x2 lower 16x16) and is
    served at source scale; the colour comes from the grid's bright OBJ
    palette 0 (0x0861E0E8), colour 0 transparent.  Returns None when the
    grid does not draw a chibi from the fixed strip for this class (see
    class_chibi_source).
    """
    src = class_chibi_source(class_id)
    off = CHIBI_OFFSETS.get(src["source"])
    if off is None:
        return None
    rom = bytes(rom)
    if len(rom) < ROM_SIZE:
        raise ValueError("ROM is %d bytes; expected the full %d-byte ROM" % (len(rom), ROM_SIZE))
    pal = []
    for i in range(16):
        v = struct.unpack_from("<H", rom, _CHIBI_PAL - ROM_BASE + 2 * i)[0]
        r = ((v & 31) * 255) // 31
        g = (((v >> 5) & 31) * 255) // 31
        b = (((v >> 10) & 31) * 255) // 31
        pal.append((r, g, b, 0 if i == 0 else 255))
    if isinstance(off, tuple):
        tiles = _bytes(rom, off[0], 64) + _bytes(rom, off[1], 192)
    else:
        tiles = _bytes(rom, off, 256)
    idx = [[0] * 16 for _ in range(32)]
    for t in range(8):
        tx = 8 if (t & 1) else 0
        ty = 16 * (t >> 2) + (8 if (t & 2) else 0)
        for y in range(8):
            for x in range(8):
                b = tiles[t * 32 + y * 4 + (x >> 1)]
                c = (b >> 4) if (x & 1) else (b & 0x0F)
                idx[ty + y][tx + x] = c
    raw = bytearray()
    for y in range(32):
        row = bytearray()
        for x in range(16):
            row += bytes(pal[idx[y][x]])
        raw += b"\x00" + bytes(row)
    return _png_encode(16, 32, bytes(raw))


def _png_encode(width, height, raw):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF)

    out = bytearray(b"\x89PNG\r\n\x1a\n")
    out += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
    out += chunk(b"IDAT", zlib.compress(raw, 9))
    out += chunk(b"IEND", b"")
    return bytes(out)


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("usage: python engine.py <stock totkol.gba>")
        sys.exit(2)
    res = load_rom(sys.argv[1])
    print("load_rom:", res)
    if res["ok"]:
        with open(sys.argv[1], "rb") as f:
            rom = f.read()
        m = default_model(rom)
        print("classes:", len(m["classes"]), "items:", len(m["items"]),
              "stock:", {k: len(v) for k, v in m["stock"].items()})
        print("templates classes:", template_classes(rom))
        print("templates items:", template_items(rom))
