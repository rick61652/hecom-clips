#!/usr/bin/env python3
"""Transcribe H-Ecom footage with the user's own keys.

Two steps, each for what it is best at:
  groq    Whole recording -> timed transcript with word times (Whisper large-v3 hosted on Groq),
          to FIND clips and cut on exact times. Long recordings are split at pauses into ~10-minute
          pieces and stitched back on the original timeline.
  fennec  Only the chosen ranges -> Punica Fennec text, which writes Tunisian Derja properly and keeps
          French/English in Latin letters, to WRITE the final subtitles.

Usage:
  python3 transcribe.py groq <media> --out <workdir>
  python3 transcribe.py fennec <media> --transcript <workdir>/transcript.json --from 00:12:03.4 --to 00:12:58 --out <workdir>

Writes <workdir>/transcript.json:
  {"engine": "groq:whisper-large-v3", "language": "ar", "duration": s,
   "segments": [{"start": s, "end": s, "text": "...", "words": [{"w": "...", "start": s, "end": s}]}]}

Keys are read from ~/.config/hecom-clips/keys.env (see hecom.py keys). Nothing that contains a key is
printed. The source file is only read.
"""
import argparse
import json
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
from hecom import read_keys  # noqa: E402

GROQ = "https://api.groq.com/openai/v1/audio/transcriptions"
GROQ_MODEL = "whisper-large-v3"          # better than -turbo on Arabic; same API
FENNEC = "https://punica.tn/api/v1/audio/transcriptions"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) hecom-clips"  # Groq's CDN rejects bare script UAs
PIECE = 600.0                            # target piece length (s); 64 kbps mono mp3 ≈ 4.8 MB per piece


