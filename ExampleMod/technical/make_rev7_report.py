"""Regenerate `final_report.txt` for rev7 (NewClassesAndItems) from the build artifacts.

Run from anywhere:  python ExampleMod/technical/make_rev7_report.py

Inputs, all read from this script's folder (`ExampleMod/technical/`):
  - rev7.gba           the patched ROM
  - rev7_report.json   the engine build report
  - rev7.ips, rev7.bps the two patch files (only their sizes are printed)
The raw build artifacts (rev7.gba / .ips / .bps) are **not shipped** in this repository:
they come from a rebuild of `tests/rev7_model.json` (see REV7.md "Rebuilding"); copy them
next to this script (or set KOL_REV7_DIR to the folder that holds them) before running.
The base ROM is $KOL_BASE_ROM, else `data/totkol.gba` at the repository root. `final_report.txt`
is shipped and does not need to be regenerated unless the model or builder changes.
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
MODEL = os.path.join(ROOT, "tests", "rev7_model.json")
B = 0x08000000


def _find_base():
    env = os.environ.get("KOL_BASE_ROM")
    if env:
        return env
    cands = [
        os.path.join(ROOT, "data", "totkol.gba"),
        os.path.join(os.environ.get("APPDATA", ""), "KnightOfLodisRecomp", "totkol.gba"),
    ]
    for c in cands:
        if c and os.path.isfile(c):
            return c
    return cands[0]


def main():
    sys.path.insert(0, ROOT)
    import engine

    raw_dir = os.environ.get("KOL_REV7_DIR") or HERE
    p_rom = os.path.join(raw_dir, "rev7.gba")
    p_rep = os.path.join(raw_dir, "rev7_report.json")
    if not os.path.isfile(p_rep):
        p_rep = os.path.join(HERE, "rev7_report.json")
    p_ips = os.path.join(raw_dir, "rev7.ips")
    p_bps = os.path.join(raw_dir, "rev7.bps")
    missing = [p for p in (p_rom, p_ips, p_bps) if not os.path.isfile(p)]
    if missing:
        print("missing rev7 build artifacts (not shipped; rebuild from the model first):")
        for p in missing:
            print("  ", p)
        print("  see REV7.md 'Rebuilding'; raw files: rev7.gba / rev7.ips / rev7.bps / rev7_report.json")
        return 1
    base_path = _find_base()
    if not os.path.isfile(base_path):
        print("base ROM not found: %s (set KOL_BASE_ROM or put data/totkol.gba in the repo root)" % base_path)
        return 1

    base = open(base_path, "rb").read()
    r7 = open(p_rom, "rb").read()
    rep = json.load(open(p_rep, encoding="utf-8"))
    m = json.load(open(MODEL, encoding="utf-8"))

    def u16(a):
        return struct.unpack_from("<H", r7, a - B)[0]

    def u32(a):
        return struct.unpack_from("<I", r7, a - B)[0]

    changed = sum(1 for i in range(0x800000) if base[i] != r7[i])
    out = []
    out.append("NewClassesAndItems.ips (rev7) build report")
    out.append("base ROM  sha1 %s  (%d bytes)" % (rep["sha1_base"], len(base)))
    out.append("patched   sha1 %s  (%d bytes)" % (rep["sha1_patched"], len(r7)))
    out.append("NewClassesAndItems.ips sha1 %s  (%d bytes)" % (rep["ips_sha1"], os.path.getsize(p_ips)))
    out.append("NewClassesAndItems.bps sha1 %s  (%d bytes)" % (rep["bps_sha1"], os.path.getsize(p_bps)))
    out.append("IPS changed bytes (counted vs base): %d ; differing bytes: %d" % (rep["changed_bytes"], changed))
    out.append("")
    out.append("== ROM ranges written ==")
    for w in rep["writes"]:
        a = w["addr"]
        n = w["len"]
        out.append("%08x..%08x  %4d B  %s" % (a, a + n, n, w["label"]))
    out.append("")
    out.append("== ranges that actually differ from the base ROM ==")
    for a, n in rep["ranges"]:
        out.append("%08x..%08x  (%d B)" % (a, a + n, n))
    out.append("")
    out.append("== help ids (relocated bank1, new entries) ==")
    offs = {h: u16(0x087E0000 + 2 * h) for h in range(384, 396)}
    order = [("class", 60 + h - 384) for h in range(384, 388)] + [("item", 192 + h - 388) for h in range(388, 396)]
    for k, (kind, i) in enumerate(order):
        hid = 384 + k
        d = m["classes"][str(i)] if kind == "class" else m["items"][str(i)]
        enc, errs = engine._encode_help(d["help"])
        assert not errs, (hid, errs)
        pages = (len(d["help"].strip("\n").split("\n")) + 1) // 2
        out.append("help id %d (0x%03X) = %s  (new bank1 offset 0x%04X, %d bytes, %d pages)" % (hid, hid, d["name"], offs[hid], len(enc), pages))
    out.append("")
    out.append("== names (nid -> string @ ptr) ==")
    nids = [("item", 295), ("item", 329), ("item", 353), ("item", 366), ("item", 427), ("item", 489), ("item", 490), ("item", 491), ("class", 345), ("class", 354), ("class", 424), ("class", 469)]
    nmap = {295: "Dawnblade", 329: "Thunderpike", 353: "Astral Robe", 366: "Sage's Ring", 427: "Earthshaker", 489: "Frost Orb", 490: "Storm Crest", 491: "Ember Crest", 345: "Spellblade", 354: "Templar", 424: "Berserker", 469: "Archmage"}
    for kind, nid in nids:
        out.append("nid %d (0x%03X) = %-12s ptr %08x" % (nid, nid, nmap[nid], u32(0x08623678 + 4 * nid)))
    out.append("")
    out.append("== engine build notes ==")
    for nt in rep["notes"]:
        out.append(nt)
    out.append("")
    out.append("== note: helps re-encoded in the game's box format: 2 lines/page, line1 ends 0x88, line2 ends 0x8E 0x8A")
    out.append("   (last page 0x8D 0x8A), then 0xFF; '+' = 0x4B, ',' = 0x41, '.' = 0x40.")
    out.append("")
    dst = os.path.join(HERE, "final_report.txt")
    open(dst, "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
    print("wrote", dst, "lines", len(out), "changed", changed)
    print("\n".join(out[:7]))
    print("\n".join(out[-20:]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
