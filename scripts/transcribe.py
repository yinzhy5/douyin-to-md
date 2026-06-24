#!/usr/bin/env python3
"""
Local speech-to-text with faster-whisper (GPU if available, else CPU).

Usage:
    python transcribe.py <audio_or_video> <output.txt> [model] [language]

Args:
    audio_or_video : input media file (mp3/m4a/wav/mp4...). Decoded via PyAV,
                     tolerant of broken audio packets common in scraped media.
    output.txt     : where the plain transcript is written (UTF-8).
    model          : whisper model size/id (default: env WHISPER_MODEL or "large-v3").
                     Options: tiny, base, small, medium, large-v3 ...
    language       : language code (default: env WHISPER_LANG or "zh"). Pass "auto"
                     to let whisper detect.

Optional env vars:
    WHISPER_MODEL_DIR : where to store/find model weights (default: faster-whisper's
                        own HF cache). Set this to keep models off the system drive.
    WHISPER_DEVICE    : "cuda" | "cpu" | "auto" (default auto-detect).

Notes on Windows + conda: this script auto-adds the conda env's `Library\\bin`
(numpy's MKL lives there; missing it makes `import numpy` crash) and any installed
nvidia-*-cu12 pip package bin dirs (CUDA/cuDNN for GPU). Harmless on Linux/macOS.
"""
import os
import sys
import time

# --- Windows DLL discovery (no-op elsewhere) --------------------------------
if sys.platform == "win32":
    _dirs = []
    # conda MKL (numpy) — without this, `import numpy` can hard-crash when the
    # env's python.exe is invoked directly (no `conda activate`).
    _libbin = os.path.join(sys.prefix, "Library", "bin")
    if os.path.isdir(_libbin):
        _dirs.append(_libbin)
    # nvidia CUDA/cuDNN shipped as pip packages (nvidia-*-cu12)
    for _sp in (p for p in sys.path if p.endswith("site-packages")):
        _nv = os.path.join(_sp, "nvidia")
        if os.path.isdir(_nv):
            for _sub in ("cublas", "cudnn", "cuda_runtime", "cuda_nvrtc"):
                _b = os.path.join(_nv, _sub, "bin")
                if os.path.isdir(_b):
                    _dirs.append(_b)
    for _d in _dirs:
        try:
            os.add_dll_directory(_d)
        except OSError:
            pass
        os.environ["PATH"] = _d + os.pathsep + os.environ.get("PATH", "")
    # tolerate multiple OpenMP runtimes (MKL's libiomp vs others)
    os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import numpy as np  # noqa: E402
from faster_whisper import WhisperModel  # noqa: E402


def load_audio(path, sr=16000):
    """Decode any media file to mono float32 at `sr` Hz, skipping bad packets."""
    import av

    container = av.open(path)
    stream = next(s for s in container.streams if s.type == "audio")
    resampler = av.audio.resampler.AudioResampler(format="s16", layout="mono", rate=sr)
    chunks, bad = [], 0
    for packet in container.demux(stream):
        try:
            for frame in packet.decode():
                for rf in resampler.resample(frame):
                    chunks.append(rf.to_ndarray().reshape(-1))
        except Exception:
            bad += 1
            continue
    container.close()
    if bad:
        print(f"[!] skipped {bad} bad audio packets", flush=True)
    if not chunks:
        return np.zeros(0, dtype=np.float32)
    return np.concatenate(chunks).astype(np.float32) / 32768.0


def make_model(model_name):
    model_dir = os.environ.get("WHISPER_MODEL_DIR") or None
    want = os.environ.get("WHISPER_DEVICE", "auto")
    # ordered (device, compute_type) attempts
    attempts = []
    if want in ("auto", "cuda"):
        attempts += [("cuda", "float16"), ("cuda", "int8_float16")]
    attempts += [("cpu", "int8")]
    last = None
    for device, ctype in attempts:
        try:
            m = WhisperModel(model_name, device=device, compute_type=ctype,
                             download_root=model_dir)
            return m, f"{device}/{ctype}"
        except Exception as e:  # try next fallback
            last = e
            print(f"[!] {device}/{ctype} unavailable: {str(e)[:120]}", flush=True)
    raise RuntimeError(f"could not initialize any whisper backend: {last}")


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    src = sys.argv[1]
    out = sys.argv[2]
    model_name = sys.argv[3] if len(sys.argv) > 3 else os.environ.get("WHISPER_MODEL", "large-v3")
    lang = sys.argv[4] if len(sys.argv) > 4 else os.environ.get("WHISPER_LANG", "zh")
    lang = None if lang == "auto" else lang

    t0 = time.time()
    print(f"[*] loading model {model_name} ...", flush=True)
    model, dev = make_model(model_name)
    print(f"[*] model ready ({dev}) in {time.time()-t0:.1f}s", flush=True)

    print(f"[*] decoding audio {src} ...", flush=True)
    audio = load_audio(src)
    print(f"[*] audio {len(audio)/16000:.0f}s, transcribing ...", flush=True)

    segments, info = model.transcribe(audio, language=lang, vad_filter=True, beam_size=5)
    print(f"[*] language: {info.language}", flush=True)

    lines, t1 = [], time.time()
    for i, seg in enumerate(segments):
        lines.append(seg.text.strip())
        if i % 20 == 0:
            print(f"  [{seg.end:6.0f}s] {seg.text.strip()[:40]}", flush=True)

    text = "\n".join(lines)
    with open(out, "w", encoding="utf-8") as f:
        f.write(text)
    el = time.time() - t1
    print(f"[OK] {len(lines)} segments, {len(text)} chars, {el:.0f}s "
          f"({info.duration/max(el,1):.1f}x realtime)", flush=True)
    print(f"[OK] wrote {out}", flush=True)


if __name__ == "__main__":
    main()
