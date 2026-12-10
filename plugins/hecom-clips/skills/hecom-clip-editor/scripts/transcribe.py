#!/usr/bin/env python3
"""Transcribe H-Ecom footage with the user's own keys.

Two steps, each for what it is best at:
  assemblyai  Whole recording -> timed sentences (to FIND clips and cut on exact times).
  fennec      Only the chosen ranges -> Punica Fennec text, which writes Tunisian Derja properly and
              keeps French/English in Latin letters (to WRITE the final subtitles).

Usage:
  python3 transcribe.py assemblyai <media> --out <workdir>
  python3 transcribe.py fennec <media> --sentences <workdir>/sentences.json --from 00:12:03.4 --to 00:12:58 --out <workdir>

Keys are read from ~/.config/hecom-clips/keys.env (see hecom.py keys). Nothing is printed that
contains a key. The source file is only read.
"""
import argparse
import json
import os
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

AAI = "https://api.assemblyai.com/v2"
FENNEC = "https://punica.tn/api/v1/audio/transcriptions"


def die(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(2)


def tc(v):
    parts = [float(p) for p in str(v).replace(",", ".").split(":")]
    s = 0.0
    for p in parts:
        s = s * 60 + p
    return s


def key(name):
    k = read_keys().get(name)
    if not k:
        die(f"{name} is not saved. Run: python3 hecom.py keys  (then verify it)")
    return k


def extract_audio(media, dest, start=None, dur=None, fmt="m4a"):
    if not shutil.which("ffmpeg"):
        die("ffmpeg is missing; run the kit setup first")
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
    if start is not None:
        cmd += ["-ss", f"{start:.3f}"]
    if dur is not None:
        cmd += ["-t", f"{dur:.3f}"]
    cmd += ["-i", str(media), "-vn", "-ac", "1", "-ar", "16000"]
    cmd += (["-c:a", "aac", "-b:a", "64k"] if fmt == "m4a" else ["-c:a", "pcm_s16le"])
    cmd += [str(dest)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        die(f"could not read audio from {media}: {r.stderr[-500:]}")


def http(method, url, headers, body=None, timeout=120):
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and attempt < 5:
                time.sleep(float(e.headers.get("retry-after") or 5 * (attempt + 1)))
                continue
            detail = e.read().decode("utf-8", "replace")[:300]
            raise RuntimeError(f"HTTP {e.code}: {detail}") from None
        except (urllib.error.URLError, OSError):
            if attempt < 5:
                time.sleep(5 * (attempt + 1))
                continue
            raise RuntimeError("network error; check the internet connection") from None


# ---------- AssemblyAI: whole recording, timed ----------

def assemblyai(media, out):
    k = key("ASSEMBLYAI_API_KEY")
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        audio = Path(t) / "audio.m4a"
        print("Extracting audio…", file=sys.stderr)
        extract_audio(media, audio)
        print("Uploading audio to AssemblyAI…", file=sys.stderr)
        up = http("POST", f"{AAI}/upload", {"authorization": k, "content-type": "application/octet-stream"},
                  audio.read_bytes(), timeout=600)
    req = {"audio_url": up["upload_url"], "language_code": "ar", "speaker_labels": True, "punctuate": True,
           "format_text": True}
    try:
        job = http("POST", f"{AAI}/transcript", {"authorization": k, "content-type": "application/json"},
                   json.dumps(req).encode())
    except RuntimeError as e:
        if "speaker" not in str(e).lower():
            die(f"AssemblyAI refused the request: {e}")
        req.pop("speaker_labels")  # not available for this language/model: go on without speakers
        job = http("POST", f"{AAI}/transcript", {"authorization": k, "content-type": "application/json"},
                   json.dumps(req).encode())
    tid = job["id"]
    print(f"Transcribing (job {tid})… long recordings take a few minutes.", file=sys.stderr)
    while True:
        job = http("GET", f"{AAI}/transcript/{tid}", {"authorization": k})
        if job["status"] == "completed":
            break
        if job["status"] == "error":
            die(f"AssemblyAI could not transcribe: {job.get('error')}")
        time.sleep(5)
    sentences = http("GET", f"{AAI}/transcript/{tid}/sentences", {"authorization": k})
    (out / "transcript.assemblyai.json").write_text(json.dumps(job, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "sentences.json").write_text(json.dumps(sentences, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"media": str(media), "transcript": str(out / "transcript.assemblyai.json"),
            "sentences": str(out / "sentences.json"), "n_sentences": len(sentences.get("sentences", [])),
            "speaker_labels": "speaker_labels" in req,
            "duration_s": job.get("audio_duration"),
            "note": "ASR text is a review cue. Final Derja subtitle text comes from the fennec step + your check."}


# ---------- Fennec: chosen ranges, Derja text ----------

def chunks(sentences, a, b, max_len=8.0):
    """Split [a,b] on sentence boundaries into <= max_len chunks (long sentences split on word gaps)."""
    out = []
    for s in sentences:
        s0, s1 = s["start"] / 1000, s["end"] / 1000
        if s1 <= a or s0 >= b:
            continue
        words = [w for w in s.get("words", []) if a <= w["start"] / 1000 < b] or None
        if words and s1 - s0 > max_len:
            cur = [words[0]]
            for w in words[1:]:
                if (w["end"] - cur[0]["start"]) / 1000 > max_len:
                    out.append((cur[0]["start"] / 1000, cur[-1]["end"] / 1000))
                    cur = []
                cur.append(w)
            out.append((cur[0]["start"] / 1000, cur[-1]["end"] / 1000))
        else:
            out.append((max(a, s0), min(b, s1)))
    if not out:  # no sentence file coverage: fixed windows
        t = a
        while t < b:
            out.append((t, min(b, t + 6.0)))
            t += 6.0
    return out


def multipart(fields, file_bytes, filename):
    boundary = uuid.uuid4().hex
    parts = []
    for k, v in fields.items():
        parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode())
    parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{filename}\"\r\n"
                 f"Content-Type: audio/wav\r\n\r\n".encode() + file_bytes + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def fennec(media, sentences_path, a, b, out):
    k = key("PUNICA_API_KEY")
    sents = []
    if sentences_path:
        sents = json.loads(Path(sentences_path).read_text(encoding="utf-8")).get("sentences", [])
    pieces = chunks(sents, a, b)
    rows = []
    with tempfile.TemporaryDirectory() as t:
        for i, (s0, s1) in enumerate(pieces, 1):
            wav = Path(t) / f"c{i}.wav"
            extract_audio(media, wav, start=max(0, s0 - 0.05), dur=(s1 - s0) + 0.1, fmt="wav")
            body, ctype = multipart({"model": "fennec"}, wav.read_bytes(), "chunk.wav")
            try:
                res = http("POST", FENNEC, {"Authorization": f"Bearer {k}", "Content-Type": ctype}, body)
                text = (res.get("text") or "").strip()
            except RuntimeError as e:
                text = None
                print(f"chunk {i}: Fennec failed ({e}); keeping the ASR text for review", file=sys.stderr)
            asr = " ".join(s["text"] for s in sents if s["start"] / 1000 < s1 and s["end"] / 1000 > s0)
            rows.append({"start": round(s0, 3), "end": round(s1, 3), "fennec_text": text, "asr_text": asr})
            print(f"chunk {i}/{len(pieces)} done", file=sys.stderr)
    out.mkdir(parents=True, exist_ok=True)
    dest = out / f"fennec_{a:.1f}-{b:.1f}.json"
    dest.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"file": str(dest), "chunks": len(rows), "failed_chunks": sum(r["fennec_text"] is None for r in rows),
            "note": "Times are source times of each chunk. Word timing inside a chunk is not given by Fennec."}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("assemblyai")
    p.add_argument("media")
    p.add_argument("--out", required=True)
    p = sub.add_parser("fennec")
    p.add_argument("media")
    p.add_argument("--sentences")
    p.add_argument("--from", dest="a", required=True)
    p.add_argument("--to", dest="b", required=True)
    p.add_argument("--out", required=True)
    x = ap.parse_args()
    media = Path(x.media).expanduser().resolve()
    if not media.is_file():
        die(f"media not found: {media}")
    if x.cmd == "assemblyai":
        res = assemblyai(media, Path(x.out).expanduser())
    else:
        a, b = tc(x.a), tc(x.b)
        if b <= a:
            die("--to must be after --from")
        res = fennec(media, x.sentences, a, b, Path(x.out).expanduser())
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
