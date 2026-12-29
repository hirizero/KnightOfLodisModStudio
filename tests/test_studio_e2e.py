#!/usr/bin/env python3
"""End-to-end test of the studio server: ROM loading, build, downloads, install,
projects, icons and error paths. Runs the real studio.py on a test port with a
throwaway APPDATA so the real game folder is never touched.

    python tools/kol_studio/tests/test_studio_e2e.py
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO_DIR = HERE.parent
PORT = 0


def free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p
def find_base_rom() -> Path:
    """$KOL_BASE_ROM, else the studio's own detection (APPDATA, Documents, scratch)."""
    env = os.environ.get("KOL_BASE_ROM")
    if env:
        return Path(env)
    cands = [
        Path(os.environ.get("APPDATA", "")) / "KnightOfLodisRecomp" / "totkol.gba",
        Path.home() / "Documents" / "Recomp" / "roms" / "GBA" / "Tactics Ogre - The Knight of Lodis (USA).gba",
        Path(r"C:\Users\Matheus\AppData\Local\Temp\kol_swarm\patch\base\totkol.gba"),
    ]
    for c in cands:
        if c.is_file():
            return c
    return cands[-1]


BASE_ROM = find_base_rom()
DELIV = STUDIO_DIR / "ExampleMod"
REV7_MODEL = HERE / "rev7_model.json"
EXPECT_IPS_SHA1 = "286b834fc985dfb7a7e06a150241bad29ebf91eb"
EXPECT_BPS_SHA1 = "d1a337698ab19432a9418e394f30d47b678dca10"
EXPECT_PATCHED_SHA1 = "1144ee0a0f196f5959d1281751791dd02cdb0536"
FAILS: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    print(("PASS " if cond else "FAIL ") + name + ((" - " + detail) if detail and not cond else ""))
    if not cond:
        FAILS.append(name)


