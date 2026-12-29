"""Shared test helpers for the Knight of Lodis Mod Studio test suites.

ROM discovery mirrors studio.py's rom_candidates() so the tests look in the
same places the studio does: KOL_BASE_ROM first, then the game folder
(KOL_STUDIO_APPDATA or %APPDATA% KnightOfLodisRecomp/totkol.gba), the studio's
own data/totkol.gba, Documents/Recomp/roms/GBA/*.gba, Downloads/*.gba,
Downloads/**/*.gba, the game folder's japan/*.gba and Games/**/totkol.gba.
Only a candidate that is 8 MiB and has the stock USA ROM sha1 is accepted.

If no stock ROM is found, need_rom() prints a SKIP line and exits 0, so the
suites pass cleanly on machines without the ROM.
"""
from __future__ import annotations

import hashlib
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO_DIR = HERE.parent
STOCK_SHA1 = "85a46320a31f16f5c6dda27fc094edd078dbe43d"
ROM_SIZE = 8 * 1024 * 1024


def _appdata() -> Path:
    """The game folder base, like studio.py appdata() (KOL_STUDIO_APPDATA is a test hook)."""
    return Path(os.environ.get("KOL_STUDIO_APPDATA")
                or os.environ.get("APPDATA", str(Path.home() / "AppData" / "Roaming")))


def candidate_roms() -> list[Path]:
    """Existing .gba candidates in the same order as studio.py rom_candidates()."""
    home = Path.home()
    cands: list[Path] = []

    def add(p: Path) -> None:
        try:
            rp = p.resolve()
        except OSError:
            return
        if rp.is_file() and rp.suffix.lower() == ".gba" and rp not in cands:
            cands.append(rp)

    # 0. explicit override (tests, or a ROM kept somewhere unusual)
    env_rom = os.environ.get("KOL_BASE_ROM")
    if env_rom:
        add(Path(env_rom).expanduser())
    # 1. what the desktop game already uses
    add(_appdata() / "KnightOfLodisRecomp" / "totkol.gba")
    # 2. studio's own upload slot
    add(STUDIO_DIR / "data" / "totkol.gba")
    # 3. the usual spots
    roms = home / "Documents" / "Recomp" / "roms" / "GBA"
    for p in sorted(roms.glob("*.gba")):
        add(p)
    dl = home / "Downloads"
    for p in sorted(dl.glob("*.gba")):
        add(p)
    try:
        for p in sorted(dl.glob("**/*.gba"))[:40]:
            add(p)
    except OSError:
        pass
    for p in sorted((_appdata() / "KnightOfLodisRecomp" / "japan").glob("*.gba")):
        add(p)
    # 4. a game install folder under the user's home (shallow search)
    for base in (home / "Games", Path("C:/Games") if os.name == "nt" else home / "games"):
        try:
            for p in sorted(base.glob("**/totkol.gba"))[:10]:
                add(p)
        except OSError:
            pass
    return cands


def stock_sha1_ok(path: Path) -> bool:
    """True when path is an 8 MiB stock USA ROM (sha1 85a46320...)."""
    try:
        if not path.is_file() or path.stat().st_size != ROM_SIZE:
            return False
        h = hashlib.sha1()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest() == STOCK_SHA1
    except OSError:
        return False


def find_rom() -> Path | None:
    """First candidate that is a stock USA ROM (8 MiB + sha1), else None."""
    for c in candidate_roms():
        if stock_sha1_ok(c):
            return c
    return None


def need_rom(label: str) -> Path:
    """Return the stock ROM path, or print the SKIP line and exit 0."""
    rom = find_rom()
    if rom is None:
        print(f"SKIP {label}: no stock USA ROM found (set KOL_BASE_ROM or put it in the game folder / data/totkol.gba)")
        sys.exit(0)
    return rom
