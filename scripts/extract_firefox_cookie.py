#!/usr/bin/env python3
"""
Extract the Douyin (douyin.com) cookie string from a logged-in Firefox profile
and write it to a file for douyin_audio.py to use.

Why Firefox: Chrome/Edge 127+ use App-Bound Encryption which blocks reading the
cookie DB. Firefox stores cookies in a plain sqlite file.

Usage:
    python extract_firefox_cookie.py [output_file] [profile_dir]

    output_file : where to write the cookie string (default: ./douyin_cookie.txt).
                  Point DOUYIN_COOKIE_FILE at this path.
    profile_dir : a specific Firefox profile dir. If omitted, the default-release
                  profile is auto-detected.

Steps before running: open Firefox, log in to https://www.douyin.com once.
"""
import os
import sys
import glob
import sqlite3
import tempfile
import shutil


def find_profile():
    candidates = []
    if sys.platform == "win32":
        base = os.path.join(os.environ.get("APPDATA", ""), "Mozilla", "Firefox", "Profiles")
    elif sys.platform == "darwin":
        base = os.path.expanduser("~/Library/Application Support/Firefox/Profiles")
    else:
        base = os.path.expanduser("~/.mozilla/firefox")
    for pat in ("*.default-release", "*.default", "*"):
        candidates += sorted(glob.glob(os.path.join(base, pat)))
    for c in candidates:
        if os.path.isfile(os.path.join(c, "cookies.sqlite")):
            return c
    return None


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.getcwd(), "douyin_cookie.txt")
    profile = sys.argv[2] if len(sys.argv) > 2 else find_profile()
    if not profile:
        sys.stderr.write("ERROR: could not find a Firefox profile with cookies.sqlite.\n")
        sys.exit(2)

    db = os.path.join(profile, "cookies.sqlite")
    # copy out to avoid lock if Firefox is open
    tmp = os.path.join(tempfile.gettempdir(), "ff_cookies_copy.sqlite")
    shutil.copy2(db, tmp)
    con = sqlite3.connect(tmp)
    rows = con.execute(
        "SELECT name, value FROM moz_cookies WHERE host LIKE '%douyin.com%'"
    ).fetchall()
    con.close()
    os.remove(tmp)

    if not rows:
        sys.stderr.write("ERROR: no douyin.com cookies found. Log in to douyin.com in "
                         "Firefox first.\n")
        sys.exit(3)

    cookie = "; ".join(f"{n}={v}" for n, v in rows)
    with open(out, "w", encoding="utf-8") as f:
        f.write(cookie)
    print(f"wrote {len(rows)} cookies ({len(cookie)} chars) -> {out}")
    print(f"now: set DOUYIN_COOKIE_FILE={out}")


if __name__ == "__main__":
    main()