def die(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(2)


def tc(v):
    s = 0.0
    for p in str(v).replace(",", ".").split(":"):
        s = s * 60 + float(p)
    return s


def key(name):
    k = read_keys().get(name)
    if not k:
        die(f"{name} is not saved. Run: python3 hecom.py keys  (then verify it)")
    return k


def ffmpeg_audio(media, dest, start=None, dur=None, codec="mp3"):
    if not shutil.which("ffmpeg"):
        die("ffmpeg is missing; run the kit setup first")
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
    if start is not None:
        cmd += ["-ss", f"{start:.3f}"]
    if dur is not None:
        cmd += ["-t", f"{dur:.3f}"]
    cmd += ["-i", str(media), "-vn", "-ac", "1", "-ar", "16000"]
    cmd += ["-c:a", "libmp3lame", "-b:a", "64k"] if codec == "mp3" else ["-c:a", "pcm_s16le"]
    r = subprocess.run(cmd + [str(dest)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        die(f"could not read audio from {media}: {r.stderr[-400:]}")


def duration(media):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                          str(media)], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.strip()
    try:
        return float(out)
    except ValueError:
        die(f"could not read the duration of {media}")


def split_points(media, total):
    """Cut points near every PIECE seconds, moved to the middle of the nearest pause."""
    if total <= PIECE * 1.2:
        return []
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(media), "-vn", "-af",
                        "silencedetect=noise=-35dB:d=0.35", "-f", "null", "-"], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    mids = [(a + b) / 2 for a, b in zip(starts, ends)]
    window = min(45.0, PIECE * 0.25)   # never search so far back that pieces could shrink or repeat
    pts, t = [], PIECE
    while t < total - PIECE * 0.3:
        near = [m for m in mids if abs(m - t) <= window]
        pts.append(min(near, key=lambda m: abs(m - t)) if near else t)
        t = pts[-1] + PIECE              # always moves forward by at least 0.75 × PIECE
    return pts


def multipart(fields, file_bytes, filename, ctype):
    b = uuid.uuid4().hex
    parts = [f"--{b}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode()
             for k, vs in fields.items() for v in (vs if isinstance(vs, list) else [vs])]
    parts.append(f"--{b}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{filename}\"\r\n"
                 f"Content-Type: {ctype}\r\n\r\n".encode() + file_bytes + b"\r\n")
    parts.append(f"--{b}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={b}"


def post(url, headers, body, timeout=300, label="request"):
    req = urllib.request.Request(url, data=body, headers={**headers, "User-Agent": UA}, method="POST")
    for attempt in range(8):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and attempt < 7:
                wait = min(float(e.headers.get("retry-after") or 10 * (attempt + 1)), 300)
                if e.code == 429:
                    print(f"{label}: provider rate limit reached; waiting {wait:.0f}s and retrying…", file=sys.stderr)
                time.sleep(wait)
                continue
            detail = e.read().decode("utf-8", "replace")[:300]
            raise RuntimeError(f"HTTP {e.code}: {detail}") from None
        except (urllib.error.URLError, OSError):
            if attempt < 7:
                time.sleep(5 * (attempt + 1))
                continue
            raise RuntimeError("network error; check the internet connection") from None


# ---------- Groq: whole recording, timed ----------

def groq(media, out, language="ar"):
    k = key("GROQ_API_KEY")
    total = duration(media)
    cuts = [0.0] + split_points(media, total) + [total]
    segments = []
    with tempfile.TemporaryDirectory() as t:
        for i in range(len(cuts) - 1):
            a, b = cuts[i], cuts[i + 1]
            mp3 = Path(t) / f"p{i}.mp3"
            ffmpeg_audio(media, mp3, start=a, dur=b - a)
            body, ctype = multipart({"model": GROQ_MODEL, "language": language, "temperature": "0",
                                     "response_format": "verbose_json",
                                     "timestamp_granularities[]": ["word", "segment"]},
                                    mp3.read_bytes(), "audio.mp3", "audio/mpeg")
            try:
                res = post(GROQ, {"Authorization": f"Bearer {k}", "Content-Type": ctype}, body,
                           label=f"piece {i + 1}/{len(cuts) - 1}")
            except RuntimeError as e:
                die(f"Groq could not transcribe piece {i + 1} ({a:.0f}–{b:.0f}s): {e}")
            segs = [s for s in res.get("segments", []) if s.get("text", "").strip()]
            buckets = [[] for _ in segs]
            for w in res.get("words") or []:  # each word goes to exactly one segment: the last one starting before it
                if not w.get("word", "").strip() or not segs:
                    continue
                ws = float(w["start"])
                j = max([n for n, s in enumerate(segs) if float(s["start"]) <= ws + 0.05] or [0])
                buckets[j].append({"w": w["word"].strip(), "start": round(a + ws, 3),
                                   "end": round(a + float(w["end"]), 3)})
            for s, ws in zip(segs, buckets):
                segments.append({"start": round(a + float(s["start"]), 3), "end": round(a + float(s["end"]), 3),
                                 "text": s["text"].strip(), "words": ws})
            print(f"piece {i + 1}/{len(cuts) - 1} done ({a:.0f}–{b:.0f}s)", file=sys.stderr)
    out.mkdir(parents=True, exist_ok=True)
    doc = {"engine": f"groq:{GROQ_MODEL}", "language": language, "duration": round(total, 3),
           "source": str(media), "segments": segments}
    dest = out / "transcript.json"
    dest.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"transcript": str(dest), "segments": len(segments), "pieces": len(cuts) - 1,
            "duration_s": round(total, 1),
            "note": "Whisper text is a review cue for Derja (no speaker labels; French may come out in Arabic "
                    "letters). Use it to find moments and times; write subtitles from the fennec step."}


# ---------- Fennec: chosen ranges, Derja text ----------

def chunks(segments, a, b, max_len=8.0):
    """Split [a,b] on segment boundaries into <= max_len pieces (long segments split between words)."""
    out = []
    for s in segments:
        if s["end"] <= a or s["start"] >= b:
            continue
        words = [w for w in s.get("words", []) if a <= w["start"] < b]
        if words and s["end"] - s["start"] > max_len:
            cur = [words[0]]
            for w in words[1:]:
                if w["end"] - cur[0]["start"] > max_len:
                    out.append((cur[0]["start"], cur[-1]["end"]))
                    cur = []
                cur.append(w)
            out.append((cur[0]["start"], cur[-1]["end"]))
        else:
            out.append((max(a, s["start"]), min(b, s["end"])))
    if not out:  # no transcript coverage: fixed windows
        t = a
        while t < b:
            out.append((t, min(b, t + 6.0)))
            t += 6.0
    return out


def fennec(media, transcript_path, a, b, out):
    k = key("PUNICA_API_KEY")
    segs = json.loads(Path(transcript_path).read_text(encoding="utf-8")).get("segments", []) if transcript_path else []
    pieces = chunks(segs, a, b)
    rows = []
    with tempfile.TemporaryDirectory() as t:
        for i, (s0, s1) in enumerate(pieces, 1):
            wav = Path(t) / f"c{i}.wav"
            ffmpeg_audio(media, wav, start=max(0, s0 - 0.05), dur=(s1 - s0) + 0.1, codec="wav")
            body, ctype = multipart({"model": "fennec"}, wav.read_bytes(), "chunk.wav", "audio/wav")
            try:
                text = (post(FENNEC, {"Authorization": f"Bearer {k}", "Content-Type": ctype}, body,
                             timeout=120, label=f"chunk {i}").get("text") or "").strip()
            except RuntimeError as e:
                text = None
                print(f"chunk {i}: Fennec failed ({e}); keeping the Whisper text for review", file=sys.stderr)
            asr = " ".join(s["text"] for s in segs if s["start"] < s1 and s["end"] > s0)
            rows.append({"start": round(s0, 3), "end": round(s1, 3), "fennec_text": text, "whisper_text": asr})
            print(f"chunk {i}/{len(pieces)} done", file=sys.stderr)
    out.mkdir(parents=True, exist_ok=True)
    dest = out / f"fennec_{a:.1f}-{b:.1f}.json"
    dest.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"file": str(dest), "chunks": len(rows), "failed_chunks": sum(r["fennec_text"] is None for r in rows),
            "note": "Times are source times of each chunk. Fennec gives no word times inside a chunk."}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("groq")
    p.add_argument("media")
    p.add_argument("--out", required=True)
    p.add_argument("--language", default="ar", help="Whisper language hint (default ar)")
    p = sub.add_parser("fennec")
    p.add_argument("media")
    p.add_argument("--transcript", help="transcript.json from the groq step (for chunk boundaries)")
    p.add_argument("--from", dest="a", required=True)
    p.add_argument("--to", dest="b", required=True)
    p.add_argument("--out", required=True)
    x = ap.parse_args()
    media = Path(x.media).expanduser().resolve()
    if not media.is_file():
        die(f"media not found: {media}")
    if x.cmd == "groq":
        res = groq(media, Path(x.out).expanduser(), x.language)
    else:
        a, b = tc(x.a), tc(x.b)
        if b <= a:
            die("--to must be after --from")
        res = fennec(media, x.transcript, a, b, Path(x.out).expanduser())
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
