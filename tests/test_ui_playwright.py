#!/usr/bin/env python3
"""Browser end-to-end test of the studio UI (Playwright + Chromium or Edge).

Drives the real page against a throwaway studio server: loads the stock ROM,
edits a vanilla class and item, creates a new class and a new item, changes shop
stock, builds, installs, saves a project, and captures screenshots.

    python tests/test_ui_playwright.py

The stock USA ROM is found automatically (see tests/_testenv.py); if none is
found the script prints a SKIP line and exits 0. Needs Playwright and an
installed Chromium or Edge: by default Edge is tried, then Chrome, then
Playwright's own Chromium; KOL_UI_CHANNEL=msedge|chrome|chromium picks the one
to try first and the others are fallbacks.
Screenshots go to out/ui-shots/; set KOL_REFRESH_SCREENSHOTS=1 to write the
tracked screenshots/ folder instead. projects/autosave.json is restored and
projects/My UI Project.json plus out/UI Test.* are removed after the run.
"""
from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from _testenv import STUDIO_DIR, need_rom  # noqa: E402

SHOTS = (STUDIO_DIR / "screenshots" if os.environ.get("KOL_REFRESH_SCREENSHOTS") == "1"
         else STUDIO_DIR / "out" / "ui-shots")
PORT = 0
FAILS: list[str] = []


def free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def check(name: str, cond: bool, detail: str = "") -> None:
    print(("PASS " if cond else "FAIL ") + name + ((" - " + detail) if detail and not cond else ""))
    if not cond:
        FAILS.append(name)


def wait_health(port: int, timeout: float = 20.0) -> bool:
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=2) as r:
                if r.status == 200:
                    return True
        except Exception:  # noqa: BLE001
            pass
        time.sleep(0.25)
    return False


def wait_file(path: Path, timeout: float = 8.0) -> bool:
    """Wait until a file shows up (the UI writes it through an async request)."""
    t0 = time.time()
    while time.time() - t0 < timeout:
        if path.is_file():
            return True
        time.sleep(0.1)
    return path.is_file()


def launch_browser(pw):
    """Launch headless Chromium/Edge.

    KOL_UI_CHANNEL picks the channel to try first ("msedge", "chrome", or
    "chromium" for Playwright's bundled Chromium); otherwise Edge is tried,
    then Chrome, then the bundled Chromium.  Unavailable channels are skipped
    with the reason recorded, so the test still runs on a machine with only one
    of them installed.
    """
    explicit = (os.environ.get("KOL_UI_CHANNEL") or "").strip()
    order = ["msedge", "chrome", "chromium"]
    if explicit and explicit.lower() not in order:
        order.insert(0, explicit)
    elif explicit:
        order = [explicit] + [c for c in order if c != explicit]
    errors = []
    for ch in order:
        try:
            if ch.lower() in ("chromium", "bundled", "default"):
                b = pw.chromium.launch(headless=True)
            else:
                b = pw.chromium.launch(channel=ch, headless=True)
            return b, ch
        except Exception as e:  # noqa: BLE001
            first = (str(e).strip().splitlines() or [type(e).__name__])[0]
            errors.append(f"{ch}: {first}")
    raise RuntimeError("could not launch a Chromium/Edge browser (" + "; ".join(errors) + ")")


