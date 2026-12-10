#!/usr/bin/env python3
"""H-Ecom Clips kit helper: setup checks, workspace folders, private keys, onboarding progress.

Commands (Claude runs these for the user; the user never has to type them):
  check            Is this computer ready to render? (ffmpeg, libass, Arabic font, python)
  init [--path P]  Create the H-Ecom Clips workspace (default: ~/Documents/H-Ecom Clips)
  fonts            Download the default caption font (IBM Plex Sans Arabic, OFL) into the workspace
  keys             Create the private keys file (if missing) and open it so the user can paste keys
  verify NAME      Read-only check that a saved key works (no media is uploaded)
  status           Everything above, as JSON, with no secret values
  record STEP S    Save onboarding progress (S = pending | done | skipped)
"""
import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path


# ---------- Windows / cross-platform basics (runs on import, so every kit script gets it) ----------

def _utf8_stdio():
    """Windows consoles and pipes default to a legacy code page; Arabic output would crash."""
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def _windows_tool_path():
    """winget adds ffmpeg to PATH only for NEW sessions; find it now so setup can continue."""
    if os.name != "nt" or shutil.which("ffmpeg"):
        return
    local = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local"))
    dirs = [local / "Microsoft/WinGet/Links"]
    dirs += sorted((local / "Microsoft/WinGet/Packages").glob("Gyan.FFmpeg*/*/bin"), reverse=True)
    dirs += [Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "ffmpeg/bin", Path("C:/ffmpeg/bin")]
    for d in dirs:
        if (d / "ffmpeg.exe").exists():
            os.environ["PATH"] = str(d) + os.pathsep + os.environ.get("PATH", "")
            return


def documents_dir():
    """The real Documents folder (on Windows it is often inside OneDrive)."""
    if os.name == "nt":
        try:
            import ctypes
            from ctypes import wintypes
            buf = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
            if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0 and buf.value:  # CSIDL_PERSONAL
                return Path(buf.value)
        except Exception:
            pass
        od = Path(os.environ.get("OneDrive", "")) / "Documents"
        if os.environ.get("OneDrive") and od.is_dir():
            return od
    return Path.home() / "Documents"


_utf8_stdio()
_windows_tool_path()

CONFIG_DIR = Path(os.environ.get("HECOM_CONFIG_DIR", Path.home() / ".config" / "hecom-clips"))
CONFIG = CONFIG_DIR / "config.json"
KEYS = CONFIG_DIR / "keys.env"
KEY_NAMES = ("GROQ_API_KEY", "PUNICA_API_KEY")
STEPS = ("tools", "workspace", "fonts", "groq", "punica", "first-test", "brand-assets")
FOLDERS = ("00_SOURCE", "10_WORK", "20_DELIVER", "brand/fonts", "brand/logo", "brand/music")
FONT_FAMILY = "IBM Plex Sans Arabic"
FONT_FILES = ("IBMPlexSansArabic-SemiBold.ttf", "IBMPlexSansArabic-Bold.ttf")
FONT_BASE = "https://raw.githubusercontent.com/google/fonts/main/ofl/ibmplexsansarabic/"

DEFAULT_SETTINGS = {
    "_note": "Approved H-Ecom choices. 'proposed' means not yet approved by the operator.",
    "caption_font": {"value": "IBM Plex Sans Arabic (SemiBold + Bold keyword)", "status": "proposed"},
    "palette": {"value": {"deep_blue": "#0B249D", "bright_blue": "#387FF6", "off_white": "#FCFEFF"},
                "status": "proposed (screenshot samples)"},
    "logo_on_exports": {"value": False, "status": "proposed: until the official HEC master file arrives"},
    "series_label_on_video": {"value": False, "status": "proposed: label goes on the cover title"},
    "music": {"value": "none (voice only)", "status": "proposed"},
    "loudness_lufs": {"value": -14, "status": "proposed"},
    "cta_registry": [],
}


# ---------- config + keys ----------

def load_config():
    return json.loads(CONFIG.read_text(encoding="utf-8")) if CONFIG.exists() else {"workspace": None, "steps": {}}


def save_config(cfg):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def read_keys():
    vals = {}
    if KEYS.exists():
        for line in KEYS.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                v = v.strip().strip('"').strip("'")
                if v:
                    vals[k.strip()] = v
    for k in KEY_NAMES:
        if os.environ.get(k):
            vals[k] = os.environ[k]
    return vals


