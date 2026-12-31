# -*- coding: utf-8 -*-
"""Locate the Steam install of Standard Procedures (AppID 3585490).

Only uses the Python standard library. Read-only: never writes to game dirs.
"""
import json
import os
import re
import sys

APPID = 3585490
GAME_NAME = "Standard Procedures"
REQUIRED_FILES = ("Standard_Procedures.pck", "Standard_Procedures.exe")
FALLBACK_STEAM_ROOTS = [
    r"C:\Program Files (x86)\Steam",
    r"C:\Program Files\Steam",
    r"D:\Steam",
    r"E:\Steam",
    r"G:\Steam",
]


# ---------------------------------------------------------------------------
# Steam root
# ---------------------------------------------------------------------------
def _steam_root_from_registry():
    try:
        import winreg
    except ImportError:  # non-Windows
        return None
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as k:
            value, _ = winreg.QueryValueEx(k, "SteamPath")
    except OSError:
        return None
    if not value:
        return None
    return os.path.normpath(str(value))


def find_steam_root():
    """Return the Steam root directory (str) or None."""
    root = _steam_root_from_registry()
    if root and os.path.isdir(os.path.join(root, "steamapps")):
        return root
    for cand in FALLBACK_STEAM_ROOTS:
        if os.path.isfile(os.path.join(cand, "steam.exe")) or \
           os.path.isdir(os.path.join(cand, "steamapps")):
            return os.path.normpath(cand)
    return None


# ---------------------------------------------------------------------------
# Valve KeyValues (VDF/ACF) parser
# ---------------------------------------------------------------------------
_ESCAPES = {"n": "\n", "t": "\t", "\\": "\\", '"': '"'}


def _tokenize(text):
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c in " \t\r\n":
            i += 1
        elif c == "{" or c == "}":
            yield c
            i += 1
        elif c == '"':
            i += 1
            buf = []
            while i < n and text[i] != '"':
                if text[i] == "\\" and i + 1 < n:
                    buf.append(_ESCAPES.get(text[i + 1], text[i + 1]))
                    i += 2
                else:
                    buf.append(text[i])
                    i += 1
            i += 1  # closing quote
            yield "".join(buf)
        elif c == "/" and text[i:i + 2] == "//":
            while i < n and text[i] != "\n":
                i += 1
        else:  # unquoted token
            j = i
            while j < n and text[j] not in " \t\r\n{}\"":
                j += 1
            yield text[i:j]
            i = j


def parse_vdf(text):
    """Parse Valve KeyValues text into nested dicts. Keys are case-preserved.
    Duplicate keys are kept as the last occurrence, except nested dicts merge
    into a list-free dict (sufficient for libraryfolders / appmanifest)."""
    tokens = list(_tokenize(text))
    pos = 0

    def parse_block():
        nonlocal pos
        result = {}
        while pos < len(tokens):
            tok = tokens[pos]
            if tok == "}":
                pos += 1
                return result
            key = tok
            pos += 1
            if pos >= len(tokens):
                break
            nxt = tokens[pos]
            if nxt == "{":
                pos += 1
                result[key] = parse_block()
            else:
                result[key] = nxt
                pos += 1
        return result

    top = {}
    while pos < len(tokens):
        key = tokens[pos]
        pos += 1
        if pos < len(tokens) and tokens[pos] == "{":
            pos += 1
            top[key] = parse_block()
        elif pos < len(tokens):
            top[key] = tokens[pos]
            pos += 1
    return top


def _read_vdf(path):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return parse_vdf(f.read())


def _ci_get(d, key):
    """Case-insensitive dict lookup (Steam keys vary in case)."""
    if not isinstance(d, dict):
        return None
    if key in d:
        return d[key]
    lk = key.lower()
    for k, v in d.items():
        if k.lower() == lk:
            return v
    return None


# ---------------------------------------------------------------------------
# Library folders
# ---------------------------------------------------------------------------
def _norm_library_path(p):
    # vdf values already unescaped by tokenizer (\\ -> \); normalize anyway.
    p = p.replace("\\\\", "\\")
    return os.path.normpath(p)