def main() -> int:
    global PORT
    rom = need_rom("test_ui_playwright")
    from playwright.sync_api import sync_playwright

    PORT = free_port()
    SHOTS.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="kol_studio_ui_"))
    appdata = tmp / "appdata"
    appdata.mkdir()
    proj_name = "My UI Project"
    # make sure the project file does not exist from a previous run
    proj_file = STUDIO_DIR / "projects" / f"{proj_name}.json"
    proj_file.unlink(missing_ok=True)
    # the build/install writes projects/autosave.json: keep the previous one and
    # put it back after the run (delete it if it did not exist before)
    autosave = STUDIO_DIR / "projects" / "autosave.json"
    orig_autosave = autosave.read_bytes() if autosave.is_file() else None
    env = dict(os.environ)
    env["KOL_STUDIO_APPDATA"] = str(appdata)
    env["KOL_BASE_ROM"] = str(rom)
    proc = subprocess.Popen(
        [sys.executable, str(STUDIO_DIR / "studio.py"), "--no-browser", "--port", str(PORT), "--rom", str(rom)],
        cwd=str(STUDIO_DIR),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    console_errors: list[str] = []
    page_errors: list[str] = []
    try:
        check("server up", wait_health(PORT))
        with sync_playwright() as pw:
            try:
                browser, browser_name = launch_browser(pw)
            except RuntimeError as e:
                check("browser launched", False, str(e))
                return 1
            print(f"browser: {browser_name}")
            page = browser.new_page(viewport={"width": 1500, "height": 950}, device_scale_factor=1)
            page.on("pageerror", lambda e: page_errors.append(str(e)))
            page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)

            def accept_dialog(d):
                d.accept("My UI Project")

            page.on("dialog", accept_dialog)

            page.goto(f"http://127.0.0.1:{PORT}/", wait_until="domcontentloaded")
            page.wait_for_selector("#view-classes:not([hidden])", timeout=45000)
            page.wait_for_selector('#class-list [data-slot="1"]', timeout=15000)
            check("classes view loaded with ROM", "Loaded" in page.inner_text("#rom-chip"), page.inner_text("#rom-chip")[:60])

            def class_rows() -> int:
                return page.locator("#class-list [data-action='select-class']").count()

            # -- default view: player classes + the 4 free slots, low-level options hidden --
            check("default list = player classes + 4 free slots (26)", class_rows() == 26, str(class_rows()) + " rows / " + page.inner_text("#class-count"))
            check("count text says Player classes", "Player classes" in page.inner_text("#class-count"), page.inner_text("#class-count"))
            check("enemy class 26 hidden by default", page.locator('#class-list [data-slot="26"]').count() == 0, "")
            check("demo class 23 hidden by default", page.locator('#class-list [data-slot="23"]').count() == 0, "")
            check("all 4 new-class slots shown by default", all(
                page.locator(f'#class-list [data-slot="{i}"]').count() == 1 for i in (60, 61, 62, 63)), "")
            check("blank rows 64-84 hidden by default", all(
                page.locator(f'#class-list [data-slot="{i}"]').count() == 0 for i in (64, 65, 77, 78, 79, 80, 81, 82, 83, 84)), "")
            page.click('#class-list [data-action="select-class"][data-slot="60"]')
            page.wait_for_timeout(300)
            check("empty slot 60 offers + Create class", page.locator('#class-editor [data-action="create-class"][data-slot="60"]').count() == 1,
                  page.inner_text("#class-editor")[:160])
            check("empty slot 60 has no advanced fields", page.locator("#class-editor #f_class_flags").count() == 0, "")
            page.click('#class-list [data-action="select-class"][data-slot="1"]')
            page.wait_for_timeout(250)
            check("advanced option hidden by default", page.locator("#class-editor #f_class_flags").count() == 0 and page.locator("#class-editor .adv-note").count() > 0, "")
            check("advanced switch present and off", page.locator("#adv-toggle").count() == 1 and not page.is_checked("#adv-toggle"), "")

            # -- Advanced on: all 85 slots + low-level fields --
            page.click("#adv-toggle")
            page.wait_for_timeout(300)
            check("Advanced shows all 85 slots", class_rows() == 85, str(class_rows()) + " rows / " + page.inner_text("#class-count"))
            page.click('#class-list [data-action="select-class"][data-slot="1"]')
            page.wait_for_timeout(300)
            page.wait_for_selector("#class-editor #f_class_flags", timeout=5000)
            check("Advanced shows low-level fields", page.locator("#class-editor select[data-path='tree']").count() == 1
                  and page.locator('#class-editor input[data-path="req.pre_a"]').count() == 1
                  and page.locator('#class-editor input[data-path="combat.x55"]').count() == 1, "")
            page.screenshot(path=str(SHOTS / "studio-09-advanced.png"))

            # -- edit a hidden class, switch Advanced off: the edited row stays; reset and it hides again --
            page.click('#class-list [data-action="select-class"][data-slot="26"]')
            page.wait_for_timeout(300)
            page.fill('input[data-edit="class"][data-path="name"]', "Lich Test")
            page.wait_for_timeout(300)
            page.click("#adv-toggle")
            page.wait_for_timeout(300)
            check("edited hidden class stays listed with Advanced off", page.locator('#class-list [data-slot="26"]').count() == 1 and class_rows() == 27, str(class_rows()))
            page.click("#adv-toggle")
            page.wait_for_timeout(250)
            page.click('#class-list [data-action="select-class"][data-slot="26"]')
            page.wait_for_timeout(250)
            page.click('#class-editor [data-action="reset-class"]')
            page.wait_for_timeout(300)
            page.click("#adv-toggle")
            page.wait_for_timeout(300)
            check("reset hidden class hides again", page.locator('#class-list [data-slot="26"]').count() == 0 and class_rows() == 26, str(class_rows()) + " / " + page.inner_text("#class-count"))
            # clear the reset toast so the README screenshot is clean
            page.evaluate("() => { var t = document.getElementById('toast-root'); if (t) t.innerHTML = ''; }")

            # -- edit a vanilla class --
            page.click('#class-list [data-action="select-class"][data-slot="1"]')
            page.wait_for_selector("#class-editor")
            page.wait_for_timeout(500)
            check("class 1 title Soldier", page.inner_text("#c-head-title").strip().startswith("Soldier"), page.inner_text("#c-head-title"))
            # -- female-variant hints (read-only facts from the ROM) --
            check("class 1 notes its female variant", "female variant" in page.inner_text("#c-head-sub").lower(), page.inner_text("#c-head-sub"))
            check("class 1 has female-variant badge", page.locator("#c-variant-badge").count() == 1 and "has female variant" in page.inner_text("#c-variant-badge").lower(), page.inner_text("#c-variant-badge"))
            # -- the class-change grid chibi preview (16x32 sprite + caption) --
            page.wait_for_function(
                "() => { var i = document.querySelector('#class-editor #class-chibi-img'); return i && i.complete && i.naturalWidth > 0; }",
                timeout=10000,
            )
            chibi1 = page.evaluate(
                "() => { var i = document.querySelector('#class-editor #class-chibi-img'); var t = document.getElementById('class-chibi-caption');"
                " return {src: i.getAttribute('src'), w: i.naturalWidth, h: i.naturalHeight, cap: t ? t.textContent : ''}; }"
            )
            check("class 1 editor shows its grid chibi (16x32, loaded)",
                  chibi1["w"] == 16 and chibi1["h"] == 32 and "/api/class-sprite/1.png" in chibi1["src"], str(chibi1))
            check("class 1 chibi caption says class sprite + art class",
                  "Class sprite" in chibi1["cap"] and "art class" in chibi1["cap"], chibi1["cap"][:160])
            chibi_thumbs = page.locator('#class-list .slot-thumb.chibi-thumb img').count()
            check("class list rows carry chibi thumbnails", chibi_thumbs >= 12, str(chibi_thumbs))
            page.click('#class-list [data-action="select-class"][data-slot="2"]')
            page.wait_for_timeout(300)
            check("class 2 badge female variant", "female variant" in page.inner_text("#c-variant-badge").lower(), page.inner_text("#c-variant-badge"))
            check("class 2 note names class 1", "of class 1" in page.inner_text("#c-variant-note").lower(), page.inner_text("#c-variant-note"))
            check("class 2 row badge", page.locator('#class-list [data-slot="2"] .badge.variant').count() == 1, page.inner_text('#class-list [data-slot="2"]'))
            page.click('#class-list [data-action="select-class"][data-slot="15"]')
            page.wait_for_timeout(300)
            check("Valkyrie 15 is the female variant of 13", "of class 13" in page.inner_text("#c-variant-note").lower(), page.inner_text("#c-variant-note"))
            check("female variant wording (no 'female only')", "female only" not in page.inner_text("#c-head-sub").lower() and "female-only" not in page.inner_text("#c-head-sub").lower(), page.inner_text("#c-head-sub"))
            # -- studio-10: the decoded class-change chibi for class 13 (Swordmaster) --
            page.click('#class-list [data-action="select-class"][data-slot="13"]')
            page.wait_for_timeout(400)
            page.wait_for_function(
                "() => { var i = document.querySelector('#class-editor #class-chibi-img'); return i && i.complete && i.naturalWidth > 0; }",
                timeout=10000,
            )
            page.evaluate("() => { var t = document.getElementById('toast-root'); if (t) t.innerHTML = ''; }")
            page.screenshot(path=str(SHOTS / "studio-10-class-chibi.png"))
            page.click('#class-list [data-action="select-class"][data-slot="1"]')
            page.wait_for_timeout(300)
            page.screenshot(path=str(SHOTS / "studio-01-classes.png"))
            page.fill('input[data-edit="class"][data-path="name"]', "Squire")
            page.wait_for_timeout(300)
            check("class edit marks edited", page.locator("#c-edited-badge:not([hidden])").count() > 0 or "edited" in page.inner_text("#c-head-sub").lower(), page.inner_text("#c-head-sub"))
            check("class list shows Squire", "Squire" in page.inner_text("#class-list"), "")
            page.screenshot(path=str(SHOTS / "studio-02-class-edited.png"))

            # -- create a new class in slot 60 --
            page.click('#class-list [data-action="select-class"][data-slot="60"]')
            page.wait_for_timeout(250)
            page.click('#class-editor [data-action="create-class"][data-slot="60"]')
            page.wait_for_timeout(400)
            page.wait_for_selector("#class-editor input[data-edit='class'][data-path='name']")
            page.fill('input[data-edit="class"][data-path="name"]', "Spellblade")
            page.wait_for_timeout(300)
            check("new class 60 listed", "Spellblade" in page.inner_text("#class-list"), "")
            check("new class title", "Spellblade" in page.inner_text("#c-head-title"), page.inner_text("#c-head-title"))
            # the new class's grid cell reuses class 22's chibi; the caption follows art_class live
            page.wait_for_function(
                "() => { var i = document.querySelector('#class-editor #class-chibi-img'); return i && i.complete && i.naturalWidth > 0; }",
                timeout=10000,
            )
            c60 = page.evaluate(
                "() => { var i = document.querySelector('#class-editor #class-chibi-img'); var t = document.getElementById('class-chibi-caption');"
                " return {src: i ? i.getAttribute('src') : '', cap: t ? t.textContent : ''}; }"
            )
            check("new class 60 shows class 22's grid sprite and says so",
                  "/api/class-sprite/22.png" in c60["src"] and "reuses class 22" in c60["cap"], str(c60)[:240])
            page.select_option('#class-editor select[data-path="art_class"]', "13")
            page.wait_for_timeout(500)
            c60b = page.evaluate(
                "() => { var i = document.querySelector('#class-editor #class-chibi-img'); var t = document.getElementById('class-chibi-caption');"
                " return {src: i ? i.getAttribute('src') : '', cap: t ? t.textContent : '', w: i ? i.naturalWidth : 0}; }"
            )
            check("art_class change updates the chibi caption live",
                  "art class: Swordmaster (#13)" in c60b["cap"] and c60b["w"] == 16 and "reuses class 22" in c60b["cap"], str(c60b)[:240])
            page.screenshot(path=str(SHOTS / "studio-03-new-class.png"))

            # -- edit a vanilla item --
            page.click("#tab-btn-items")
            page.wait_for_selector("#view-items:not([hidden])")
            page.wait_for_timeout(300)
            # -- item slots: the 200 stock slots; 192-199 are the free ones --
            item_rows = page.locator("#item-list [data-action='select-item']").count()
            empties = page.evaluate(
                "() => Array.from(document.querySelectorAll('#item-list [data-action=\"select-item\"]'))"
                ".filter(b => b.classList.contains('empty')).map(b => b.getAttribute('data-slot'))"
            )
            check("item list shows 200 slots", item_rows == 200 and "All 200 slots" in page.inner_text("#item-count"),
                  str(item_rows) + " rows / " + page.inner_text("#item-count"))
            check("new-item slots 192-199 shown empty", empties == [str(i) for i in range(192, 200)], str(empties)[:140])
            check("items 197-199 exist and open", all(
                page.locator(f'#item-list [data-action="select-item"][data-slot="{i}"]').count() == 1 for i in (197, 198, 199)), "")
            page.click('#item-list [data-action="select-item"][data-slot="197"]')
            page.wait_for_timeout(250)
            check("slot 197 is a new-item slot (offers + Create item)",
                  page.locator('#item-editor [data-action="create-item"][data-slot="197"]').count() == 1,
                  page.inner_text("#item-editor")[:120])
            page.click('#item-list [data-action="select-item"][data-slot="1"]')
            page.wait_for_selector("#item-editor")
            page.wait_for_timeout(200)
            check("item 1 title Short Sword", "Short Sword" in page.inner_text("#i-head-title"), page.inner_text("#i-head-title"))
            page.fill('input[data-edit="item"][data-path="name"]', "Test Blade")
            page.fill('input[data-edit="item"][data-path="price"]', "400")
            page.wait_for_timeout(300)
            page.screenshot(path=str(SHOTS / "studio-04-item-edited.png"))

            # -- create a new item in slot 192 --
            page.click('#item-list [data-action="select-item"][data-slot="192"]')
            page.wait_for_timeout(250)
            page.click('#item-editor [data-action="create-item"][data-slot="192"]')
            page.wait_for_timeout(400)
            page.wait_for_selector("#item-editor input[data-edit='item'][data-path='name']")
            page.fill('input[data-edit="item"][data-path="name"]', "Dawnblade")
            page.fill('input[data-edit="item"][data-path="price"]', "4400")
            page.wait_for_timeout(300)
            check("new item 192 listed", "Dawnblade" in page.inner_text("#item-list"), "")
            page.screenshot(path=str(SHOTS / "studio-05-new-item.png"))

            # -- rev7: a new item in slot 197 shows icon 197 --
            page.click('#item-list [data-action="select-item"][data-slot="197"]')
            page.wait_for_timeout(250)
            page.click('#item-editor [data-action="create-item"][data-slot="197"]')
            page.wait_for_timeout(400)
            page.wait_for_selector("#item-editor input[data-edit='item'][data-path='name']")
            page.fill('input[data-edit="item"][data-path="name"]', "Frost Orb")
            page.wait_for_timeout(400)
            check("new item 197 listed with Icon #197",
                  "Frost Orb" in page.inner_text("#item-list") and "Icon #197" in page.inner_text("#item-editor .icon-caption"),
                  page.inner_text("#item-editor .icon-caption"))
            icon197 = page.evaluate(
                "() => { var i = document.querySelector('#item-editor .icon-preview img'); return i ? {w: i.naturalWidth, h: i.naturalHeight, src: i.getAttribute('src')} : null; }"
            )
            check("icon 197 loads from /api/icon/197.png (64x64)",
                  bool(icon197) and icon197["w"] == 64 and icon197["h"] == 64 and "/api/icon/197.png" in icon197["src"], str(icon197))

            # -- add the new item to tier 0 stock --
            page.click("#tab-btn-stock")
            page.wait_for_selector("#view-stock:not([hidden])")
            page.wait_for_timeout(300)
            page.select_option("#stock-pick-0", "192")
            page.click("#stock-add-0")
            page.wait_for_timeout(300)
            check("stock tier 0 has Dawnblade", "Dawnblade" in page.inner_text("#view-stock"), "")
            page.screenshot(path=str(SHOTS / "studio-06-stock.png"))

            # -- build --
            page.click("#tab-btn-build")
            page.wait_for_selector("#view-build:not([hidden])")
            page.fill("#install-name", "UI Test")
            page.click("#btn-build")
            page.wait_for_function(
                "() => { var v = document.querySelector('#view-build');"
                " return !!v && v.innerText.includes('changed') && !v.innerText.includes('Building…')"
                " && !!v.querySelector('.build-main .result-banner.ok'); }",
                timeout=60000,
            )
            build_text = page.inner_text("#view-build")
            check("build report shown", "bytes changed" in build_text or "bytes" in build_text, build_text[:300])
            check("build report has sha1", "sha1" in build_text.lower(), "")
            page.wait_for_timeout(300)
            page.screenshot(path=str(SHOTS / "studio-07-build.png"))

            # -- install into throwaway appdata --
            page.click("#btn-install")
            page.wait_for_function(
                "() => { var b = document.querySelector('.build-side .result-banner.ok');"
                " return !!b && b.innerText.includes('Installed') && b.innerText.includes('UI Test.ips'); }",
                timeout=60000,
            )
            banner = page.inner_text(".build-side .result-banner.ok")
            moddir = appdata / "KnightOfLodisRecomp" / "mod"
            modfile = moddir / "UI Test.ips"
            with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/download/ips", timeout=10) as r:
                built_ips = r.read()
            check("installed UI Test.ips", modfile.is_file(), str(list(moddir.glob('*')) if moddir.exists() else "no mod dir"))
            check("install banner names UI Test.ips in the mod folder",
                  "Installed" in banner and "UI Test.ips" in banner and "mod folder" in banner, banner[:240])
            check("installed UI Test.ips is the built IPS patch",
                  modfile.is_file() and modfile.read_bytes() == built_ips,
                  f"exists={modfile.is_file()} built={len(built_ips)} bytes")
            page.screenshot(path=str(SHOTS / "studio-08-installed.png"))

            # -- save as project --
            page.click("#btn-save-as")
            check("project file saved", wait_file(proj_file), str(list((STUDIO_DIR / "projects").glob('*.json'))))

            # -- new project resets the model --
            page.click("#btn-new")
            page.wait_for_function(
                "() => { var l = document.getElementById('class-list');"
                " return !!l && !l.innerText.includes('Spellblade') && l.innerText.includes('Soldier'); }",
                timeout=10000,
            )
            list_text = page.inner_text("#class-list")
            slot60 = page.locator('#class-list [data-slot="60"]')
            slot60_text = slot60.inner_text()
            check("new project resets class 60",
                  "Spellblade" not in list_text and "Soldier" in list_text
                  and slot60.count() == 1 and slot60.locator(".badge.empty").count() == 1
                  and "Empty slot" in slot60_text,
                  f"slot60={slot60_text!r} rows={class_rows()}")
            check("new project shows the default 26 rows again",
                  class_rows() == 26 and "Player classes" in page.inner_text("#class-count"),
                  f"{class_rows()} rows / {page.inner_text('#class-count')}")
            check("no page errors", not page_errors, "; ".join(page_errors)[:300])
            check("no console errors", not console_errors, "; ".join(console_errors)[:300])
            browser.close()
    finally:
        try:
            proc.kill()
            proc.wait(timeout=5)
        except Exception:  # noqa: BLE001
            pass
        proj_file.unlink(missing_ok=True)
        shutil.rmtree(tmp, ignore_errors=True)
        # tidy the studio's out/ of test artifacts
        for f in (STUDIO_DIR / "out").glob("UI Test.*"):
            f.unlink(missing_ok=True)
        # restore the autosave project that build/install overwrote
        if orig_autosave is None:
            autosave.unlink(missing_ok=True)
        else:
            autosave.parent.mkdir(parents=True, exist_ok=True)
            autosave.write_bytes(orig_autosave)
    print(f"\n{len(FAILS)} failure(s)" if FAILS else "\nAll UI checks passed.")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
