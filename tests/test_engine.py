"""Tests for tools/kol_studio/engine.py.

Run from anywhere:  python tools/kol_studio/tests/test_engine.py
Base ROM: $KOL_BASE_ROM or the local scratch copy of the stock USA ROM.
"""
import copy
import hashlib
import json
import os
import struct
import sys
import tempfile
import unittest
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(HERE)
sys.path.insert(0, STUDIO)
import engine as E  # noqa: E402

BASE_SHA1 = "85a46320a31f16f5c6dda27fc094edd078dbe43d"
REV6_SHA1 = "098968c2500e34346bc7a0473491c06d24b483b8"
def _find_rom() -> str:
    env = os.environ.get("KOL_BASE_ROM")
    if env:
        return env
    cands = [
        os.path.join(os.environ.get("APPDATA", ""), "KnightOfLodisRecomp", "totkol.gba"),
        os.path.join(os.path.expanduser("~"), "Documents", "Recomp", "roms", "GBA", "Tactics Ogre - The Knight of Lodis (USA).gba"),
        r"C:\Users\Matheus\AppData\Local\Temp\kol_swarm\patch\base\totkol.gba",
    ]
    for c in cands:
        if os.path.isfile(c):
            return c
    return cands[-1]


BASE_PATH = _find_rom()
BASE = None

# Where a data-only patch may change bytes: class table, item table, name
# strings, name pointer table, old help bank1, old T1/T2/8-list, g7 pointers and
# count, grid tabs, and the free tail (T1/T2/8-list copies, lists, names, help
# bank1 at 0x087E0000, help bank2 at 0x087F8000).  Help pool words are allowed
# at their exact addresses, and so is the second help bank's data word.
ALLOWED = [
    (0x08615228, 0x08616F60),   # class table
    (0x08616F60, 0x08618A60),   # item table
    (0x08618A60, 0x08618C40),   # new item rows 192..199 (the old JP text region head, unused)
    (0x08622A18, 0x08623E1C),   # name strings + pointers
    (0x08623E1C, 0x086254D8),   # freed character-name string pool: extended name pointers 489+
    (0x086254D8, 0x086261D0),   # character-name pointer table (retargeted when names 489+ are used)
    (0x0874B6DC, 0x0875976C),   # old help bank1 (never changed in practice)
    (0x086224E4, 0x08622598),   # old T1 + terminator
    (0x08622584, 0x08622618),   # old 8-list + T2
    (0x0860E228, 0x0860E232),   # screen-15 g7 p1/p2 pointers + count
    (0x0860E2A8, 0x0860E2D8),   # grid table (tab0, tab1, tab2)
    (0x087D7000, 0x08800000),   # free tail (rev6 layout + help bank1)
]
HELP_POOLS = [0x0802B260, 0x0802B330, 0x08043D5C, 0x08044C30, 0x08046DB0,
              0x0805FB94, 0x08079564, 0x0807A608, 0x0807B67C, 0x0807C9AC,
              0x0807DF78, 0x081281B0, 0x0812929C, 0x0812C1FC, 0x08132F9C,
              0x08135120, 0x081351B4, 0x081356C8]
T1_POOLS = [0x08130E98, 0x08131284, 0x081316D0, 0x081317D8, 0x08131854]
T2_POOLS = [0x081316CC, 0x08131850]
E8_POOLS = [0x08130F64, 0x08131294, 0x081313C4]


def setUpModule():
    global BASE
    if not os.path.isfile(BASE_PATH):
        raise unittest.SkipTest("base ROM not found: %s (set KOL_BASE_ROM)" % BASE_PATH)
    with open(BASE_PATH, "rb") as f:
        BASE = f.read()
    if hashlib.sha1(BASE).hexdigest() != BASE_SHA1:
        raise unittest.SkipTest("base ROM is not the stock USA ROM: %s" % BASE_PATH)


def u16(rom, addr):
    return struct.unpack_from("<H", rom, addr - 0x08000000)[0]


def u32(rom, addr):
    return struct.unpack_from("<I", rom, addr - 0x08000000)[0]


def apply_ips(base, ips):
    out = bytearray(base)
    i = 5
    while i < len(ips):
        if ips[i:i + 3] == b"EOF":
            break
        off = (ips[i] << 16) | (ips[i + 1] << 8) | ips[i + 2]
        n = (ips[i + 3] << 8) | ips[i + 4]
        out[off:off + n] = ips[i + 5:i + 5 + n]
        i += 5 + n
    return bytes(out)


def _num(b, i):
    """BPS number: 7 bits per byte, last byte has bit 7 set; each
    continuation adds a 1 at the next 7-bit boundary."""
    v = 0
    shift = 1
    while True:
        c = b[i]
        i += 1
        v += (c & 0x7F) * shift
        if c & 0x80:
            return v, i
        shift <<= 7
        v += shift


def apply_bps(src, bps):
    """Minimal BPS decoder (SourceRead, TargetRead, SourceCopy, TargetCopy)."""
    assert bps[:4] == b"BPS1"
    i = 4
    src_size, i = _num(bps, i)
    dst_size, i = _num(bps, i)
    meta_size, i = _num(bps, i)
    i += meta_size
    out = bytearray()
    src_rel = 0
    dst_rel = 0
    while i < len(bps) - 12:
        data, i = _num(bps, i)
        action = data & 3
        length = (data >> 2) + 1
        if action == 0:            # SourceRead
            out += src[len(out):len(out) + length]
        elif action == 1:          # TargetRead
            out += bps[i:i + length]
            i += length
        elif action == 2:          # SourceCopy
            d, i = _num(bps, i)
            src_rel += (d >> 1) * (-1 if d & 1 else 1)
            out += src[src_rel:src_rel + length]
            src_rel += length
        else:                      # TargetCopy
            d, i = _num(bps, i)
            dst_rel += (d >> 1) * (-1 if d & 1 else 1)
            for _ in range(length):
                out.append(out[dst_rel])
                dst_rel += 1
    assert len(out) == dst_size == src_size
    return bytes(out)


def read_help(rom, hid):
    """Decode a help id the way the patched ROM holds it (bank1 from its pool word)."""
    if hid <= 0x1FF:
        base = u32(rom, HELP_POOLS[0])
        idx = hid
    else:
        base = u32(rom, 0x0802B2C0)
        idx = hid - 0x200
    off = u16(rom, base + 2 * idx)
    assert off != 0xFFFF
    p = base + off - 0x08000000 + 2
    end = rom.find(b"\xff", p)
    body = rom[p:end]
    out = []
    j = 0
    while j < len(body):
        c = body[j]
        if c == 0x80:
            out.append("{?}")
            j += 2
        elif c == 0x81:
            j += 2
        elif c == 0x87:
            out.append("{name}")
            j += 2
        elif c == 0x88:
            out.append("\n")
            j += 1
        elif c in (0x8D, 0x8E) and j + 1 < len(body) and body[j + 1] == 0x8A:
            out.append("\n")
            j += 2
            if c == 0x8D:
                break
        else:
            out.append(E._HELP_DEC.get(c, "\ufffd"))
            j += 1
    return "".join(out).rstrip("\n")