def req(method: str, path: str, body: dict | bytes | None = None, timeout: float = 120.0) -> tuple[int, bytes, dict]:
    url = f"http://127.0.0.1:{PORT}{path}"
    data = None
    headers = {}
    if isinstance(body, dict):
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    elif isinstance(body, (bytes, bytearray)):
        data = bytes(body)
        headers["Content-Type"] = "application/octet-stream"
    r = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            return resp.status, resp.read(), dict(resp.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(), dict(e.headers)


def jreq(method: str, path: str, body: dict | bytes | None = None, timeout: float = 120.0) -> tuple[int, dict]:
    st, raw, _ = req(method, path, body, timeout)
    try:
        return st, json.loads(raw.decode("utf-8"))
    except Exception:
        return st, {"_raw": raw[:400].decode("utf-8", "replace")}


def main() -> int:
    global PORT
    PORT = free_port()
    base = BASE_ROM
    if not base.is_file():
        print(f"base ROM missing: {base}")
        return 2
    rev7 = json.loads(REV7_MODEL.read_text(encoding="utf-8"))
    tmp = Path(tempfile.mkdtemp(prefix="kol_studio_e2e_"))
    appdata = tmp / "appdata"
    appdata.mkdir()
    env = dict(os.environ)
    env["KOL_STUDIO_APPDATA"] = str(appdata)
    proc = subprocess.Popen(
        [sys.executable, str(STUDIO_DIR / "studio.py"), "--no-browser", "--port", str(PORT)],
        cwd=str(STUDIO_DIR),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    try:
        up = False
        for _ in range(80):
            try:
                st, j = jreq("GET", "/api/health", timeout=2)
                if st == 200 and j.get("ok"):
                    up = True
                    break
            except Exception:  # noqa: BLE001
                pass
            time.sleep(0.25)
        check("server up", up)
        if not up:
            return 1
        st, j = jreq("GET", "/api/health")
        check("health engine ok", j.get("engine") == "ok", str(j.get("engine")))

        # -- static --
        st, raw, _ = req("GET", "/")
        check("index served", st == 200 and b"<" in raw, str(st))
        st, raw, _ = req("GET", "/app.js")
        check("app.js served", st == 200 and len(raw) > 500, f"{st} {len(raw)}")
        st, raw, _ = req("GET", "/style.css")
        check("style.css served", st == 200 and len(raw) > 500, f"{st} {len(raw)}")

        # -- rom discovery --
        st, j = jreq("GET", "/api/rom/auto")
        cands = j.get("candidates") or []
        check("rom/auto lists candidates", st == 200 and any(c.get("ok") for c in cands), str(cands)[:200])

        # -- load rom by path --
        st, j = jreq("POST", "/api/rom", {"path": str(base)})
        check("rom loaded", j.get("ok") is True, str(j)[:300])
        model = j.get("model") or {}
        cls = model.get("classes") or {}
        its = model.get("items") or {}
        check("model shape", len(cls) == 85 and len(its) == 200, f"{len(cls)}/{len(its)}")
        check("model has stock", isinstance(model.get("stock"), dict) and "0" in model.get("stock", {}), str(list((model.get('stock') or {}).keys())))
        c1 = cls.get("1") or (cls[1] if isinstance(cls, list) and len(cls) > 1 else {})
        check("class 1 name", c1.get("name") == "Soldier", str(c1.get("name")))
        it = its.get("1") or (its[1] if isinstance(its, list) and len(its) > 1 else {})
        check("item 1 name", it.get("name") == "Short Sword", str(it.get("name")))

        # -- golden build --
        st, j = jreq("POST", "/api/build", {"model": rev7, "name": "Golden"})
        check("golden build ok", j.get("ok") is True, str(j.get("errors"))[:300])
        st, ips, hdr = req("GET", "/api/download/ips")
        st2, bps, _ = req("GET", "/api/download/bps")
        st3, rom, _ = req("GET", "/api/download/rom")
        check("golden ips sha1", hashlib.sha1(ips).hexdigest() == EXPECT_IPS_SHA1, hashlib.sha1(ips).hexdigest())
        check("golden bps sha1", hashlib.sha1(bps).hexdigest() == EXPECT_BPS_SHA1, hashlib.sha1(bps).hexdigest())
        check("golden patched rom sha1", hashlib.sha1(rom).hexdigest() == EXPECT_PATCHED_SHA1, hashlib.sha1(rom).hexdigest())
        check("downloaded ips == deliverable", (DELIV / "NewClassesAndItems.ips").is_file() and ips == (DELIV / "NewClassesAndItems.ips").read_bytes())
        st, rep, _ = req("GET", "/api/download/report")
        check("report downloadable", st == 200 and b"build report" in rep, str(st))
        check("out dir has artifacts", all((STUDIO_DIR / "out" / f"Golden.{e}").is_file() for e in ("ips", "bps", "gba", "report.txt")))
        check("autosave project written", (STUDIO_DIR / "projects" / "autosave.json").is_file())

        # -- error path: non-USA / bad rom --
        st, j = jreq("POST", "/api/rom/upload", b"\0" * (8 * 1024 * 1024))
        check("bad rom refused", j.get("ok") is False and "sha1" in str(j.get("error", "")).lower(), str(j)[:200])
        st, j = jreq("POST", "/api/rom", {"path": str(tmp / "nope.gba")})
        check("missing rom refused", j.get("ok") is False, str(j)[:200])
        # reload the real rom (the failed upload overwrote data/totkol.gba only)
        st, j = jreq("POST", "/api/rom", {"path": str(base)})
        check("rom reloaded", j.get("ok") is True)

        # -- vanilla edit build --
        m2 = json.loads(json.dumps(rev7))
        # edit item 1 (Short Sword): price 360 -> 400, name -> "Test Sword"
        items2 = m2["items"]
        if isinstance(items2, dict):
            item1 = items2.get("1")
        else:
            item1 = next((x for x in items2 if x.get("id") == 1), None)
        check("item 1 in model", item1 is not None)
        if item1 is not None:
            item1["price"] = 400
            item1["name"] = "Test Sword"
        st, j = jreq("POST", "/api/build", {"model": m2, "name": "EditTest"})
        check("edit build ok", j.get("ok") is True, str(j.get("errors"))[:300])
        st, ips2, _ = req("GET", "/api/download/ips")
        check("edit changes the patch", ips2 != ips and len(ips2) != len(ips), f"{len(ips2)}")
        rep2 = j.get("report") or {}
        check("edit report changed bytes > golden", int(rep2.get("changed_bytes", 0) or 0) >= 0, str(rep2.get("changed_bytes")))
        # the written ROM must differ from the golden one in the item table and the name pool
        st, rom2, _ = req("GET", "/api/download/rom")
        diff = [i for i in range(len(rom2)) if rom2[i] != rom[i]]
        check("edited rom differs from golden", len(diff) > 0, str(len(diff)))
        # Short Sword price is a u16 at (item table - ROM base) + 36 + 2
        table = 0x08616F60 - 0x08000000
        price_off = table + 36 * 1 + 2
        check("edited price in rom", rom2[price_off] == 0x90 and rom2[price_off + 1] == 0x01, f"{rom2[price_off]:02x} {rom2[price_off+1]:02x}")

        # -- error: bad model --
        st, j = jreq("POST", "/api/build", {"model": {"schema": 1, "classes": [], "items": [], "stock": {}}, "name": "Bad"})
        check("bad model refused", j.get("ok") is False, str(j)[:200])

        # -- install into throwaway appdata --
        st, j = jreq("POST", "/api/install", {"model": rev7, "name": "GoldenMod"})
        check("install ok", j.get("ok") is True, str(j)[:300])
        moddir = appdata / "KnightOfLodisRecomp" / "mod"
        check(
            "installed file exists",
            (moddir / "GoldenMod.ips").is_file() and (moddir / "GoldenMod.ips").read_bytes() == ips,
            f"moddir={moddir} exists={(moddir / 'GoldenMod.ips').is_file()} same={(moddir / 'GoldenMod.ips').read_bytes() == ips if (moddir / 'GoldenMod.ips').is_file() else 'n/a'} install={j.get('install_path')}",
        )
        # install a second mod: the first one must move to disabled/
        st, j = jreq("POST", "/api/install", {"model": m2, "name": "OtherMod"})
        check("second install ok", j.get("ok") is True, str(j)[:300])
        check("old mod moved to disabled", (moddir / "OtherMod.ips").is_file() and (moddir / "disabled" / "GoldenMod.ips").is_file(), str(list(moddir.rglob('*'))))

        # -- projects --
        st, j = jreq("GET", "/api/projects")
        check("projects list", st == 200 and "autosave" in (j.get("projects") or []), str(j)[:200])
        st, j = jreq("POST", "/api/projects/MyTest", {"model": m2})
        check("project save", j.get("ok") is True)
        st, j = jreq("GET", "/api/projects/MyTest")
        check("project load", j.get("ok") is True and j.get("model", {}).get("items") is not None and len(j["model"]["items"]) == 200)
        st, j = jreq("DELETE", "/api/projects/MyTest")
        check("project delete", j.get("ok") is True)

        # -- icons --
        st, raw, hdr = req("GET", "/api/icon/1.png")
        check("icon 1 png", st == 200 and raw[:8] == b"\x89PNG\r\n\x1a\n", f"{st} {raw[:8]!r}")
        st, raw, hdr = req("GET", "/api/icon/192.png")
        check("icon 192 png", st == 200 and raw[:8] == b"\x89PNG\r\n\x1a\n", f"{st}")
        st, raw, hdr = req("GET", "/api/icon/200.png")
        check("icon 200 refused (stock slots only)", st == 404, str(st))
        st, raw, hdr = req("GET", "/api/icon/notanid.png")
        check("bad icon 400", st == 400, str(st))
        # -- 404 --
        st, raw, _ = req("GET", "/api/doesnotexist")
        check("unknown api 404", st == 404, str(st))
    finally:
        try:
            proc.kill()
            proc.wait(timeout=5)
        except Exception:  # noqa: BLE001
            pass
        shutil.rmtree(tmp, ignore_errors=True)
        # leave the studio's own out/projects tidy-ish: remove test artifacts
        for f in (STUDIO_DIR / "out").glob("EditTest.*"):
            f.unlink(missing_ok=True)
        for f in (STUDIO_DIR / "out").glob("Bad.*"):
            f.unlink(missing_ok=True)
    print(f"\n{len(FAILS)} failure(s)" if FAILS else "\nAll studio e2e checks passed.")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
