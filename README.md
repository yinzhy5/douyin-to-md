# douyin-to-md

A [Claude Agent Skill](https://docs.claude.com/en/docs/agents-and-tools/agent-skills) that turns **Douyin (抖音)** and **Bilibili** videos into clean Markdown transcripts in your local knowledge base.

- 🎧 **Douyin: audio-only** — downloads just the original sound via [`f2`](https://github.com/Johnserf-Seed/f2) (handles Douyin's cookie + request signing, which yt-dlp can't), never the full video.
- 📝 **Bilibili/YouTube: subtitles first** — pulls existing captions with `yt-dlp`, falls back to transcription if none.
- 🖥️ **Fully local** — speech-to-text by [`faster-whisper`](https://github.com/SYSTRAN/faster-whisper) (GPU if available, else CPU). No paid API.
- 📂 Outputs a Markdown note with YAML front-matter, ready for Obsidian / any vault.

## Install

Drop the `douyin-to-md/` folder into your skills directory (e.g. `~/.claude/skills/`),
or install the packaged zip via your skills manager. Then install dependencies:

```bash
pip install -r requirements.txt
```

See [`references/setup.md`](references/setup.md) for full setup, including how to export
a Douyin cookie and (optional) GPU/CUDA notes.

## Usage

Once installed, just share a link with Claude:

> "Transcribe this and save it to my notes: https://v.douyin.com/xxxxx/"

Or run the scripts directly:

```bash
# Douyin: audio only -> transcript
python scripts/douyin_audio.py "<douyin_url>" ./_tmp/audio
python scripts/transcribe.py ./_tmp/audio.mp3 ./out.txt large-v3

# Bilibili: subtitles
python -m yt_dlp --write-subs --write-auto-subs --convert-subs srt --skip-download "<bilibili_url>"
```

## Configuration

| Env var | Meaning |
|---|---|
| `DOUYIN_COOKIE_FILE` | Path to your Douyin cookie string (required for Douyin). |
| `WHISPER_MODEL` | `tiny`/`small`/`medium`/`large-v3` (default `large-v3`). |
| `WHISPER_MODEL_DIR` | Where model weights are stored (keep off system drive). |
| `WHISPER_DEVICE` | `cuda`/`cpu`/`auto`. |
| `WIKI_VIDEO_DIR` | Output dir for `.md` notes (default `./knowledge/videos`). |

## How it works

```
Douyin link ─▶ douyin_audio.py (f2: original sound, audio-only) ─┐
Bilibili link ─▶ yt-dlp subtitles ──────────────────────────────┤
                                                                 ▼
                                          transcribe.py (faster-whisper)
                                                                 ▼
                                          <slug>.md  (front-matter + text)
```

## Credits

Built on [f2](https://github.com/Johnserf-Seed/f2), [faster-whisper](https://github.com/SYSTRAN/faster-whisper), and [yt-dlp](https://github.com/yt-dlp/yt-dlp). MIT licensed.
