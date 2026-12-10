#!/usr/bin/env python3
"""Normalise a transcript into numbered, citable lines.

Reads: SRT, VTT, the kit's transcript.json (Groq Whisper), other Whisper JSON, or plain text (no timing).
Prints one line per cue/sentence:
  timed:    L0042 [00:12:03.400 → 00:12:06.100] (A) text
  untimed:  P04.L2 text          (paragraph 4, line 2; timing pending)

Usage:
  python3 transcript_tool.py <file> [--range L40-L55 | --range P4.L2-P5.L1] [--find TEXT] [--json]
"""
import argparse
import json
import re
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):  # Windows defaults to a legacy code page; Arabic would crash
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

TIME = re.compile(r"(\d+):(\d{2}):(\d{2})[.,](\d{1,3})|(\d{1,2}):(\d{2})[.,](\d{1,3})")


def secs(m):
    if m.group(1) is not None:
        h, mi, s, ms = m.group(1), m.group(2), m.group(3), m.group(4)
    else:
        h, mi, s, ms = "0", m.group(5), m.group(6), m.group(7)
    return int(h) * 3600 + int(mi) * 60 + int(s) + int(ms.ljust(3, "0")) / 1000


def fmt(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"


def parse_cues(text):
    out = []
    for block in re.split(r"\n\s*\n", text.replace("\r", "")):
        lines = [l for l in block.strip().split("\n") if l.strip()]
        for i, l in enumerate(lines):
            if "-->" in l:
                ts = list(TIME.finditer(l))
                if len(ts) >= 2:
                    body = " ".join(lines[i + 1:])
                    body = re.sub(r"<[^>]+>", "", body).strip()
                    spk = None
                    # only Latin speaker tags ("A:", "SPEAKER 1:", "[Speaker B]:"); an Arabic word
                    # followed by a colon ("مثلاً:") is dialogue, not a speaker
                    m = re.match(r"^\[?((?:SPEAKER|Speaker)\s*\w+|[A-Z])\]?:\s+(.*)$", body)
                    if m:
                        spk, body = m.group(1), m.group(2)
                    if body:
                        out.append({"start": secs(ts[0]), "end": secs(ts[1]), "speaker": spk, "text": body})
                break
    return out


def parse_json(data):
    if data.get("lines"):  # the kit's transcript.json (transcribe.py): seconds
        return [{"start": float(s["start"]), "end": float(s["end"]), "speaker": None,
                 "text": s["text"].strip()} for s in data["lines"] if s.get("text", "").strip()]
    if data.get("segments"):  # Whisper verbose_json: seconds
        return [{"start": float(s["start"]), "end": float(s["end"]), "speaker": s.get("speaker"),
                 "text": s["text"].strip()} for s in data["segments"] if s.get("text", "").strip()]
    # AssemblyAI exports (milliseconds)
    items = data.get("sentences") or data.get("utterances") or data.get("paragraphs")
    if items:
        return [{"start": s["start"] / 1000, "end": s["end"] / 1000, "speaker": s.get("speaker"),
                 "text": s["text"].strip()} for s in items]
    words = data.get("words") or []
    out, cur = [], []
    for w in words:
        cur.append(w)
        end_punct = w["text"].endswith((".", "?", "!", "؟"))
        if end_punct or len(cur) >= 18:
            out.append({"start": cur[0]["start"] / 1000, "end": cur[-1]["end"] / 1000,
                        "speaker": cur[0].get("speaker"), "text": " ".join(x["text"] for x in cur)})
            cur = []
    if cur:
        out.append({"start": cur[0]["start"] / 1000, "end": cur[-1]["end"] / 1000,
                    "speaker": cur[0].get("speaker"), "text": " ".join(x["text"] for x in cur)})
    return out


def load(path):
    p = Path(path)
    raw = p.read_text(encoding="utf-8-sig")
    if p.suffix.lower() == ".json":
        return "timed", parse_json(json.loads(raw))
    if p.suffix.lower() in (".srt", ".vtt") or "-->" in raw[:2000]:
        return "timed", parse_cues(raw)
    paras = [x.strip() for x in re.split(r"\n\s*\n", raw.replace("\r", "")) if x.strip()]
    rows = []
    for pi, para in enumerate(paras, 1):
        for li, line in enumerate([l.strip() for l in para.split("\n") if l.strip()], 1):
            rows.append({"ref": f"P{pi:02d}.L{li}", "text": line})
    return "untimed", rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--range", help="L40-L55 (timed) or P04.L2-P05.L1 (untimed)")
    ap.add_argument("--find", help="only lines containing this text (case-insensitive)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    kind, rows = load(a.file)
    if kind == "timed":
        for i, r in enumerate(rows, 1):
            r["ref"] = f"L{i:04d}"
    if a.range:
        lo, hi = [x.strip().upper() for x in a.range.split("-", 1)]
        refs = [r["ref"].upper() for r in rows]
        norm = lambda x: (f"L{int(x[1:]):04d}" if re.fullmatch(r"L\d+", x) else
                          re.sub(r"P(\d+)", lambda m: f"P{int(m.group(1)):02d}", x))
        try:
            i, j = refs.index(norm(lo)), refs.index(norm(hi))
        except ValueError:
            sys.exit(f"range {a.range} not found (refs run {rows[0]['ref']}…{rows[-1]['ref']})")
        rows = rows[i:j + 1]
    if a.find:
        rows = [r for r in rows if a.find.lower() in r["text"].lower()]
    if a.json:
        print(json.dumps({"timing": kind, "rows": rows}, ensure_ascii=False, indent=2))
        return
    if kind == "untimed":
        print("# timing: NONE. Cite paragraph/line refs; do not invent timecodes.")
        for r in rows:
            print(f"{r['ref']} {r['text']}")
        return
    for r in rows:
        spk = f" ({r['speaker']})" if r.get("speaker") else ""
        print(f"{r['ref']} [{fmt(r['start'])} → {fmt(r['end'])}]{spk} {r['text']}")
    if a.range and rows:
        print(f"# span {fmt(rows[0]['start'])} → {fmt(rows[-1]['end'])} "
              f"({rows[-1]['end'] - rows[0]['start']:.1f}s, transcript timing)")


if __name__ == "__main__":
    main()
