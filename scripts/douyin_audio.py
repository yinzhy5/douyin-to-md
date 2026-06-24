#!/usr/bin/env python3
"""
Download only the AUDIO of a Douyin video (no video file kept), using the f2
library which handles Douyin's cookie + request signature.

Strategy:
  A) Prefer the video's "original sound" (music play_url): a small audio-only
     file (a few MB) — true audio-only download.
  B) If the original sound is blocked/missing, fall back to ffmpeg pulling only
     the audio stream (-vn) from the video URL (no video file written).

Usage:
    python douyin_audio.py <douyin_url> <output_base_path_without_ext>

On success the LAST line printed is:
    AUDIO=<absolute path to the audio file>
plus metadata lines:
    META_ID= / META_NICK= / META_DESC= / META_DUR=   (duration in ms)

Requirements:
    pip install f2 httpx imageio-ffmpeg
    A valid Douyin cookie string in the file pointed to by env DOUYIN_COOKIE_FILE
    (see references/setup.md for how to export it). Cookies expire periodically.
"""
import os
import sys
import asyncio
import subprocess

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import httpx
from f2.apps.douyin.handler import DouyinHandler
from f2.apps.douyin.utils import ClientConfManager, AwemeIdFetcher


def get_cookie():
    path = os.environ.get("DOUYIN_COOKIE_FILE")
    if not path or not os.path.isfile(path):
        sys.stderr.write(
            "ERROR: set DOUYIN_COOKIE_FILE to a file containing your Douyin cookie "
            "string.\nSee references/setup.md for how to export it from a logged-in "
            "browser.\n"
        )
        sys.exit(2)
    with open(path, encoding="utf-8") as f:
        return f.read().strip()


def ffmpeg_bin():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def download_url(url, out_path, headers):
    total = 0
    with httpx.stream("GET", url, headers=headers, timeout=60, follow_redirects=True) as r:
        r.raise_for_status()
        with open(out_path, "wb") as f:
            for chunk in r.iter_bytes(chunk_size=1 << 16):
                f.write(chunk)
                total += len(chunk)
    return total


async def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    url = sys.argv[1]
    out_base = sys.argv[2]
    cookie = get_cookie()

    headers = ClientConfManager.headers()  # default UA + Referer
    kwargs = {
        "headers": headers,
        "cookie": cookie,
        "proxies": {"http://": None, "https://": None},
        "timeout": 30,
        "max_retries": 5,
        "max_connections": 5,
        "max_tasks": 3,
    }

    aweme_id = await AwemeIdFetcher.get_aweme_id(url)
    print("[*] aweme_id", aweme_id, flush=True)

    handler = DouyinHandler(kwargs)
    video = await handler.fetch_one_video(aweme_id)

    desc = (video.desc or "").replace("\n", " ")
    vurls = video.video_play_addr or []
    if isinstance(vurls, str):
        vurls = [vurls]

    print(f"META_ID={aweme_id}", flush=True)
    print(f"META_NICK={video.nickname}", flush=True)
    print(f"META_DESC={desc}", flush=True)
    print(f"META_DUR={video.duration}", flush=True)
    print(f"[*] music_status={video.music_status} "
          f"music_url={'yes' if video.music_play_url else 'no'} "
          f"video_mirrors={len(vurls)}", flush=True)

    dl_headers = {
        "User-Agent": headers.get("User-Agent", ""),
        "Referer": "https://www.douyin.com/",
    }

    # Plan A: original sound (small, true audio-only)
    if video.music_status == 1 and video.music_play_url:
        out = out_base + ".mp3"
        try:
            print("[*] plan A: downloading original sound ...", flush=True)
            n = download_url(video.music_play_url, out, dl_headers)
            print(f"[*] got {n/1024/1024:.2f} MB", flush=True)
            print(f"AUDIO={os.path.abspath(out)}", flush=True)
            return
        except Exception as e:
            print(f"[!] original sound failed ({e}); falling back to plan B", flush=True)
    else:
        print("[*] original sound unavailable; using plan B", flush=True)

    # Plan B: ffmpeg extracts only the audio stream from the video URL
    if not vurls:
        print("[ERR] no video URL available", flush=True)
        sys.exit(3)
    out = out_base + ".m4a"
    ff = ffmpeg_bin()
    hdr = f"Referer: https://www.douyin.com/\r\nUser-Agent: {dl_headers['User-Agent']}\r\n"
    for i, vurl in enumerate(vurls):
        print(f"[*] plan B: ffmpeg audio extract, mirror {i+1}/{len(vurls)} ...", flush=True)
        cmd = [ff, "-y", "-headers", hdr, "-i", vurl, "-vn", "-c:a", "copy", out]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode == 0 and os.path.isfile(out) and os.path.getsize(out) > 0:
            print(f"[*] extracted {os.path.getsize(out)/1024/1024:.2f} MB", flush=True)
            print(f"AUDIO={os.path.abspath(out)}", flush=True)
            return
        print(f"[!] mirror {i+1} failed: {r.stderr[-300:]}", flush=True)
    print("[ERR] all mirrors failed", flush=True)
    sys.exit(4)


if __name__ == "__main__":
    asyncio.run(main())
