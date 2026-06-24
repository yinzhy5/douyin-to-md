# Setup & Configuration

One-time setup for the `douyin-to-md` skill. All processing is local (no paid API).

## 1. Install dependencies

Python 3.9+ recommended.

```bash
pip install faster-whisper f2 yt-dlp httpx av imageio-ffmpeg
```

- **faster-whisper** — local speech-to-text engine.
- **f2** — Douyin downloader that handles cookies + request signing (yt-dlp's Douyin
  extractor is unreliable; f2 is required for Douyin).
- **yt-dlp** — used for Bilibili/YouTube subtitle download.
- **av (PyAV) + imageio-ffmpeg** — audio decoding / extraction (bundles ffmpeg).

### GPU (optional but recommended for speed)

For NVIDIA GPUs, install the CUDA 12 runtime libs as pip packages:

```bash
pip install nvidia-cublas-cu12 nvidia-cudnn-cu12
```

`transcribe.py` auto-discovers these on Windows. If `import ctranslate2` crashes with
a delay-load error (exit code `0xC06D007F`), the CUDA/cuDNN versions don't match the
installed `ctranslate2`. A known-good combo for ctranslate2 4.x is
`nvidia-cudnn-cu12==9.1.0.70` + `nvidia-cublas-cu12==12.4.5.8`. No NVIDIA GPU → it
falls back to CPU automatically.

### Windows + conda gotcha

When the conda env's `python.exe` is invoked directly (no `conda activate`), numpy's
MKL DLLs in `<env>/Library/bin` are not on PATH and `import numpy` hard-crashes.
`transcribe.py` adds that directory automatically, so direct invocation works.

## 2. Configuration (environment variables)

| Variable | Used by | Meaning |
|---|---|---|
| `DOUYIN_COOKIE_FILE` | douyin_audio.py | Path to a file holding your Douyin cookie string (required for Douyin). |
| `WHISPER_MODEL` | transcribe.py | Model size: `tiny`/`base`/`small`/`medium`/`large-v3`. Default `large-v3`. |
| `WHISPER_MODEL_DIR` | transcribe.py | Where model weights are stored. Set to keep them off the system drive. |
| `WHISPER_DEVICE` | transcribe.py | `cuda`/`cpu`/`auto` (default auto). |
| `WIKI_VIDEO_DIR` | the skill | Output dir for transcript `.md` files (default `./knowledge/videos`). |

## 3. Get a Douyin cookie

Douyin blocks anonymous downloads; a logged-in cookie is required. Cookies expire
periodically — re-export when downloads start failing with "cookie/请求失败".

### Option A — Firefox (scripted, recommended)

Chrome/Edge 127+ encrypt their cookie DB (App-Bound Encryption), so use Firefox:

1. Open Firefox, log in once at https://www.douyin.com
2. Run:
   ```bash
   python scripts/extract_firefox_cookie.py ./douyin_cookie.txt
   export DOUYIN_COOKIE_FILE=$PWD/douyin_cookie.txt   # Windows: set DOUYIN_COOKIE_FILE=...
   ```

### Option B — browser extension (any browser)

1. Install a "Get cookies.txt" / "cookies.txt export" extension.
2. On douyin.com (logged in), export cookies.
3. Convert to a single cookie string `name1=value1; name2=value2; ...` and save it to a
   file; point `DOUYIN_COOKIE_FILE` at it.

## 4. Quick test

```bash
python scripts/douyin_audio.py "<douyin_share_url>" ./_tmp/audio_test
python scripts/transcribe.py ./_tmp/audio_test.mp3 ./_tmp/out.txt large-v3
```