def find_library_folders(steam_root):
    """Return list of steamapps directories for every Steam library (main first)."""
    result = []
    seen = set()

    def add(steamapps):
        key = os.path.normcase(os.path.normpath(steamapps))
        if key not in seen and os.path.isdir(steamapps):
            seen.add(key)
            result.append(os.path.normpath(steamapps))

    if steam_root:
        main = os.path.join(steam_root, "steamapps")
        add(main)
        vdf_path = os.path.join(main, "libraryfolders.vdf")
        if os.path.isfile(vdf_path):
            try:
                data = _read_vdf(vdf_path)
            except OSError:
                data = {}
            lf = _ci_get(data, "libraryfolders") or {}
            for _idx, entry in lf.items():
                if not isinstance(entry, dict):
                    continue
                path = _ci_get(entry, "path")
                if path:
                    add(os.path.join(_norm_library_path(path), "steamapps"))
    return result


# ---------------------------------------------------------------------------
# Game lookup
# ---------------------------------------------------------------------------
def _read_manifest(path):
    try:
        data = _read_vdf(path)
    except OSError:
        return None
    return _ci_get(data, "AppState") or {}


def _check_install(install_dir):
    return all(os.path.isfile(os.path.join(install_dir, f)) for f in REQUIRED_FILES)


def _entry(install_dir, library, appid, name, buildid):
    d = {
        "install_dir": install_dir,
        "library": library,
        "appid": str(appid),
        "name": name,
    }
    if buildid is not None:
        d["buildid"] = str(buildid)
    return d


def find_game_install(appid=APPID, name_hint=GAME_NAME):
    """Return dict {install_dir, library, appid, name, buildid?} or None.

    Strategy: appmanifest_<appid>.acf first; fallback scans every
    appmanifest_*.acf and matches the `name` field against name_hint.
    """
    try:
        steam_root = find_steam_root()
    except Exception:
        steam_root = None
    libs = find_library_folders(steam_root) if steam_root else []

    # 1) exact appid manifest
    for steamapps in libs:
        mf = os.path.join(steamapps, "appmanifest_%s.acf" % appid)
        if not os.path.isfile(mf):
            continue
        state = _read_manifest(mf)
        if not state:
            continue
        installdir = _ci_get(state, "installdir")
        if not installdir:
            continue
        install_dir = os.path.join(steamapps, "common", installdir)
        if _check_install(install_dir):
            return _entry(install_dir, steamapps, appid,
                          _ci_get(state, "name") or name_hint,
                          _ci_get(state, "buildid"))

    # 2) fallback: match by name across all manifests
    hint = name_hint.lower()
    for steamapps in libs:
        try:
            names = os.listdir(steamapps)
        except OSError:
            continue
        for fn in sorted(names):
            if not (fn.startswith("appmanifest_") and fn.endswith(".acf")):
                continue
            state = _read_manifest(os.path.join(steamapps, fn))
            if not state:
                continue
            name = _ci_get(state, "name") or ""
            if hint not in name.lower():
                continue
            installdir = _ci_get(state, "installdir")
            if not installdir:
                continue
            install_dir = os.path.join(steamapps, "common", installdir)
            if _check_install(install_dir):
                got_appid = _ci_get(state, "appid") or fn[len("appmanifest_"):-4]
                return _entry(install_dir, steamapps, got_appid, name,
                              _ci_get(state, "buildid"))
    return None


# ---------------------------------------------------------------------------
# CLI self-test
# ---------------------------------------------------------------------------
def _diagnose():
    """Read-only diagnostics: explain a None result, probe known standalone dirs."""
    info = {}
    info["steam_root"] = find_steam_root()
    info["libraries"] = find_library_folders(info["steam_root"]) if info["steam_root"] else []
    found = find_game_install()
    info["found"] = found
    if found is None:
        info["reason"] = "not_in_steam_library"
        standalone = []
        for cand in [r"D:\Standard Procedures\Standard Procedures",
                     r"D:\Standard Procedures"]:
            if os.path.isdir(cand):
                standalone.append({"path": cand, "has_required_files": _check_install(cand)})
        info["standalone_probe"] = standalone
    return info


def main():
    out = _diagnose()
    sys.stdout.write(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
