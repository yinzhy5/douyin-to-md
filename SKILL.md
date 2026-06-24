---
name: douyin-to-md
description: "Turn a Douyin (抖音) or Bilibili video into a clean Markdown transcript saved to a local knowledge base. Use when a user shares a Douyin link (v.douyin.com or douyin.com) or a Bilibili link (bilibili.com, b23.tv) and wants its spoken content as text, e.g. 'transcribe this video', 'save this to my knowledge base', or 'I don't have time to watch, give me the text'. Fully local via faster-whisper; no paid API. Douyin downloads audio only, never the full video."
---

# Douyin / Bilibili Video → Markdown

Extract the spoken content of a short video into a Markdown note. Route by platform:
**Douyin → download audio only, then transcribe. Bilibili/YouTube → subtitles first.**

First-time use requires setup (dependencies + a Douyin cookie). Read
`references/setup.md` and ensure the environment variables there are set. Bundled
scripts live in `scripts/`; invoke them with the same Python that has the deps
installed.

## A. Douyin (audio-only → faster-whisper)

Douyin burns captions into the video frame (not extractable as text) and yt-dlp's
Douyin extractor is broken, so transcribe the audio.

1. Download only the audio (original sound; no video file is kept):
   ```bash
   python scripts/douyin_audio.py "<douyin_url>" "<tmp_dir>/audio_<id>"
   ```
   Read the printed `AUDIO=<path>` line and the `META_NICK/META_DESC/META_DUR/META_ID`
   lines (use them for the slug and front-matter).
   - Requires `DOUYIN_COOKIE_FILE` (see `references/setup.md`). On cookie failure, tell
     the user to re-export the cookie rather than guessing.
   - If both the original sound and the video URL are blocked (rare), report that only
     on-screen OCR could recover it.

2. Transcribe:
   ```bash
   python scripts/transcribe.py "<AUDIO_path>" "<tmp_dir>/transcript_<id>.txt" large-v3
   ```
   `large-v3` gives the best Chinese accuracy; pass `medium` for speed. The script
   auto-selects GPU then CPU.

3. Delete the audio file after transcription (keep only text).

## B. Bilibili / YouTube (subtitles first)

```bash
python -m yt_dlp --skip-download --print "%(title)s\t%(uploader)s\t%(upload_date)s\t%(duration)s\t%(webpage_url)s" "<url>"
python -m yt_dlp --skip-download --write-subs --write-auto-subs \
  --sub-langs "zh-Hans,zh,zh-CN,zh-Hant,ai-zh,en.*" \
  --convert-subs srt -o "<tmp_dir>/%(id)s.%(ext)s" "<url>"
```
Clean the `.srt`: drop indices/timestamps, merge rolling-duplicate lines from
auto-captions, regroup into natural paragraphs (denoise only, do not rewrite). If no
subtitles exist, fall back to path A's transcription (yt-dlp `-x` can extract the
Bilibili audio).

## C. Finalize (both paths)

1. Write the note to the knowledge-base dir (`WIKI_VIDEO_DIR`, default
   `./knowledge/videos`) as `<slug>.md`. Use a kebab-case slug derived from the title.
   Front-matter template:
   ```markdown
   ---
   title: <title>
   source: douyin | bilibili | youtube
   author: <author>
   url: <url>
   video_id: "<id>"
   duration: <duration>
   captured_by: faster-whisper large-v3   # or: subtitle (manual/auto)
   date: <today>
   ---

   # <title> — <author>

   <transcript / cleaned subtitles, in paragraphs>
   ```
2. Delete temporary files in `<tmp_dir>`.
3. Report concisely (3–5 lines): title / author / duration / source (transcription or
   subtitles) / output path, plus a one-paragraph gist of the content.

For multiple URLs, process each into its own `<slug>.md`.
