#!/usr/bin/env python3
"""Knight of Lodis Mod Studio - local web app server.

    python tools/kol_studio/studio.py [--port 8790] [--no-browser] [--rom PATH]

Serves ui/ and the JSON API described in CONTRACT.md; all work is local (no network,
no dependencies beyond the Python standard library).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import threading
import time
import traceback
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

STUDIO_DIR = Path(__file__).resolve().parent
DATA_DIR = STUDIO_DIR / "data"
OUT_DIR = STUDIO_DIR / "out"
PROJ_DIR = STUDIO_DIR / "projects"
UI_DIR = STUDIO_DIR / "ui"
sys.path.insert(0, str(STUDIO_DIR))

VERSION = "1.0"
APP_ID = "KnightOfLodisRecomp"
BASE_SHA1 = "85a46320a31f16f5c6dda27fc094edd078dbe43d"
MAX_BODY = 64 * 1024 * 1024  # 64 MiB (ROM upload / big models)


def appdata() -> Path:
    # KOL_STUDIO_APPDATA is a test hook so tests never touch the real profile.
    return Path(os.environ.get("KOL_STUDIO_APPDATA") or os.environ.get("APPDATA", str(Path.home() / "AppData" / "Roaming")))


def mod_dir() -> Path:
    return appdata() / APP_ID / "mod"


def user_data_dir() -> Path:
    return appdata() / APP_ID


def _sha1_file(path: Path) -> str:
    h = hashlib.sha1()
    with open(path, "rb") as f:
        while True:
            b = f.read(1 << 20)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def rom_candidates() -> list[Path]:
    """Where a stock ROM might live, in the order a player would expect."""
    home = Path.home()
    cands: list[Path] = []

    def add(p: Path) -> None:
        try:
            rp = p.resolve()
        except OSError:
            return
        if rp.is_file() and rp.suffix.lower() == ".gba" and rp not in cands:
            cands.append(rp)

    # 1. what the desktop game already uses
    add(user_data_dir() / "totkol.gba")
    # 2. studio's own upload slot
    add(DATA_DIR / "totkol.gba")
    # 3. the usual spots
    roms = home / "Documents" / "Recomp" / "roms" / "GBA"
    for pat in ("*.gba",):
        for p in sorted(roms.glob(pat)):
            add(p)
    dl = home / "Downloads"
    for p in sorted(dl.glob("*.gba")):
        add(p)
    try:
        for p in sorted(dl.glob("**/*.gba"))[:40]:
            add(p)
    except OSError:
        pass
    for p in sorted((user_data_dir() / "japan").glob("*.gba")):
        add(p)
    # 4. a game install folder under the user's home (shallow search)
    for base in (home / "Games", Path("C:/Games") if os.name == "nt" else home / "games"):
        try:
            for p in sorted(base.glob("**/totkol.gba"))[:10]:
                add(p)
        except OSError:
            pass
    return cands


# --------------------------------------------------------------------------------------
# Session state (single user, single ROM at a time)
# --------------------------------------------------------------------------------------
class Session:
    def __init__(self) -> None:
        self.lock = threading.RLock()
        self.rom_path: str | None = None
        self.rom_bytes: bytes | None = None
        self.rom_sha1: str | None = None
        self.model = None
        self.vanilla_model = None
        self.model_path: str | None = None
        self.last_build: dict | None = None  # {"name","ips","bps","rom","report"}
        self.last_model: dict | None = None
        self.icon_cache: dict[int, bytes] = {}
        self.class_sprite_cache: dict[int, bytes] = {}

    def load_rom_bytes(self, data: bytes, path: str | None) -> dict:
        if len(data) != 8 * 1024 * 1024:
            raise ValueError(f"ROM must be 8 MiB (got {len(data)} bytes)")
        sha = hashlib.sha1(data).hexdigest()
        if sha != BASE_SHA1:
            raise ValueError(
                f"This ROM is sha1 {sha} - the studio supports the USA ROM "
                f"sha1 {BASE_SHA1}."
            )
        import engine  # local module

        model = engine.default_model(data)
        templates = {
            "classes": list(engine.template_classes(data)),
            "items": list(engine.template_items(data)),
        }
        with self.lock:
            self.rom_path = path
            self.rom_bytes = data
            self.rom_sha1 = sha
            self.model = model
            self.vanilla_model = json.loads(json.dumps(model))
            self.icon_cache.clear()
            self.class_sprite_cache.clear()
        return {"ok": True, "rom": {"path": path, "sha1": sha}, "model": model, "templates": templates}


S = Session()


# --------------------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------------------
def clean_project_name(name: str) -> str:
    name = re.sub(r"[^A-Za-z0-9 _.\-]+", "_", str(name or "")).strip(" .")
    if not name:
        name = "Mod"
    return name[:64]


def ensure_dirs() -> None:
    for d in (DATA_DIR, OUT_DIR, PROJ_DIR):
        d.mkdir(parents=True, exist_ok=True)


def write_artifacts(result: dict, name: str) -> None:
    """Store the last build's artifacts under out/ for /api/download."""
    ensure_dirs()
    name = clean_project_name(name)
    if result.get("ips") is not None:
        (OUT_DIR / f"{name}.ips").write_bytes(result["ips"])
    if result.get("bps") is not None:
        (OUT_DIR / f"{name}.bps").write_bytes(result["bps"])
    if result.get("rom") is not None:
        (OUT_DIR / f"{name}.gba").write_bytes(result["rom"])
    rep = result.get("report") or {}
    lines = []
    lines.append(f"Knight of Lodis Mod Studio {VERSION} - build report")
    lines.append(f"date: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"base ROM sha1:  {rep.get('sha1_base', '')}")
    lines.append(f"patched ROM sha1: {rep.get('sha1_patched', '')}")
    lines.append(f"IPS sha1: {rep.get('ips_sha1', '')}  ({len(result.get('ips') or b'')} bytes)")
    lines.append(f"BPS sha1: {rep.get('bps_sha1', '')}  ({len(result.get('bps') or b'')} bytes)")
    lines.append(f"changed bytes: {rep.get('changed_bytes', 0)}")
    for tag in ("new_classes", "new_items"):
        if rep.get(tag):
            lines.append(f"{tag}: {rep[tag]}")
    for tag in ("name_ids", "help_ids"):
        if rep.get(tag):
            lines.append(f"{tag}: {rep[tag]}")
    for n in rep.get("notes") or []:
        lines.append(f"note: {n}")
    for w in rep.get("writes") or []:
        lines.append(f"write: {w}")
    (OUT_DIR / f"{name}.report.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    # autosave the model that produced this build
    if S.last_model is not None:
        save_project("autosave", S.last_model)


def save_project(name: str, model: dict) -> Path:
    ensure_dirs()
    path = PROJ_DIR / f"{clean_project_name(name)}.json"
    path.write_text(
        json.dumps({"name": clean_project_name(name), "saved_at": time.strftime("%Y-%m-%d %H:%M:%S"), "model": model}),
        encoding="utf-8",
    )
    return path


def list_projects() -> list[str]:
    ensure_dirs()
    return sorted(p.stem for p in PROJ_DIR.glob("*.json") if p.is_file())


def report_for_json(report: dict) -> dict:
    """Make sure the report that came from engine is plain JSON (lists/dicts/str/int)."""
    def conv(v):
        if isinstance(v, bytes):
            return v.hex()
        if isinstance(v, dict):
            return {str(k): conv(x) for k, x in v.items()}
        if isinstance(v, (list, tuple)):
            return [conv(x) for x in v]
        if isinstance(v, (str, int, float, bool)) or v is None:
            return v
        return str(v)

    return conv(report or {})


# --------------------------------------------------------------------------------------
# HTTP handler
# --------------------------------------------------------------------------------------
class Handler(BaseHTTPRequestHandler):
    server_version = "KolStudio/" + VERSION
    protocol_version = "HTTP/1.1"

    # ---- low level helpers ----
    def log_message(self, fmt, *args):  # quiet the console, keep errors readable
        if os.environ.get("KOL_STUDIO_LOG"):
            sys.stderr.write("[studio] " + (fmt % args) + "\n")

    def _send(self, status: int, body: bytes, ctype: str, extra: dict | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _json(self, obj: dict, status: int = 200) -> None:
        self._send(status, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _err(self, msg: str, **extra) -> None:
        self._json({"ok": False, "error": msg, **extra})

    def _read_body(self) -> bytes:
        n = int(self.headers.get("Content-Length") or "0")
        if n < 0 or n > MAX_BODY:
            raise ValueError("request body too large")
        data = b""
        while len(data) < n:
            chunk = self.rfile.read(min(1 << 20, n - len(data)))
            if not chunk:
                break
            data += chunk
        return data

    def _read_json(self) -> dict:
        raw = self._read_body()
        if not raw:
            return {}
        try:
            v = json.loads(raw.decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            raise ValueError(f"bad JSON: {e}") from e
        if not isinstance(v, dict):
            raise ValueError("JSON body must be an object")
        return v

    def _path(self) -> tuple[str, dict]:
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        return urllib.parse.unquote(u.path), {k: v[0] for k, v in q.items()}

    # ---- static ----
    def _serve_static(self, rel: str) -> bool:
        rel = rel.lstrip("/")
        if rel == "":
            rel = "index.html"
        if "/" in rel or "\\" in rel or ".." in rel:
            return False
        p = UI_DIR / rel
        if not p.is_file():
            return False
        ctype = {
            ".html": "text/html; charset=utf-8",
            ".js": "application/javascript; charset=utf-8",
            ".css": "text/css; charset=utf-8",
            ".png": "image/png",
            ".svg": "image/svg+xml",
            ".ico": "image/x-icon",
            ".json": "application/json",
        }.get(p.suffix.lower(), "application/octet-stream")
        self._send(200, p.read_bytes(), ctype)
        return True

    # ---- verbs ----
    def do_GET(self):  # noqa: N802
        path, q = self._path()
        try:
            if path in ("/", "/index.html", "/app.js", "/style.css", "/favicon.ico"):
                if self._serve_static(path):
                    return
                if path in ("/", "/index.html"):
                    self._send(200, b"<h1>Knight of Lodis Mod Studio</h1><p>ui/ is missing. Run from tools/kol_studio.</p>", "text/html; charset=utf-8")
                    return
                self._send(404, b"not found", "text/plain")
                return
            if path == "/api/health":
                info = {"ok": True, "version": VERSION, "base_sha1": BASE_SHA1, "rom_loaded": S.rom_sha1 is not None, "rom_path": S.rom_path}
                try:
                    import engine

                    info["engine"] = "ok"
                    info["engine_file"] = str(Path(engine.__file__))
                except Exception as e:  # noqa: BLE001
                    info["engine"] = f"missing: {e}"
                self._json(info)
                return
            if path == "/api/rom/auto":
                out = []
                for p in rom_candidates():
                    try:
                        sha = _sha1_file(p)
                    except OSError:
                        continue
                    out.append({"path": str(p), "sha1": sha, "ok": sha == BASE_SHA1})
                self._json({"ok": True, "candidates": out})
                return
            if path == "/api/projects":
                self._json({"ok": True, "projects": list_projects()})
                return
            if path.startswith("/api/projects/"):
                name = clean_project_name(path[len("/api/projects/"):])
                f = PROJ_DIR / f"{name}.json"
                if not f.is_file():
                    self._err(f"project '{name}' not found")
                    return
                try:
                    data = json.loads(f.read_text(encoding="utf-8"))
                except Exception as e:  # noqa: BLE001
                    self._err(f"project '{name}' is unreadable: {e}")
                    return
                self._json({"ok": True, "name": name, "saved_at": data.get("saved_at"), "model": data.get("model")})
                return
            if path == "/api/download" or path.startswith("/api/download/"):
                kind = path.rsplit("/", 1)[-1] if path != "/api/download" else q.get("kind", "ips")
                self._download(kind)
                return
            if path.startswith("/api/icon/"):
                key = path.rsplit("/", 1)[-1]
                if key.endswith(".png"):
                    key = key[:-4]
                try:
                    iid = int(key)
                except ValueError:
                    self._send(400, b"bad id", "text/plain")
                    return
                self._icon(iid)
                return
            if path.startswith("/api/class-sprite/"):
                key = path.rsplit("/", 1)[-1]
                if key.endswith(".png"):
                    key = key[:-4]
                try:
                    cid = int(key)
                except ValueError:
                    self._send(400, b"bad id", "text/plain")
                    return
                self._class_sprite(cid)
                return
            if self._serve_static(path):
                return
            self._send(404, b"not found", "text/plain")
        except Exception as e:  # noqa: BLE001
            self._err(f"internal error: {e}")
            if os.environ.get("KOL_STUDIO_LOG"):
                traceback.print_exc()

    def do_POST(self):  # noqa: N802
        path, q = self._path()
        try:
            if path == "/api/rom":
                self._api_rom(q)
                return
            if path == "/api/rom/upload":
                self._api_rom_upload()
                return
            if path == "/api/build":
                self._api_build()
                return
            if path == "/api/install":
                self._api_install()
                return
            if path.startswith("/api/projects/"):
                name = clean_project_name(path[len("/api/projects/"):])
                body = self._read_json()
                model = body.get("model")
                if not isinstance(model, dict):
                    self._err("body must contain 'model'")
                    return
                save_project(name, model)
                self._json({"ok": True, "name": name, "saved_at": time.strftime("%Y-%m-%d %H:%M:%S")})
                return
            self._send(404, b"not found", "text/plain")
        except Exception as e:  # noqa: BLE001
            self._err(f"internal error: {e}")
            if os.environ.get("KOL_STUDIO_LOG"):
                traceback.print_exc()

    def do_DELETE(self):  # noqa: N802
        path, q = self._path()
        try:
            if path.startswith("/api/projects/"):
                name = clean_project_name(path[len("/api/projects/"):])
                f = PROJ_DIR / f"{name}.json"
                if f.is_file():
                    f.unlink()
                    self._json({"ok": True})
                else:
                    self._err(f"project '{name}' not found")
                return
            self._send(404, b"not found", "text/plain")
        except Exception as e:  # noqa: BLE001
            self._err(f"internal error: {e}")

    # ---- API handlers ----
    def _api_rom(self, q: dict) -> None:
        import engine

        body = self._read_json()
        path = body.get("path") or q.get("path") or ""
        candidates = rom_candidates()
        chosen: Path | None = None
        if path:
            p = Path(os.path.expanduser(str(path)))
            if p.is_file():
                chosen = p.resolve()
            else:
                # allow a bare file name to match a candidate
                for c in candidates:
                    if c.name.lower() == p.name.lower():
                        chosen = c
                        break
            if chosen is None:
                self._err(f"ROM file not found: {path}")
                return
        else:
            for c in candidates:
                try:
                    if _sha1_file(c) == BASE_SHA1:
                        chosen = c
                        break
                except OSError:
                    continue
            if chosen is None:
                self._err("no stock ROM found; pass a path or upload the file")
                return
        try:
            data = chosen.read_bytes()
            res = S.load_rom_bytes(data, str(chosen))
        except Exception as e:  # noqa: BLE001
            self._err(str(e))
            return
        self._json(res)

    def _api_rom_upload(self) -> None:
        ensure_dirs()
        data = self._read_body()
        dest = DATA_DIR / "totkol.gba"
        dest.write_bytes(data)
        try:
            res = S.load_rom_bytes(data, str(dest))
        except Exception as e:  # noqa: BLE001
            self._err(str(e))
            return
        self._json(res)

    def _run_build(self, model) -> dict:
        import engine

        if S.rom_bytes is None:
            raise ValueError("no ROM loaded - open or upload the ROM first")
        if not isinstance(model, dict):
            raise ValueError("'model' missing")
        res = engine.build(S.rom_bytes, model)
        res = dict(res or {})
        rep = report_for_json(res.get("report") or {})
        res["report"] = rep
        res["ok"] = bool(res.get("ok"))
        res["errors"] = list(res.get("errors") or [])
        return res

    def _api_build(self) -> None:
        body = self._read_json()
        model = body.get("model")
        name = clean_project_name(body.get("name") or "autosave")
        try:
            res = self._run_build(model)
        except Exception as e:  # noqa: BLE001
            self._err(str(e))
            return
        if res["ok"]:
            with S.lock:
                S.last_build = {"name": name, "ips": res.get("ips"), "bps": res.get("bps"), "rom": res.get("rom"), "report": res.get("report")}
                S.last_model = json.loads(json.dumps(model))
            try:
                write_artifacts(res, name)
            except Exception as e:  # noqa: BLE001
                res["errors"] = res["errors"] + [f"could not write out/: {e}"]
        self._json({"ok": res["ok"], "errors": res["errors"], "report": res.get("report") or {}, "name": name})

    def _api_install(self) -> None:
        body = self._read_json()
        model = body.get("model")
        name = clean_project_name(body.get("name") or "MyMod")
        try:
            res = self._run_build(model)
        except Exception as e:  # noqa: BLE001
            self._err(str(e))
            return
        if not res["ok"]:
            self._json({"ok": False, "errors": res["errors"], "report": res.get("report") or {}})
            return
        if res.get("ips") is None:
            self._json({"ok": False, "errors": ["nothing changed - there is no patch to install"], "report": res.get("report") or {}})
            return
        with S.lock:
            S.last_build = {"name": name, "ips": res.get("ips"), "bps": res.get("bps"), "rom": res.get("rom"), "report": res.get("report")}
            S.last_model = json.loads(json.dumps(model))
        try:
            write_artifacts(res, name)
        except Exception as e:  # noqa: BLE001
            res["errors"] = res["errors"] + [f"could not write out/: {e}"]
        md = mod_dir()
        try:
            md.mkdir(parents=True, exist_ok=True)
            target = md / f"{name}.ips"
            moved: list[str] = []
            others = [p for p in md.iterdir() if p.is_file() and p.name.lower() != target.name.lower() and p.suffix.lower() in (".ips", ".bps", ".ups")]
            if others:
                dis = md / "disabled"
                dis.mkdir(exist_ok=True)
                for p in others:
                    dest = dis / p.name
                    if dest.exists():
                        dest = dis / f"{p.stem}-{int(time.time())}{p.suffix}"
                    shutil.move(str(p), str(dest))
                    moved.append(dest.name)
            target.write_bytes(res["ips"])
        except Exception as e:  # noqa: BLE001
            self._json({"ok": False, "errors": [f"could not install into {md}: {e}"], "report": res.get("report") or {}})
            return
        self._json(
            {
                "ok": True,
                "errors": res["errors"],
                "install_path": str(target),
                "moved": moved,
                "mod_dir": str(md),
                "report": res.get("report") or {},
                "name": name,
            }
        )

    def _download(self, kind: str) -> None:
        with S.lock:
            lb = S.last_build
        if not lb:
            self._send(404, b"no build yet", "text/plain")
            return
        name = lb.get("name") or "Mod"
        kind = kind.lower()
        if kind in ("ips", "bps"):
            data = lb.get(kind)
            if data is None:
                self._send(404, b"no such artifact", "text/plain")
                return
            fn = f"{name}.{kind}"
            ct = "application/octet-stream"
        elif kind == "rom":
            data = lb.get("rom")
            if data is None:
                self._send(404, b"no such artifact", "text/plain")
                return
            fn = f"{name}.gba"
            ct = "application/octet-stream"
        elif kind in ("report", "txt"):
            p = OUT_DIR / f"{name}.report.txt"
            if not p.is_file():
                self._send(404, b"no report", "text/plain")
                return
            data = p.read_bytes()
            fn = f"{name}.report.txt"
            ct = "text/plain; charset=utf-8"
        else:
            self._send(404, b"unknown download", "text/plain")
            return
        self._send(200, data, ct, {"Content-Disposition": f'attachment; filename="{fn}"'})

    def _icon(self, iid: int) -> None:
        import engine

        if S.rom_bytes is None:
            self._send(404, b"no ROM", "text/plain")
            return
        with S.lock:
            png = S.icon_cache.get(iid)
        if png is None:
            try:
                png = engine.icon_png(S.rom_bytes, iid)
            except Exception:  # noqa: BLE001
                png = b""
            with S.lock:
                S.icon_cache[iid] = png
        if not png:
            self._send(404, b"no icon", "text/plain")
            return
        self._send(200, png, "image/png")

    def _class_sprite(self, cid: int) -> None:
        """16x32 PNG of the class-change grid chibi for a class id."""
        import engine

        if S.rom_bytes is None:
            self._send(404, b"no ROM", "text/plain")
            return
        with S.lock:
            png = S.class_sprite_cache.get(cid)
        if png is None:
            try:
                png = engine.class_chibi_png(S.rom_bytes, cid) or b""
            except Exception:  # noqa: BLE001
                png = b""
            with S.lock:
                S.class_sprite_cache[cid] = png
        if not png:
            self._send(404, b"no class sprite", "text/plain")
            return
        self._send(200, png, "image/png")


def main() -> int:
    ap = argparse.ArgumentParser(description="Knight of Lodis Mod Studio - local web app")
    ap.add_argument("--port", type=int, default=8790)
    ap.add_argument("--no-browser", action="store_true", help="do not open the default browser")
    ap.add_argument("--rom", default="", help="preload this ROM path (optional)")
    args = ap.parse_args()
    ensure_dirs()

    if args.rom:
        try:
            S.load_rom_bytes(Path(args.rom).expanduser().read_bytes(), str(Path(args.rom).resolve()))
            print(f"ROM loaded: {args.rom}")
        except Exception as e:  # noqa: BLE001
            print(f"warning: could not preload ROM: {e}")

    port = args.port
    # pick a neighbouring free port if the default is busy
    last_err = None
    httpd = None
    for attempt in range(0, 20):
        try:
            httpd = ThreadingHTTPServer(("127.0.0.1", port + attempt), Handler)
            port = port + attempt
            last_err = None
            break
        except OSError as e:
            last_err = e
            httpd = None
    if httpd is None:
        print(f"could not bind a port: {last_err}")
        return 1
    url = f"http://127.0.0.1:{port}/"
    print("=" * 62)
    print("  Knight of Lodis Mod Studio")
    print(f"  {url}")
    print("  Close this window (or press Ctrl+C) to stop the studio.")
    print("=" * 62)
    if not args.no_browser:
        threading.Thread(target=lambda: (time.sleep(0.7), webbrowser.open(url)), daemon=True).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