def workspace():
    ws = load_config().get("workspace")
    return Path(ws) if ws else None


# ---------- checks ----------

def font_found(extra_dirs=()):
    dirs = [Path(d) for d in extra_dirs] + [
        Path.home() / "Library/Fonts", Path("/Library/Fonts"), Path("/System/Library/Fonts"),
        Path.home() / ".local/share/fonts", Path.home() / ".fonts", Path("/usr/share/fonts"),
        Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts",
        Path(os.environ.get("LOCALAPPDATA", "~")).expanduser() / "Microsoft/Windows/Fonts",
    ]
    for d in dirs:
        if d.is_dir():
            for f in d.rglob("IBMPlexSansArabic*"):
                return str(f.parent)
    if shutil.which("fc-list"):
        out = subprocess.run(["fc-list", FONT_FAMILY], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
        if out.strip():
            return "system (fontconfig)"
    return None


def check():
    ws = workspace()
    ffmpeg = shutil.which("ffmpeg")
    libass = False
    if ffmpeg:
        filters = subprocess.run([ffmpeg, "-hide_banner", "-filters"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
        libass = " subtitles " in filters
    font = font_found([ws / "brand/fonts"] if ws else [])
    res = {
        "os": f"{platform.system()} {platform.release()}",
        "python": platform.python_version(),
        "ffmpeg": bool(ffmpeg), "ffprobe": bool(shutil.which("ffprobe")), "libass_subtitles": libass,
        "caption_font": font or "missing",
    }
    res["render_ready"] = bool(ffmpeg and res["ffprobe"] and libass and font)
    missing = [k for k in ("ffmpeg", "ffprobe", "libass_subtitles") if not res[k]] + ([] if font else ["caption_font"])
    if missing:
        res["missing"] = missing
        res["how_to_fix"] = install_hint(missing)
    return res


def install_hint(missing):
    sysname = platform.system()
    hints = []
    if any(m in missing for m in ("ffmpeg", "ffprobe", "libass_subtitles")):
        if sysname == "Darwin":
            hints.append("brew install ffmpeg   (install Homebrew first from https://brew.sh if 'brew' is missing)")
        elif sysname == "Windows":
            hints.append("winget install --id Gyan.FFmpeg -e   (then open a new terminal)")
        else:
            hints.append("sudo apt install ffmpeg")
    if "caption_font" in missing:
        hints.append("python3 hecom.py fonts   (downloads IBM Plex Sans Arabic into the workspace)")
    return hints


# ---------- commands ----------

def cmd_init(path):
    ws = Path(path).expanduser().resolve() if path else documents_dir() / "H-Ecom Clips"
    for f in FOLDERS:
        (ws / f).mkdir(parents=True, exist_ok=True)
    settings = ws / "settings.json"
    if not settings.exists():
        settings.write_text(json.dumps(DEFAULT_SETTINGS, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    readme = ws / "READ ME FIRST.txt"
    if not readme.exists():
        readme.write_text(
            "H-Ecom Clips workspace\n"
            "======================\n\n"
            "00_SOURCE   Put your course chapters and live recordings here (or tell Claude where they are).\n"
            "10_WORK     Claude's working files: transcripts, clip plans, frames. You can ignore it.\n"
            "20_DELIVER  Finished clips, one folder per job: master, subtitled version, .srt, contact sheet.\n"
            "brand       Official logo, approved fonts and licensed music when you have them.\n"
            "settings.json  Your approved choices (font, colours, music, CTAs). Claude keeps it up to date.\n\n"
            "Your original recordings are never changed or deleted.\n", encoding="utf-8")
    cfg = load_config()
    cfg["workspace"] = str(ws)
    cfg.setdefault("steps", {})["workspace"] = "done"
    save_config(cfg)
    return {"workspace": str(ws), "folders": list(FOLDERS), "settings": str(settings)}


def cmd_fonts():
    ws = workspace()
    if not ws:
        raise SystemExit("Run 'init' first so the font has a home.")
    dest = ws / "brand" / "fonts"
    dest.mkdir(parents=True, exist_ok=True)
    got = []
    for name in FONT_FILES + ("OFL.txt",):
        target = dest / name
        if target.exists():
            got.append(name)
            continue
        try:
            with urllib.request.urlopen(FONT_BASE + name, timeout=60) as r:
                target.write_bytes(r.read())
            got.append(name)
        except (urllib.error.URLError, OSError) as e:
            raise SystemExit(f"Could not download {name}: {e}. Download IBM Plex Sans Arabic from "
                             f"https://fonts.google.com/specimen/IBM+Plex+Sans+Arabic and put the .ttf files in {dest}")
    cfg = load_config()
    cfg.setdefault("steps", {})["fonts"] = "done"
    save_config(cfg)
    return {"fonts_dir": str(dest), "files": got, "license": "SIL Open Font License 1.1 (OFL.txt)"}


def cmd_keys():
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    if not KEYS.exists():
        KEYS.write_text(
            "# H-Ecom Clips private keys. Paste each key right after the = sign (no spaces, no quotes),\n"
            "# then save (Cmd+S on Mac / Ctrl+S on Windows) and close this file.\n"
            "# Never share this file or paste keys into a chat.\n"
            "#\n"
            "# Groq key: console.groq.com -> API Keys -> Create API Key (starts with gsk_)\n"
            "GROQ_API_KEY=\n"
            "# Punica key: punica.tn -> your account -> API keys\n"
            "PUNICA_API_KEY=\n", encoding="utf-8")
    try:
        os.chmod(KEYS, 0o600)
    except OSError:
        pass
    sysname = platform.system()
    opener = (["open", "-e", str(KEYS)] if sysname == "Darwin" else
              ["notepad", str(KEYS)] if sysname == "Windows" else ["xdg-open", str(KEYS)])
    try:
        subprocess.Popen(opener)
        opened = True
    except OSError:
        opened = False
    return {"keys_file": str(KEYS), "opened_in_editor": opened,
            "configured": {k: k in read_keys() for k in KEY_NAMES}}


def cmd_verify(name):
    key = read_keys().get(name)
    if not key:
        raise SystemExit(f"{name} is not saved yet. Run 'keys', paste it, save the file, then verify again.")
    url, headers = {
        "GROQ_API_KEY": ("https://api.groq.com/openai/v1/models", {"Authorization": "Bearer " + key}),
        "PUNICA_API_KEY": ("https://punica.tn/api/v1/models", {"Authorization": "Bearer " + key}),
    }[name]
    try:
        headers["User-Agent"] = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) hecom-clips"
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
            r.read()  # never print the body: it can contain private transcript text
    except urllib.error.HTTPError as e:
        raise SystemExit(f"{name}: the service refused the key (HTTP {e.code}). Check it was copied in full.")
    except (urllib.error.URLError, OSError):
        raise SystemExit(f"{name}: could not reach the service. Check the internet connection and retry.")
    step = "groq" if name.startswith("GROQ") else "punica"
    cfg = load_config()
    cfg.setdefault("steps", {})[step] = "done"
    save_config(cfg)
    return {"key": name, "read_access": "verified",
            "note": "No media uploaded. This does not check credit balance."}


def cmd_status():
    cfg = load_config()
    ws = workspace()
    return {
        "workspace": str(ws) if ws else None,
        "workspace_folders_ok": bool(ws and all((ws / f).is_dir() for f in FOLDERS)),
        "keys_file": str(KEYS), "keys_configured": {k: k in read_keys() for k in KEY_NAMES},
        "onboarding_steps": {s: cfg.get("steps", {}).get(s, "pending") for s in STEPS},
        "computer": check(),
        "note": "Configured means a value is saved, not that it was verified. Use 'verify' for that.",
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    p = sub.add_parser("init")
    p.add_argument("--path")
    sub.add_parser("fonts")
    sub.add_parser("keys")
    p = sub.add_parser("verify")
    p.add_argument("name", choices=KEY_NAMES)
    sub.add_parser("status")
    p = sub.add_parser("record")
    p.add_argument("step", choices=STEPS)
    p.add_argument("state", choices=("pending", "done", "skipped"))
    a = ap.parse_args()
    if a.cmd == "check":
        out = check()
    elif a.cmd == "init":
        out = cmd_init(a.path)
    elif a.cmd == "fonts":
        out = cmd_fonts()
    elif a.cmd == "keys":
        out = cmd_keys()
    elif a.cmd == "verify":
        out = cmd_verify(a.name)
    elif a.cmd == "status":
        out = cmd_status()
    else:
        cfg = load_config()
        cfg.setdefault("steps", {})[a.step] = a.state
        save_config(cfg)
        out = {a.step: a.state}
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