def read_t1(rom, addr=None):
    """T1 stock table -> {tier: [item ids]} (tier order preserved)."""
    addr = u32(rom, T1_POOLS[0]) if addr is None else addr
    o = addr - 0x08000000
    tiers = {}
    while True:
        b = rom[o:o + 4]
        o += 4
        if b[:2] == b"\xff\xff":
            break
        assert b[2] == 0 and b[3] == 0, b
        tiers.setdefault(b[0], []).append(b[1])
    return tiers


def read_list(rom, addr, count):
    return list(struct.unpack_from("<%dH" % count, rom, addr - 0x08000000))


class EngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = E.default_model(BASE)
        with open(os.path.join(HERE, "rev6_model.json"), encoding="utf-8") as f:
            cls.rev6 = json.load(f)
        with open(os.path.join(HERE, "rev7_model.json"), encoding="utf-8") as f:
            cls.rev7 = json.load(f)

    # ── helpers ─────────────────────────────────────────────────────────
    def build(self, model):
        res = E.build(BASE, model)
        self.assertTrue(res["ok"], "build failed: %s" % res["errors"])
        return res

    def check_allowed(self, res):
        """Every changed byte must be in a data region (never code)."""
        for addr, length in res["report"]["ranges"]:
            end = addr + length
            ok = any(a <= addr and end <= b for a, b in ALLOWED)
            if not ok:
                ok = any(a <= addr and end <= a + 4 for a in HELP_POOLS + T1_POOLS + T2_POOLS + E8_POOLS)
            self.assertTrue(ok, "changed range %08x+%d is not an allowed data region" % (addr, length))

    def check_roundtrip(self, res):
        """IPS and BPS both rebuild the exact patched ROM."""
        patched = res["rom"]
        self.assertEqual(hashlib.sha1(patched).hexdigest(), res["report"]["sha1_patched"])
        self.assertEqual(apply_ips(BASE, res["ips"]), patched)
        self.assertEqual(apply_bps(BASE, res["bps"]), patched)
        self.assertEqual(res["report"]["ips_sha1"], hashlib.sha1(res["ips"]).hexdigest())
        self.assertEqual(res["report"]["bps_sha1"], hashlib.sha1(res["bps"]).hexdigest())
        self.check_allowed(res)
        self.assertEqual(len(patched), len(BASE))

    def new_class(self, slot=60, template=13, name="Testblade", **kw):
        m = copy.deepcopy(self.model)
        base_rec = copy.deepcopy(self.rev6["classes"]["60"])
        base_rec.update({"new": True, "template": template, "name": name,
                         "help": kw.pop("help", "A test class for the\nengine regression.")})
        base_rec.update(kw)
        m["classes"][str(slot)] = base_rec
        return m

    def new_item(self, slot=192, template=13, name="Testblade", **kw):
        m = copy.deepcopy(self.model)
        rec = copy.deepcopy(self.rev6["items"]["192"])
        rec.update({"new": True, "template": template, "name": name,
                    "help": kw.pop("help", "A test item for the\nengine regression.")})
        rec.update(kw)
        m["items"][str(slot)] = rec
        return m

    def errs_of(self, m):
        res = E.build(BASE, m)
        self.assertFalse(res["ok"])
        self.assertIsNone(res["ips"])
        self.assertIsNone(res["bps"])
        self.assertIsNone(res["rom"])
        self.assertIsNone(res["report"])
        return "\n".join(res["errors"])

    # ── tests ───────────────────────────────────────────────────────────
    def test_01_default_model_empty_diff(self):
        res = E.build(BASE, self.model)
        self.assertTrue(res["ok"], res["errors"])
        self.assertIsNone(res["ips"])
        self.assertIsNone(res["bps"])
        self.assertEqual(res["rom"], BASE)
        rep = res["report"]
        self.assertEqual(rep["changed_bytes"], 0)
        self.assertEqual(rep["ranges"], [])
        self.assertEqual(rep["writes"], [])
        self.assertEqual(rep["sha1_patched"], BASE_SHA1)
        self.assertEqual(rep["notes"], ["nothing changed"])
        # model structure
        self.assertEqual(len(self.model["classes"]), 85)
        self.assertEqual(len(self.model["items"]), 200)
        self.assertEqual(sorted(int(k) for k in self.model["stock"]), [0, 13, 16, 25, 31, 39])
        for cid in range(60, 64):
            self.assertFalse(self.model["classes"][str(cid)]["new"])
        for iid in range(192, 200):
            self.assertFalse(self.model["items"][str(iid)]["new"])
        # strip name decoded in quotes, text name plain
        self.assertEqual(self.model["classes"]["0"]["name"], "None")
        self.assertEqual(self.model["classes"]["13"]["name"], "Swordmaster")
        self.assertFalse(self.model["classes"]["13"]["name_is_strip"])
        self.assertEqual(self.model["classes"]["21"]["name"], '"Dragon Tamer"')
        self.assertTrue(self.model["classes"]["21"]["name_is_strip"])
        self.assertEqual(self.model["items"]["13"]["name"], "Oracion")
        self.assertEqual(self.model["items"]["156"]["name"], "Amulet")
        self.assertEqual(self.model["items"]["5"]["name"], '"Firedrake Sword"')
        self.assertTrue(self.model["items"]["5"]["name_is_strip"])

    def test_02_rev6_golden(self):
        res = self.build(self.rev6)
        rep = res["report"]
        self.assertEqual(rep["sha1_patched"], REV6_SHA1)
        self.assertEqual(rep["changed_bytes"], 58982)
        self.assertEqual(len(rep["ranges"]), 1342)
        self.assertEqual(len(res["ips"]), 60948)
        self.assertEqual(rep["ips_sha1"], "f32769d85c41e7c00f023b58af80794f70bbaeac")
        self.assertEqual(len(res["bps"]), 62312)
        self.assertEqual(rep["bps_sha1"], "58e149572296bebbc071eb22028318f77cbac27b")
        self.assertEqual(rep["new_classes"], [60, 61, 62, 63])
        self.assertEqual(rep["new_items"], [192, 193, 194, 195, 196])
        # report name_ids is {nid: text}; help_ids is {hid: label} (contract)
        self.assertEqual(rep["name_ids"], {345: "Spellblade", 354: "Templar", 424: "Berserker",
                                           469: "Archmage", 295: "Dawnblade", 329: "Thunderpike",
                                           353: "Astral Robe", 366: "Sage's Ring", 427: "Earthshaker"})
        self.assertEqual(rep["help_ids"], {384: "new class 60 help", 385: "new class 61 help",
                                           386: "new class 62 help", 387: "new class 63 help",
                                           388: "new item 192 help", 389: "new item 193 help",
                                           390: "new item 194 help", 391: "new item 195 help",
                                           392: "new item 196 help"})
        self.check_roundtrip(res)
        # determinism
        res2 = E.build(BASE, copy.deepcopy(self.rev6))
        self.assertEqual(res2["rom"], res["rom"])
        self.assertEqual(res2["ips"], res["ips"])
        self.assertEqual(res2["bps"], res["bps"])
        # decode new content from the patched ROM
        p = res["rom"]
        names = {cid: "Spellblade Templar Berserker Archmage".split()[cid - 60] for cid in range(60, 64)}
        for cid in range(60, 64):
            row = 0x08615228 + 0x58 * cid
            self.assertEqual(u16(p, row), E.FREE_NIDS[cid - 60])
            self.assertEqual(E._name_decode(p, u16(p, row))[0], names[cid])
            self.assertEqual(u16(p, row + 0x30), 384 + cid - 60)
            self.assertEqual(read_help(p, 384 + cid - 60), self.rev6["classes"][str(cid)]["help"])
        inames = {iid: ["Dawnblade", "Thunderpike", "Astral Robe", "Sage's Ring", "Earthshaker"][iid - 192]
                  for iid in range(192, 197)}
        for iid in range(192, 197):
            row = 0x08618A60 + 36 * (iid - 192)
            self.assertEqual(u16(p, row), E.FREE_NIDS[4 + iid - 192])
            self.assertEqual(E._name_decode(p, u16(p, row))[0], inames[iid])
            self.assertEqual(u16(p, row + 4), 388 + iid - 192)
            self.assertEqual(read_help(p, 388 + iid - 192), self.rev6["items"][str(iid)]["help"])
        # grid: 18 entries, new slots appended in order
        self.assertEqual(u32(p, 0x0860E2A8), 0x087D7100)
        self.assertEqual(u32(p, 0x0860E2AC), 0x087D7140)
        self.assertEqual(u32(p, 0x0860E2B4), 18)
        self.assertEqual(u32(p, 0x0860E2C4), 18)
        self.assertEqual(read_list(p, 0x087D7100, 18)[-4:], [60, 61, 62, 63])
        self.assertEqual(read_list(p, 0x087D7140, 18)[-4:], [60, 61, 62, 63])
        self.assertEqual(read_list(p, 0x087D7460, 7), [30, 31, 74, 60, 61, 62, 63])
        self.assertEqual(read_list(p, 0x087D7480, 7), [30, 31, 74, 60, 61, 62, 63])
        self.assertEqual(u16(p, 0x0860E230), 7)
        # T1: 5 new items in tier 0, tiers sorted, old region untouched
        tiers = read_t1(p)
        self.assertEqual(tiers[0], [1, 50, 71, 82, 91, 112, 124, 125, 165, 169, 175, 176,
                                    192, 193, 194, 195, 196])
        self.assertEqual(tiers[13], [2, 27, 34, 79, 126, 191])
        self.assertEqual(tiers[16], [28, 40, 46, 59, 67, 72, 92, 166, 170])
        self.assertEqual(tiers[25], [80, 113, 138, 144, 145])
        self.assertEqual(tiers[31], [3, 60, 99, 127, 167, 171])
        self.assertEqual(tiers[39], [139])
        self.assertTrue(all(u32(p, a) == 0x087D7500 for a in T1_POOLS))
        self.assertEqual(p[0x086224E4 - 0x08000000:0x08622584 - 0x08000000],
                         BASE[0x086224E4 - 0x08000000:0x08622584 - 0x08000000])
        self.assertEqual(u32(p, HELP_POOLS[0]), 0x087E0000)
        self.assertTrue(all(u32(p, a) == 0x087E0000 for a in HELP_POOLS))
        self.assertIn("help bank1 relocated", "\n".join(rep["notes"]))
        self.assertIn("shop stock changed", "\n".join(rep["notes"]))

    def test_03_edit_vanilla_item(self):
        m = copy.deepcopy(self.model)
        it = m["items"]["13"]
        it["name"] = "Oracion X"
        it["price"] = 4500
        it["help"] = "A holy sword that\nblazes with light."
        it["weight"] = 12
        it["str"] = 12
        it["int"] = 0
        res = self.build(m)
        self.check_roundtrip(res)
        p = res["rom"]
        row = 0x08616F60 + 36 * 13
        self.assertEqual(u16(p, row + 2), 4500)
        self.assertEqual(p[row - 0x08000000 + 0x0B], 12)
        self.assertEqual(p[row - 0x08000000 + 0x13], 12)
        self.assertEqual(p[row - 0x08000000 + 0x14], 0)
        nid = u16(p, row)
        self.assertEqual(E._name_decode(p, nid)[0], "Oracion X")
        hid = u16(p, row + 4)
        # help 54 is shared with class 61: the edited item moves to a new help id
        self.assertNotEqual(hid, 54)
        self.assertEqual(read_help(p, hid), "A holy sword that\nblazes with light.")
        crow = 0x08615228 + 0x58 * 61
        self.assertEqual(u16(p, crow + 0x30), 54)
        self.assertEqual(read_help(p, 54), self.model["classes"]["61"]["help"])
        self.assertIn("help id 54 is shared", "\n".join(res["report"]["notes"]))
        # the rest of the item and class tables are untouched
        self.assertEqual(p[0x08616F60 - 0x08000000:row - 0x08000000],
                         BASE[0x08616F60 - 0x08000000:row - 0x08000000])
        # the help bank1 is relocated (whole table + texts copied to the tail):
        # ~58 KB of data, but only two dozen ranges, all data
        rep = res["report"]
        self.assertEqual(rep["new_classes"], [])
        self.assertEqual(rep["new_items"], [])
        self.assertLess(rep["changed_bytes"], 70000)
        self.assertLess(len(rep["ranges"]), 1500)
        self.assertTrue(all(u32(p, a) == 0x087E0000 for a in HELP_POOLS))
        # only some pool words (help bank1 relocation) plus row + name + help
        addrs = [a for a, _l in rep["ranges"]]
        self.assertTrue(any(0x08616F60 <= a < 0x08618A60 for a in addrs))
        self.assertTrue(any(a >= 0x087D7000 for a in addrs))
        # determinism
        self.assertEqual(E.build(BASE, copy.deepcopy(m))["rom"], p)

    def test_04_edit_vanilla_class(self):
        m = copy.deepcopy(self.model)
        c = m["classes"]["13"]
        self.assertEqual(c["name"], "Swordmaster")
        c["name"] = "Blademaster"
        c["help"] = "A master of the\nblade, by choice."
        c["combat"]["weapon_power"] = 110
        c["combat"]["x55"] = 85
        c["growth"]["hp"][0] = 125
        c["flags"] = 5
        res = self.build(m)
        self.check_roundtrip(res)
        p = res["rom"]
        row = 0x08615228 + 0x58 * 13
        self.assertEqual(p[row - 0x08000000 + 0x54], 110)
        self.assertEqual(p[row - 0x08000000 + 0x55], 85)
        self.assertEqual(p[row - 0x08000000 + 0x42], 125)
        self.assertEqual(u16(p, row + 0x18), 5)
        nid = u16(p, row)
        self.assertEqual(E._name_decode(p, nid)[0], "Blademaster")
        hid = u16(p, row + 0x30)
        self.assertEqual(read_help(p, hid), "A master of the\nblade, by choice.")
        # neighbours untouched
        self.assertEqual(p[0x08615228 - 0x08000000:row - 0x08000000],
                         BASE[0x08615228 - 0x08000000:row - 0x08000000])
        rep = res["report"]
        self.assertEqual(rep["new_classes"], [])
        self.assertEqual(rep["new_items"], [])
        self.assertLess(rep["changed_bytes"], 70000)
        self.assertLess(len(rep["ranges"]), 1500)

    def test_05_new_classes_not_at_end(self):
        m = copy.deepcopy(self.model)
        for slot in (60, 62):
            rec = copy.deepcopy(self.rev6["classes"][str(slot)])
            rec["name"] = {60: "Spellblade", 62: "Berserker"}[slot]
            m["classes"][str(slot)] = rec
        res = self.build(m)
        self.check_roundtrip(res)
        rep = res["report"]
        self.assertEqual(rep["new_classes"], [60, 62])
        self.assertEqual(rep["new_items"], [])
        self.assertEqual(rep["name_ids"], {345: "Spellblade", 354: "Berserker"})
        self.assertEqual(rep["help_ids"], {384: "new class 60 help", 385: "new class 62 help"})
        p = res["rom"]
        # grid counts 14 + 2 = 16, appends in slot order (60 then 62)
        self.assertEqual(u32(p, 0x0860E2B4), 16)
        self.assertEqual(u32(p, 0x0860E2C4), 16)
        self.assertEqual(read_list(p, 0x087D7100, 16),
                         [1, 3, 5, 7, 9, 11, 13, 14, 17, 19, 22, 26, 27, 29, 60, 62])
        self.assertEqual(read_list(p, 0x087D7140, 16),
                         [2, 4, 6, 8, 10, 12, 15, 16, 18, 20, 21, 26, 28, 29, 60, 62])
        self.assertEqual(u32(p, 0x0860E2A8), 0x087D7100)
        self.assertEqual(u32(p, 0x0860E2AC), 0x087D7140)
        self.assertEqual(u32(p, 0x0860E2B8), 0x087D7140)
        self.assertEqual(u32(p, 0x0860E2BC), 0x087D7100)
        # g7: 3 + 2 = 5, slot order
        self.assertEqual(read_list(p, 0x087D7460, 5), [30, 31, 74, 60, 62])
        self.assertEqual(read_list(p, 0x087D7480, 5), [30, 31, 74, 60, 62])
        self.assertEqual(u16(p, 0x0860E230), 5)
        # rows 61 and 63 are untouched vanilla records
        for cid in (61, 63):
            row = 0x08615228 + 0x58 * cid
            self.assertEqual(p[row - 0x08000000:row - 0x08000000 + 0x58],
                             BASE[row - 0x08000000:row - 0x08000000 + 0x58])
        # new rows decode
        for slot, nm in ((60, "Spellblade"), (62, "Berserker")):
            row = 0x08615228 + 0x58 * slot
            self.assertEqual(E._name_decode(p, u16(p, row))[0], nm)
            self.assertEqual(read_help(p, u16(p, row + 0x30)),
                             self.rev6["classes"][str(slot)]["help"])
            self.assertEqual(u16(p, row + 0x18), 7)
            self.assertEqual(p[row - 0x08000000 + 0x08], 1)
            self.assertEqual(p[row - 0x08000000 + 0x0B], slot)
        # shop untouched (no new items)
        self.assertEqual(u32(p, T1_POOLS[0]), 0x086224E4)
        self.assertEqual(read_t1(p), read_t1(BASE))
        self.assertEqual(u32(p, HELP_POOLS[0]), 0x087E0000)

    def test_06_new_item_tier13_only(self):
        m = copy.deepcopy(self.model)
        rec = copy.deepcopy(self.rev6["items"]["192"])
        rec["name"] = "Dawnblade"
        m["items"]["192"] = rec
        m["stock"]["13"] = m["stock"]["13"] + [192]
        res = self.build(m)
        self.check_roundtrip(res)
        rep = res["report"]
        self.assertEqual(rep["new_classes"], [])
        self.assertEqual(rep["new_items"], [192])
        self.assertEqual(rep["name_ids"], {345: "Dawnblade"})
        self.assertEqual(rep["help_ids"], {384: "new item 192 help"})
        p = res["rom"]
        tiers = read_t1(p)
        self.assertEqual(tiers[13], [2, 27, 34, 79, 126, 191, 192])
        self.assertEqual(tiers[0], [1, 50, 71, 82, 91, 112, 124, 125, 165, 169, 175, 176])
        self.assertEqual(tiers[16], [28, 40, 46, 59, 67, 72, 92, 166, 170])
        self.assertTrue(all(u32(p, a) == 0x087D7500 for a in T1_POOLS))
        # T2 and the 8-list are copied unchanged with their pools retargeted
        self.assertEqual(u32(p, T2_POOLS[0]), 0x087D7200)
        self.assertEqual(p[0x087D7200 - 0x08000000:0x087D7200 - 0x08000000 + 140],
                         BASE[0x0862258C - 0x08000000:0x0862258C - 0x08000000 + 140])
        self.assertEqual(u32(p, E8_POOLS[0]), 0x087D7300)
        self.assertEqual(p[0x087D7300 - 0x08000000:0x087D7300 - 0x08000000 + 8],
                         BASE[0x08622584 - 0x08000000:0x08622584 - 0x08000000 + 8])
        # old shop region untouched
        self.assertEqual(p[0x086224E4 - 0x08000000:0x08622618 - 0x08000000],
                         BASE[0x086224E4 - 0x08000000:0x08622618 - 0x08000000])
        # item row decode
        row = 0x08618A60
        self.assertEqual(E._name_decode(p, u16(p, row))[0], "Dawnblade")
        self.assertEqual(u16(p, row + 2), 4400)
        self.assertEqual(u16(p, row + 4), 384)
        self.assertEqual(read_help(p, 384), self.rev6["items"]["192"]["help"])
        # no grid / help-bank1 change
        self.assertEqual(u32(p, 0x0860E2A8), u32(BASE, 0x0860E2A8))
        self.assertEqual(u32(p, 0x0860E2B4), 14)
        # help bank1 is relocated (the new item's help text is appended there)
        self.assertTrue(all(u32(p, a) == 0x087E0000 for a in HELP_POOLS))

    def test_07_new_item_not_in_stock_is_only_a_note(self):
        m = self.new_item(192, template=61, name="Thunderpike", price=3500)
        res = self.build(m)
        self.check_roundtrip(res)
        notes = "\n".join(res["report"]["notes"])
        self.assertIn("not listed in stock", notes)
        p = res["rom"]
        # shop tables untouched
        self.assertEqual(u32(p, T1_POOLS[0]), 0x086224E4)
        self.assertEqual(read_t1(p), read_t1(BASE))
        self.assertEqual(E._name_decode(p, u16(p, 0x08618A60))[0], "Thunderpike")

    def test_08_errors(self):
        # name problems (new class)
        e = self.errs_of(self.new_class(name="Bad#Name"))
        self.assertIn("name", e)
        e = self.errs_of(self.new_class(name="A" * 17))
        self.assertIn("16", e)
        e = self.errs_of(self.new_class(name=""))
        self.assertIn("name is missing", e)
        # help problems
        e = self.errs_of(self.new_class(help="x" * 33))
        self.assertIn("32", e)
        e = self.errs_of(self.new_class(help="bad @ char"))
        self.assertIn("@", e)
        m = copy.deepcopy(self.model)
        m["classes"]["60"] = copy.deepcopy(self.rev6["classes"]["60"])
        del m["classes"]["60"]["help"]
        e = self.errs_of(m)
        self.assertIn("help", e)
        # templates
        e = self.errs_of(self.new_class(template=2))
        self.assertIn("template", e)
        e = self.errs_of(self.new_class(template=0))
        self.assertIn("template", e)
        e = self.errs_of(self.new_class(template=60))
        self.assertIn("template", e)
        e = self.errs_of(self.new_item(template=192))
        self.assertIn("template", e)
        # slots
        m = copy.deepcopy(self.model)
        m["classes"]["50"] = copy.deepcopy(self.rev6["classes"]["60"])
        e = self.errs_of(m)
        self.assertIn("only the new-class slots", e)
        m = copy.deepcopy(self.model)
        m["items"]["180"] = copy.deepcopy(self.rev6["items"]["192"])
        e = self.errs_of(m)
        self.assertIn("only slots", e)
        # stock
        m = copy.deepcopy(self.model)
        m["stock"]["99"] = [1]
        e = self.errs_of(m)
        self.assertIn("tier", e)
        m = copy.deepcopy(self.model)
        m["stock"]["0"] = m["stock"]["0"] + [192]      # 192 is not a new item here
        e = self.errs_of(m)
        self.assertIn("192", e)
        # value ranges
        m = self.new_class(name="Rangebad")
        m["classes"]["60"]["growth"]["hp"][0] = 999
        e = self.errs_of(m)
        self.assertIn("hp[0] is 999", e)
        m = self.new_item(price=70000)
        e = self.errs_of(m)
        self.assertIn("price", e)
        m = copy.deepcopy(self.model)
        m["items"]["13"]["price"] = -1
        e = self.errs_of(m)
        self.assertIn("price", e)
        m = self.new_item(elem_res=[0, 0, 0, 0, 0, 200])
        e = self.errs_of(m)
        self.assertIn("elem_res", e)
        # edited vanilla name with a character the font lacks
        m = copy.deepcopy(self.model)
        m["items"]["13"]["name"] = "A/B"
        e = self.errs_of(m)
        self.assertIn("name", e)
        # model shape
        r = E.build(BASE, [])
        self.assertFalse(r["ok"])
        self.assertIn("model must be a JSON object", "\n".join(r["errors"]))
        m = copy.deepcopy(self.model)
        m["schema"] = 99
        e = self.errs_of(m)
        self.assertIn("schema", e)
        m = copy.deepcopy(self.model)
        del m["classes"]["13"]
        e = self.errs_of(m)
        self.assertIn("13", e)
        # bad base ROM
        r = E.build(b"not a rom", copy.deepcopy(self.model))
        self.assertFalse(r["ok"])
        self.assertIn("base ROM", "\n".join(r["errors"]))
        with self.assertRaises(ValueError):
            E.default_model(b"x" * 100)
        with tempfile.NamedTemporaryFile(suffix=".gba", delete=False) as f:
            f.write(b"x" * 100)
            tmp = f.name
        try:
            lr = E.load_rom(tmp)
            self.assertFalse(lr["ok"])
            self.assertIn("USA ROM", lr["error"])
        finally:
            os.unlink(tmp)

    def test_09_icons(self):
        raws = {}
        for iid in (1, 13, 50, 61, 156, 192, 197, 198, 199):
            png = E.icon_png(BASE, iid)
            self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
            i = 8
            chunks = []
            while i < len(png):
                n = struct.unpack(">I", png[i:i + 4])[0]
                tag = png[i + 4:i + 8]
                data = png[i + 8:i + 8 + n]
                crc = struct.unpack(">I", png[i + 8 + n:i + 12 + n])[0]
                self.assertEqual(crc, zlib.crc32(tag + data) & 0xFFFFFFFF)
                chunks.append((tag, data))
                i += 12 + n
            self.assertEqual([c[0] for c in chunks], [b"IHDR", b"IDAT", b"IEND"])
            self.assertEqual(struct.unpack(">IIBBBBB", chunks[0][1]), (64, 64, 8, 6, 0, 0, 0))
            raw = zlib.decompress(chunks[1][1])
            self.assertEqual(len(raw), 64 * 257)
            self.assertTrue(all(raw[y * 257] == 0 for y in range(64)))
            self.assertEqual(E.icon_png(BASE, iid), png)      # deterministic
            raws[iid] = raw
        # icons are not blank: some opaque and some transparent pixel
        raw = raws[13]
        opaque = sum(1 for y in range(64) for x in range(64) if raw[y * 257 + 1 + x * 4 + 3] == 255)
        clear = sum(1 for y in range(64) for x in range(64) if raw[y * 257 + 1 + x * 4 + 3] == 0)
        self.assertGreater(opaque, 100)
        self.assertGreater(clear, 100)
        self.assertEqual(E.icon_png(BASE, 197)[:8], b"\x89PNG\r\n\x1a\n")
        # ids outside the stock item slots 0..199 are refused
        for bad in (200, 204, 205, 255):
            with self.assertRaises(ValueError):
                E.icon_png(BASE, bad)
        with self.assertRaises(ValueError):
            E.icon_png(BASE, 256)
        with self.assertRaises(ValueError):
            E.icon_png(BASE, -1)

    def test_10_templates(self):
        self.assertEqual(
            E.template_classes(BASE),
            [1, 3, 5, 7, 9, 11, 13, 14, 15, 16, 17, 18, 19, 21, 22, 23, 24, 25, 26, 27,
             29, 30, 31, 32, 33, 34, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48,
             49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59])
        self.assertEqual(E.template_items(BASE), list(range(1, 192)))
        # the Soldier (class 1) has pre_b 1; the engine maps req overrides onto it
        self.assertEqual(self.model["classes"]["1"]["req"]["pre_b"], 1)
        # the vanilla slot 62 has pre_b 0 (its record differs from the Soldier here)
        self.assertEqual(self.model["classes"]["62"]["req"]["pre_b"], 0)
        self.assertEqual(self.model["classes"]["13"]["req"]["pre_b"], 7)

    def test_11_shared_ids_get_new_ids(self):
        # 1) a new item that takes a stock name: its own free name id, stock untouched
        m = copy.deepcopy(self.model)
        rec = copy.deepcopy(self.rev6["items"]["192"])
        rec["name"] = "Oracion"        # same text as item 13's name id 60
        m["items"]["192"] = rec
        m["stock"]["0"] = m["stock"]["0"] + [192]
        res = self.build(m)
        self.check_roundtrip(res)
        p = res["rom"]
        row192 = 0x08618A60
        nid192 = u16(p, row192)
        nid13 = u16(p, 0x08616F60 + 36 * 13)
        self.assertEqual(E._name_decode(p, nid192)[0], "Oracion")
        self.assertEqual(E._name_decode(p, nid13)[0], "Oracion")
        self.assertNotEqual(nid192, nid13)

        # 2) editing one record of a shared help id moves only that record
        groups = {}
        for cid in range(85):
            hid = self.model["classes"][str(cid)]["help_id"]
            groups.setdefault(hid, []).append(("class", cid))
        for iid in range(197):
            hid = self.model["items"][str(iid)]["help_id"]
            groups.setdefault(hid, []).append(("item", iid))
        shared = sorted(h for h, rs in groups.items()
                        if len(rs) >= 2 and 0 < h < 0x200
                        and all(r[0] == "item" for r in rs)
                        and all(self.model["items"][str(r[1])]["help_editable"] for r in rs))
        self.assertTrue(shared, "no shared editable item help id found")
        hid = shared[0]
        recs = [r for r in groups[hid] if r[0] == "item"]
        m = copy.deepcopy(self.model)
        edited = recs[0][1]
        m["items"][str(edited)]["help"] = "Changed help for\none item only."
        res = self.build(m)
        self.check_roundtrip(res)
        p = res["rom"]
        row = 0x08616F60 + 36 * edited
        new_hid = u16(p, row + 4)
        self.assertNotEqual(new_hid, hid)
        self.assertEqual(read_help(p, new_hid), "Changed help for\none item only.")
        # the other record still holds the old help text
        other = recs[1][1]
        orow = 0x08616F60 + 36 * other
        self.assertEqual(u16(p, orow + 4), hid)
        self.assertEqual(read_help(p, hid), self.model["items"][str(other)]["help"])
        notes = "\n".join(res["report"]["notes"])
        self.assertIn("help id %d is shared" % hid, notes)

    def test_12_shared_name_edit(self):
        # find a stock name id used by two records with the same text and edit one
        groups = {}
        for cid in range(85):
            if self.model["classes"][str(cid)]["new"]:
                continue
            nid = None
            row = 0x08615228 + 0x58 * cid
            nid = u16(BASE, row)
            groups.setdefault(nid, []).append(("class", cid))
        for iid in range(192):
            row = 0x08616F60 + 36 * iid
            groups.setdefault(u16(BASE, row), []).append(("item", iid))
        cand = None
        for nid, rs in sorted(groups.items()):
            if len(rs) < 2:
                continue
            texts = set()
            for kind, idx in rs:
                row = (0x08615228 + 0x58 * idx) if kind == "class" else (0x08616F60 + 36 * idx)
                texts.add(E._name_decode(BASE, u16(BASE, row))[0])
            if len(texts) == 1 and list(texts)[0] and "?" not in list(texts)[0] and '"' not in list(texts)[0]:
                cand = (nid, rs, list(texts)[0])
                break
        self.assertIsNotNone(cand, "no shared stock name id found")
        nid, rs, old = cand
        kind, idx = rs[0]
        m = copy.deepcopy(self.model)
        if kind == "class":
            m["classes"][str(idx)]["name"] = "Renamed"
            row = 0x08615228 + 0x58 * idx
        else:
            m["items"][str(idx)]["name"] = "Renamed"
            row = 0x08616F60 + 36 * idx
        res = self.build(m)
        self.check_roundtrip(res)
        p = res["rom"]
        new_nid = u16(p, row)
        self.assertNotEqual(new_nid, nid)
        self.assertEqual(E._name_decode(p, new_nid)[0], "Renamed")
        # the other record keeps the old id and text
        okind, oidx = rs[1]
        orow = (0x08615228 + 0x58 * oidx) if okind == "class" else (0x08616F60 + 36 * oidx)
        self.assertEqual(u16(p, orow), nid)
        self.assertEqual(E._name_decode(p, nid)[0], old)
        self.assertIn("name id %d is shared" % nid, "\n".join(res["report"]["notes"]))

    def test_13_class_variants(self):
        # The female variants (the UI shows them): +0x09 "variant of" on the
        # alias rows, and the class-change grid's male/female column pairing
        # for the distinct female classes (Valkyrie, Siren, Witch, Dragon Tamer).
        c = self.model["classes"]
        for cid, parent in ((2, 1), (4, 3), (6, 5), (8, 7), (10, 9), (12, 11), (20, 19), (28, 27)):
            self.assertEqual(c[str(cid)]["tree"], 2, "class %d tree" % cid)
            self.assertEqual(c[str(cid)]["base"], parent)
            self.assertEqual(c[str(cid)]["variant_of"], parent)
            self.assertEqual(c[str(cid)]["counterpart"], parent)
            self.assertEqual(c[str(parent)]["counterpart"], cid)
        for male, female in ((1, 2), (3, 4), (5, 6), (7, 8), (9, 10), (11, 12), (13, 15), (14, 16),
                             (17, 18), (19, 20), (22, 21), (27, 28)):
            self.assertEqual(c[str(male)]["counterpart"], female, "class %d counterpart" % male)
            self.assertEqual(c[str(female)]["counterpart"], male, "class %d counterpart" % female)
        # distinct female classes: no +0x09 parent, own stats
        for cid, male in ((15, 13), (16, 14), (18, 17), (21, 22)):
            self.assertEqual(c[str(cid)]["tree"], 2)
            self.assertEqual(c[str(cid)]["base"], 0)
            self.assertIsNone(c[str(cid)]["variant_of"])
            self.assertEqual(c[str(cid)]["counterpart"], male)
            self.assertEqual(c[str(male)]["tree"], 1)
        # gender-neutral and free slots have no variant
        for cid in (0, 26, 29, 60, 64, 65):
            self.assertIsNone(c[str(cid)]["variant_of"], "class %d" % cid)
            self.assertIsNone(c[str(cid)]["counterpart"], "class %d" % cid)
        self.assertEqual(c["64"]["base"], 255)
        # the variant fields are read-only facts: building the default model
        # still reproduces the stock ROM, and editing a variant's stats does
        # not change the +0x09 link
        self.assertEqual(self.build(self.model)["rom"], BASE)
        m = copy.deepcopy(self.model)
        m["classes"]["2"]["req"]["hp"] = 77
        res = self.build(m)
        p = res["rom"]
        self.assertEqual(p[0x08615228 - 0x08000000 + 0x58 * 2 + 0x09], 1)
        self.assertEqual(p[0x08615228 - 0x08000000 + 0x58 * 1 + 0x09], 0)

    def test_14_extra_items_and_extended_names(self):
        """rev7: eight new items (192-199) and name ids 489+ (the character-name pool
        moved to the tail so the freed bytes hold the extended name pointers)."""
        self.assertEqual(len(self.rev7["items"]), 200)
        for iid in (197, 198, 199):
            self.assertTrue(self.rev7["items"][str(iid)]["new"])
        res = self.build(self.rev7)
        self.check_roundtrip(res)
        rep = res["report"]
        self.assertEqual(rep["sha1_patched"], "1144ee0a0f196f5959d1281751791dd02cdb0536")
        self.assertEqual(rep["changed_bytes"], 67705)
        self.assertEqual(len(rep["ranges"]), 2263)
        self.assertEqual(len(res["ips"]), 70659)
        self.assertEqual(rep["ips_sha1"], "286b834fc985dfb7a7e06a150241bad29ebf91eb")
        self.assertEqual(len(res["bps"]), 72905)
        self.assertEqual(rep["bps_sha1"], "d1a337698ab19432a9418e394f30d47b678dca10")
        self.assertEqual(rep["new_classes"], [60, 61, 62, 63])
        self.assertEqual(rep["new_items"], [192, 193, 194, 195, 196, 197, 198, 199])
        # name ids: the old nine, plus 489-491 for the three extra items
        self.assertEqual(rep["name_ids"], {
            295: "Dawnblade", 329: "Thunderpike", 353: "Astral Robe", 366: "Sage's Ring",
            427: "Earthshaker", 345: "Spellblade", 354: "Templar", 424: "Berserker",
            469: "Archmage", 489: "Frost Orb", 490: "Storm Crest", 491: "Ember Crest"})
        self.assertEqual(rep["help_ids"][393], "new item 197 help")
        self.assertEqual(rep["help_ids"][394], "new item 198 help")
        self.assertEqual(rep["help_ids"][395], "new item 199 help")
        p = res["rom"]
        # the three extra item rows
        for iid, nid, price, helpid, name, helptext in (
                (197, 489, 2800, 393, "Frost Orb",
                 "An orb of ever-frozen water that\ncalms the mind and steadies\nthe bearer's spells.\nSpell DEF 12. INT+4.\nNew accessory."),
                (198, 490, 3000, 394, "Storm Crest",
                 "A crest like a forked bolt of\nlightning, worn to quicken\nthe bearer's step.\nSpell DEF 8. AGI+5.\nNew accessory."),
                (199, 491, 3000, 395, "Ember Crest",
                 "A crest shaped like a leaping\nflame, worn to lend the bearer's\narm a forge's heat.\nSpell DEF 8. STR+5.\nNew accessory.")):
            row = 0x08616F60 + 36 * iid
            self.assertEqual(u16(p, row), nid)
            self.assertEqual(u16(p, row + 2), price)
            self.assertEqual(u16(p, row + 4), helpid)
            self.assertEqual(p[row - 0x08000000 + 6], 16)      # kind: accessory
            self.assertEqual(p[row - 0x08000000 + 8], 5)       # category: accessory
            self.assertEqual(E._name_decode(p, nid)[0], name)
            self.assertEqual(read_help(p, helpid), helptext)
            self.assertEqual(rep["name_ids"][nid], name)
        # 197-199 show in the first shop (tier 0) after the five earlier new items
        self.assertEqual(read_t1(p, u32(p, T1_POOLS[0]))[0],
                         [1, 50, 71, 82, 91, 112, 124, 125, 165, 169, 175, 176,
                          192, 193, 194, 195, 196, 197, 198, 199])
        # extended name pointers: ids 489+ live in the freed bytes right after the
        # name pointer table; only the nine reused free ids (for the new classes and
        # the first five items) differ among the older pointers
        for nid in range(489, 492):
            self.assertGreaterEqual(u32(p, 0x08623678 + 4 * nid), 0x087D7000)
        free_nids = {295, 329, 345, 353, 354, 366, 424, 427, 469}
        for nid in range(489):
            a = 0x08623678 + 4 * nid
            if nid in free_nids:
                self.assertNotEqual(u32(p, a), u32(BASE, a), "free name id %d should be reused" % nid)
            else:
                self.assertEqual(u32(p, a), u32(BASE, a), "name id %d must keep its pointer" % nid)
        # the 830 character-name pointers were retargeted to the copy at 0x087F0000,
        # byte-for-byte the old pool at 0x08623E1C
        self.assertEqual(p[0x7F0000:0x7F0000 + 5820], BASE[0x623E1C:0x623E1C + 5820])
        for i in range(830):
            old = u32(BASE, 0x086254D8 + 4 * i)
            self.assertEqual(u32(p, 0x086254D8 + 4 * i), 0x087F0000 + (old - 0x08623E1C))
        # the base of the character-name pointer table itself is untouched (22 code
        # pools still point at 0x086254D8); e.g. the first name's text is the same
        old0 = u32(p, 0x086254D8)
        self.assertEqual(p[old0 - 0x08000000:old0 - 0x08000000 + 8],
                         BASE[0x623E1C:0x623E1C + 8])

    def test_15_class_chibi(self):
        """The class-change grid chibi: 16x32 PNGs decoded from the ROM's raw
        8-tile class sprite blocks with the grid's bright OBJ palette 0
        (0x0861E0E8).  The grid caches 11 chibis per tab, so the new classes
        60..63 show class 22's chibi (the 11th slot); classes without a
        decoded grid sprite return None."""
        def rgba(png):
            i, chunks = 8, []
            while i < len(png):
                n = struct.unpack(">I", png[i:i + 4])[0]
                tag = png[i + 4:i + 8]
                data = png[i + 8:i + 8 + n]
                crc = struct.unpack(">I", png[i + 8 + n:i + 12 + n])[0]
                self.assertEqual(crc, zlib.crc32(tag + data) & 0xFFFFFFFF)
                chunks.append((tag, data))
                i += 12 + n
            self.assertEqual([c[0] for c in chunks], [b"IHDR", b"IDAT", b"IEND"])
            self.assertEqual(struct.unpack(">IIBBBBB", chunks[0][1]), (16, 32, 8, 6, 0, 0, 0))
            raw = zlib.decompress(chunks[1][1])
            self.assertEqual(len(raw), 32 * 65)
            self.assertTrue(all(raw[y * 65] == 0 for y in range(32)))
            return raw

        def expected(off):
            if isinstance(off, tuple):
                tiles = (BASE[off[0] - 0x08000000:off[0] - 0x08000000 + 64] +
                         BASE[off[1] - 0x08000000:off[1] - 0x08000000 + 192])
            else:
                tiles = BASE[off - 0x08000000:off - 0x08000000 + 256]
            pal = [struct.unpack_from("<H", BASE, 0x61E0E8 + 2 * i)[0] for i in range(16)]
            out = bytearray()
            for y in range(32):
                out += b"\x00"
                for x in range(16):
                    t = (y // 16) * 4 + ((y // 8) % 2) * 2 + (x // 8)
                    b = tiles[t * 32 + (y % 8) * 4 + (x % 8) // 2]
                    c = (b >> 4) if (x % 8) % 2 else (b & 0x0F)
                    v = pal[c]
                    out += bytes((((v & 31) * 255) // 31, (((v >> 5) & 31) * 255) // 31,
                                  (((v >> 10) & 31) * 255) // 31, 0 if c == 0 else 255))
            return bytes(out)

        png1 = E.class_chibi_png(BASE, 1)
        self.assertEqual(png1[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(E.class_chibi_png(BASE, 1), png1)            # deterministic
        raw1 = rgba(png1)
        self.assertEqual(raw1, expected(0x0831A8A4))                  # class 1 = first block
        opaque = sum(1 for y in range(32) for x in range(16) if raw1[y * 65 + 1 + x * 4 + 3] == 255)
        clear = sum(1 for y in range(32) for x in range(16) if raw1[y * 65 + 1 + x * 4 + 3] == 0)
        self.assertGreater(opaque, 100)
        self.assertGreater(clear, 100)
        self.assertEqual(rgba(E.class_chibi_png(BASE, 13)), expected(0x083350C4))
        # class 19's block is split: tiles 0-1 at 0x08341E44, tiles 2-7 at 0x08342744
        self.assertEqual(rgba(E.class_chibi_png(BASE, 19)), expected((0x08341E44, 0x08342744)))
        # the grid caches 11 chibis: 26/27/29 and the new 60..63 reuse class 22's
        for cid in (26, 27, 29, 60, 61, 62, 63):
            self.assertEqual(E.class_chibi_source(cid), {"source": 22, "reused": True, "decoded": True}, cid)
            self.assertEqual(E.class_chibi_png(BASE, cid), E.class_chibi_png(BASE, 22), cid)
        self.assertEqual(E.class_chibi_source(22), {"source": 22, "reused": False, "decoded": True})
        # no decoded chibi: female-only rows, class 28 (female-list slot 10 = class 21),
        # monsters, unused rows, and the art-less 64..84
        for cid in (0, 2, 4, 6, 8, 10, 12, 15, 16, 18, 20, 21, 28, 36, 59, 64, 84):
            self.assertFalse(E.class_chibi_source(cid)["decoded"], cid)
            self.assertIsNone(E.class_chibi_png(BASE, cid), cid)
        self.assertEqual(E.class_chibi_source(28)["source"], 21)
        with self.assertRaises(ValueError):
            E.class_chibi_png(BASE, 85)
        with self.assertRaises(ValueError):
            E.class_chibi_png(BASE, -1)

    def test_16_vanilla_limits(self):
        """Standalone (vanilla) scope: only the four unused class rows 60-63
        and the eight spare item rows 192-199 can hold new records, and a mod
        can use at most the 26 spare help ids as unique help texts; a 27th
        unique text is refused and the message tells the author to share a
        help card."""
        self.assertEqual(E.NEW_CLASS_SLOTS, [60, 61, 62, 63])
        self.assertEqual(E.NEW_ITEM_SLOTS, list(range(192, 200)))
        self.assertEqual(len(E.NEW_HELP_IDS), 26)
        # a new class outside 60..63 is refused (the other placeholder rows are
        # not safe for the stock program)
        for cid in (64, 66, 77, 84):
            bad = copy.deepcopy(self.rev6)
            bad["classes"][str(cid)] = copy.deepcopy(bad["classes"]["60"])
            bad["classes"][str(cid)]["name"] = "Intruder"
            errs = self.errs_of(bad)
            self.assertIn("class %d: only the new-class slots (60-63) may hold a new class" % cid, errs)
        # a new item outside 192..199 is refused; after 199 the model has no
        # such slot at all
        bad = copy.deepcopy(self.rev6)
        bad["items"]["191"] = copy.deepcopy(bad["items"]["192"])
        bad["items"]["191"]["name"] = "Intruder"
        errs = self.errs_of(bad)
        self.assertIn("item 191: only slots 192..199 may hold a new item", errs)
        bad = copy.deepcopy(self.rev6)
        bad["items"]["204"] = copy.deepcopy(bad["items"]["192"])
        bad["items"]["204"]["name"] = "Intruder"
        errs = self.errs_of(bad)
        self.assertIn("unknown slot", errs)
        # more unique help texts than the spare ids: with fewer spare ids than
        # new content (rev6 needs 9), the build refuses and says to share
        old = E.NEW_HELP_IDS
        try:
            E.NEW_HELP_IDS = E.NEW_HELP_IDS[:3]
            res = E.build(BASE, copy.deepcopy(self.rev6))
            self.assertFalse(res["ok"])
            joined = "\n".join(res["errors"])
            self.assertIn("no free help id left", joined)
            self.assertIn("share its help card", joined)
            self.assertIn("3 spare help ids", joined)
        finally:
            E.NEW_HELP_IDS = old
        # identical help texts share one help id: rev7 (4 classes + 8 items)
        # gives its 12 entries only 12 spare ids and builds fine
        res = self.build(copy.deepcopy(self.rev7))
        self.assertGreaterEqual(len(set(u16(res["rom"], 0x08616F60 + 36 * iid + 4) for iid in range(192, 200))), 1)
        for k, iid in enumerate(range(192, 200)):
            hid = u16(res["rom"], 0x08616F60 + 36 * iid + 4)
            self.assertIn(hid, E.NEW_HELP_IDS)
            self.assertEqual(read_help(res["rom"], hid), self.rev7["items"][str(iid)]["help"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
