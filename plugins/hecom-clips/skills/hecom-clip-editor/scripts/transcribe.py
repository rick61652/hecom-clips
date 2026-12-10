#!/usr/bin/env python3
"""Transcribe an H-Ecom recording with Groq's hosted Whisper (the user's own GROQ_API_KEY).

Same request as the reference Groq setup: the audio is re-encoded to 16 kHz mono MP3 at 64 kbps
and sent to whisper-large-v3-turbo with response_format=verbose_json and word timestamps. The
language is Arabic (Tunisian Derja). A recording too big for one upload is sent in parts, cut at
pauses, and the word times are put back on the original timeline.

Usage:
  python3 transcribe.py <media> --out <workdir> [--language ar]

Writes <workdir>/transcript.json:
  {"engine": "groq:whisper-large-v3-turbo", "language": "ar", "duration": s,
   "words": [{"w": "...", "start": s, "end": s}, ...],
   "lines": [{"start": s, "end": s, "text": "..."}, ...]}   # words grouped at pauses, for reading

The source file is only read. Nothing that contains the key is printed.
"""
import argparse
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hecom import read_keys  # noqa: E402  (also sets UTF-8 output and finds ffmpeg on Windows)

GROQ_URL = "https://api.groq.com/openai/v1/audio/transcriptions"
DEFAULT_MODEL = "whisper-large-v3-turbo"
GROQ_MAX_BYTES = 24 * 1024 * 1024   # stay under Groq's per-file upload cap (25 MB on the free plan)
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) hecom-clips"  # Groq's CDN rejects bare script UAs


def die(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(2)


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def duration(media):
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(media)]).stdout
    try:
        return float(out.strip())
    except ValueError:
        die(f"could not read the duration of {media}")


def downsample(media, dest, start=None, dur=None):
    """16 kHz mono MP3 at 64 kbps: Whisper doesn't need more."""
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
    if start is not None:
        cmd += ["-ss", f"{start:.3f}", "-t", f"{dur:.3f}"]
    r = run(cmd + ["-i", str(media), "-vn", "-ac", "1", "-ar", "16000", "-c:a", "libmp3lame", "-b:a", "64k", str(dest)])
    if r.returncode != 0:
        die(f"could not read audio from {media}: {r.stderr[-400:]}")
    return dest


def cut_points(media, total, parts):
    """Split points for `parts` uploads, each moved to the middle of the nearest pause."""
    r = run(["ffmpeg", "-hide_banner", "-i", str(media), "-vn", "-af", "silencedetect=noise=-35dB:d=0.35", "-f", "null", "-"])
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    mids = [(a + b) / 2 for a, b in zip(starts, ends)]
    piece = total / parts
    pts = []
    for i in range(1, parts):
        t = piece * i
        near = [m for m in mids if abs(m - t) <= min(45.0, piece * 0.25)]
        pts.append(min(near, key=lambda m: abs(m - t)) if near else t)
    return pts


def multipart(fields, file_bytes, filename):
    b = uuid.uuid4().hex
    parts = [f"--{b}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode() for k, v in fields.items()]
    parts.append(f"--{b}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{filename}\"\r\n"
                 f"Content-Type: audio/mpeg\r\n\r\n".encode() + file_bytes + b"\r\n")
    parts.append(f"--{b}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={b}"


def groq_transcribe(mp3, key, model, language, label):
    body, ctype = multipart({"model": model, "response_format": "verbose_json",
                             "timestamp_granularities[]": "word", "language": language},
                            mp3.read_bytes(), mp3.name)
    req = urllib.request.Request(GROQ_URL, data=body, method="POST",
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": ctype, "User-Agent": UA})
    for attempt in range(8):
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and attempt < 7:
                wait = min(float(e.headers.get("retry-after") or 10 * (attempt + 1)), 300)
                if e.code == 429:
                    print(f"{label}: Groq's rate limit reached; waiting {wait:.0f}s and retrying…", file=sys.stderr)
                time.sleep(wait)
                continue
            die(f"Groq API {e.code} on {label}: {e.read().decode('utf-8', 'replace')[:300]}")
        except (urllib.error.URLError, OSError):
            if attempt < 7:
                time.sleep(5 * (attempt + 1))
                continue
            die("could not reach Groq; check the internet connection")


def group_lines(words, gap=0.6, max_len=10.0):
    """Readable lines for finding moments: break at pauses, sentence ends or every ~10 s."""
    lines, cur = [], []
    for w in words:
        if cur and (w["start"] - cur[-1]["end"] > gap or w["end"] - cur[0]["start"] > max_len
                    or re.search(r"[.?!؟]$", cur[-1]["w"])):
            lines.append(cur)
            cur = []
        cur.append(w)
    if cur:
        lines.append(cur)
    return [{"start": l[0]["start"], "end": l[-1]["end"], "text": " ".join(w["w"] for w in l)} for l in lines]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("media")
    ap.add_argument("--out", required=True, help="the job's work folder (10_WORK/<job>)")
    ap.add_argument("--language", default="ar")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    x = ap.parse_args()
    media = Path(x.media).expanduser().resolve()
    if not media.is_file():
        die(f"media not found: {media}")
    if not shutil.which("ffmpeg"):
        die("ffmpeg is missing; run the kit setup first")
    key = read_keys().get("GROQ_API_KEY")
    if not key:
        die("GROQ_API_KEY is not saved. Run: python3 hecom.py keys  (then verify it)")

    total = duration(media)
    words = []
    with tempfile.TemporaryDirectory(prefix="groq_tx_") as td:
        whole = downsample(media, Path(td) / "audio_16k_mono.mp3")
        size = whole.stat().st_size
        parts = max(1, math.ceil(size / GROQ_MAX_BYTES))
        cuts = [0.0] + (cut_points(media, total, parts) if parts > 1 else []) + [total]
        print(f"Calling Groq ({x.model}) on {size / 1048576:.1f} MB"
              + (f" in {parts} parts" if parts > 1 else "") + "…", file=sys.stderr)
        for i in range(len(cuts) - 1):
            a, b = cuts[i], cuts[i + 1]
            mp3 = whole if parts == 1 else downsample(media, Path(td) / f"part{i}.mp3", a, b - a)
            res = groq_transcribe(mp3, key, x.model, x.language, f"part {i + 1}/{parts}")
            for w in res.get("words") or []:
                if w.get("word", "").strip():
                    words.append({"w": w["word"].strip(), "start": round(a + float(w["start"]), 3),
                                  "end": round(a + float(w["end"]), 3)})
            if parts > 1:
                print(f"part {i + 1}/{parts} done", file=sys.stderr)

    out = Path(x.out).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    doc = {"engine": f"groq:{x.model}", "language": x.language, "duration": round(total, 3),
           "source": str(media), "words": words, "lines": group_lines(words)}
    dest = out / "transcript.json"
    dest.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"transcript": str(dest), "words": len(words), "lines": len(doc["lines"]),
                      "parts": parts, "duration_s": round(total, 1)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
