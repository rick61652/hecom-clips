#!/usr/bin/env python3
"""Render one H-Ecom clip from a plan JSON (see references/render-mode.md).

Outputs (never overwrites an existing version, never touches the source):
  <stem>-master.mp4     clean 1080x1920 master, no burned text (watermark-free, for cross-posting)
  <stem>-subtitled.mp4  public version with burned Derja subtitles (+ optional label / cards)
  <stem>.srt            UTF-8 subtitles timed to the final cut
  <stem>.ass            the styled subtitle file that was burned
  <stem>-sheet.jpg      contact sheet of the subtitled version (2 frames/s) to review by eye
  <stem>-render.json    what was rendered, durations, loudness, and what still needs a human look

Usage:
  python3 render_clip.py plan.json --out <dir> [--check] [--force]
"""
import argparse
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hecom  # noqa: E402,F401  (UTF-8 output and ffmpeg lookup on Windows)

W, H = 1080, 1920
RLM = "‏"
ARABIC = re.compile(r"[؀-ۿݐ-ݿࢠ-ࣿﭐ-﷿ﹰ-﻿]")

DEFAULT_STYLE = {
    "font": "IBM Plex Sans Arabic SemiBold",
    "keyword_font": "IBM Plex Sans Arabic",
    "keyword_bold": True,
    "size": 62,
    "keyword_scale": 1.7,
    "text_color": "#FFFFFF",
    "keyword_color": "#387FF6",
    "outline_color": "#0A0F2E",
    "outline": 4,
    "shadow": 2,
    "ghost_alpha": 0.30,       # opacity of not-yet-spoken words
    "center_y": 0.62,          # vertical centre of the caption block, as a share of frame height
    "label_bg": "#0B249D",
    "label_text": "#FCFEFF",
    "side_margin": 90,
    "reveal": "ghost",         # ghost | build | static
}


# ---------- small helpers ----------

def die(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(2)


def tc(value):
    """'HH:MM:SS.mmm' / 'MM:SS.mmm' / seconds -> float seconds."""
    if isinstance(value, (int, float)):
        return float(value)
    parts = str(value).strip().replace(",", ".").split(":")
    try:
        parts = [float(p) for p in parts]
    except ValueError:
        die(f"bad timecode: {value!r}")
    secs = 0.0
    for p in parts:
        secs = secs * 60 + p
    return secs


def fmt_tc(secs):
    ms = int(round(secs * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"


def run(cmd, capture=False, cwd=None, must=True):
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=cwd)
    if res.returncode != 0 and not must:
        return None
    if res.returncode != 0:
        tail = (res.stderr or "")[-3000:]
        die(f"command failed: {' '.join(cmd[:6])} ...\n{tail}")
    return res.stdout if capture else res.stderr


def probe(path):
    out = run(["ffprobe", "-v", "error", "-show_entries",
               "format=duration:stream=codec_type,width,height,r_frame_rate",
               "-of", "json", str(path)], capture=True)
    data = json.loads(out)
    v = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    a = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None)
    if not v:
        die(f"no video stream in {path}")
    num, den = (v.get("r_frame_rate") or "30/1").split("/")
    fps = float(num) / float(den or 1)
    if not (10 <= fps <= 120):
        fps = 30.0
    return {"duration": float(data["format"]["duration"]), "width": int(v["width"]),
            "height": int(v["height"]), "fps": round(fps, 3), "has_audio": a is not None}


def ass_color(hex_color, alpha=1.0):
    h = hex_color.lstrip("#")
    r, g, b = h[0:2], h[2:4], h[4:6]
    a = int(round((1 - alpha) * 255))
    return f"&H{a:02X}{b}{g}{r}".upper()


def ass_alpha(opacity):
    return f"&H{int(round((1 - opacity) * 255)):02X}&"


def ass_time(secs):
    cs = int(round(max(0, secs) * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def srt_time(secs):
    return fmt_tc(secs).replace(".", ",")


def esc(text):
    return text.replace("\\", "∖").replace("{", "(").replace("}", ")").replace("\n", " ")


def rtl(text):
    return (RLM + text) if ARABIC.search(text) else text


# ---------- plan validation ----------

def load_plan(path):
    plan = json.loads(Path(path).read_text(encoding="utf-8"))
    for key in ("clip_id", "source", "segments"):
        if key not in plan:
            die(f"plan is missing '{key}'")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", plan["clip_id"]):
        die("clip_id must be lowercase-with-hyphens, e.g. hecom-course-pricing-01")
    plan.setdefault("version", 1)
    plan.setdefault("captions", [])
    plan.setdefault("cards", [])
    plan["style"] = {**DEFAULT_STYLE, **plan.get("style", {})}
    return plan


def check_plan(plan, info):
    problems, notes = [], []
    final = 0.0
    for i, seg in enumerate(plan["segments"], 1):
        a, b = tc(seg["in"]), tc(seg["out"])
        if b <= a:
            problems.append(f"segment {i}: out ({seg['out']}) is not after in ({seg['in']})")
        if a < 0 or b > info["duration"] + 0.05:
            problems.append(f"segment {i}: {seg['in']}–{seg['out']} is outside the source "
                            f"(0–{fmt_tc(info['duration'])})")
        for r in seg.get("redact", []):
            for k in ("x", "y", "w", "h"):
                if not 0 <= float(r.get(k, -1)) <= 1:
                    problems.append(f"segment {i}: redact.{k} must be a 0–1 fraction of the source frame")
        final += max(0.0, b - a)
    for j, c in enumerate(plan["captions"], 1):
        s, e = float(c["start"]), float(c["end"])
        if e <= s:
            problems.append(f"caption {j}: end is not after start")
        if e > final + 0.05:
            problems.append(f"caption {j}: ends at {e:.2f}s but the cut is {final:.2f}s long")
        kw = c.get("keyword")
        if kw and kw not in c["text"]:
            problems.append(f"caption {j}: keyword {kw!r} is not in its text (keywords must be words actually said)")
        if "⟦" in c["text"]:
            problems.append(f"caption {j}: still contains an unconfirmed word ⟦…?⟧; confirm it before burning")
        if len(c["text"]) > 70:
            notes.append(f"caption {j}: {len(c['text'])} characters; consider splitting into two captions")
    for j, c in enumerate(plan["cards"], 1):
        if float(c["end"]) > final + 0.05:
            problems.append(f"card {j}: ends after the cut")
    if final > 90:
        notes.append(f"cut is {final:.1f}s, over the 90s ceiling; confirm this is intended")
    if final < 15:
        notes.append(f"cut is {final:.1f}s, under the 15s floor; confirm it stands alone")
    return problems, notes, final


# ---------- video graph ----------

def region_px(region, info, aspect):
    """Fraction rect -> even pixel rect; if region is None use a centred full-height crop at aspect."""
    sw, sh = info["width"], info["height"]
    if region is None:
        h = sh
        w = min(sw, h * aspect)
        x, y = (sw - w) / 2, 0
    else:
        x, y = region["x"] * sw, region["y"] * sh
        w, h = region["w"] * sw, region["h"] * sh
    ev = lambda v: max(2, int(v) // 2 * 2)
    return ev(w), ev(h), ev(x) if x >= 2 else 0, ev(y) if y >= 2 else 0


def fill(label_in, label_out, w, h):
    return (f"[{label_in}]scale={w}:{h}:force_original_aspect_ratio=increase,"
            f"crop={w}:{h},setsar=1[{label_out}]")


def segment_graph(idx, seg, info, fps):
    """Filter chain for one segment input -> [v{idx}] [a{idx}] at 1080x1920."""
    lines = []
    src = f"{idx}:v"
    seg_in = tc(seg["in"])
    # Redactions are drawn on the SOURCE frame (before any crop) so they hold for every layout.
    redacts = seg.get("redact", [])
    if redacts:
        chain = []
        for r in redacts:
            x, y, w, h = (int(r["x"] * info["width"]), int(r["y"] * info["height"]),
                          int(math.ceil(r["w"] * info["width"])), int(math.ceil(r["h"] * info["height"])))
            if "from" in r or "to" in r:
                a = tc(r.get("from", seg["in"])) - seg_in
                b = tc(r.get("to", seg["out"])) - seg_in
                en = f":enable='between(t,{max(0, a):.3f},{b:.3f})'"
            else:
                en = ""
            chain.append(f"drawbox=x={x}:y={y}:w={w}:h={h}:color=0x0B1020@1:t=fill{en}")
        lines.append(f"[{src}]{','.join(chain)}[r{idx}]")
        src = f"r{idx}"
    lay = seg.get("layout", {"mode": "crop"})
    mode = lay.get("mode", "crop")
    if mode == "crop":
        w, h, x, y = region_px(lay.get("region"), info, W / H)
        lines.append(f"[{src}]crop={w}:{h}:{x}:{y}[c{idx}]")
        lines.append(fill(f"c{idx}", f"l{idx}", W, H))
    elif mode == "fit":
        w, h, x, y = region_px(lay.get("region") or {"x": 0, "y": 0, "w": 1, "h": 1}, info, W / H)
        lines.append(f"[{src}]crop={w}:{h}:{x}:{y},split[f{idx}a][f{idx}b]")
        lines.append(f"[f{idx}a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                     f"boxblur=40:2,eq=brightness=-0.18[bg{idx}]")
        lines.append(f"[f{idx}b]scale={W}:{H}:force_original_aspect_ratio=decrease,setsar=1[fg{idx}]")
        lines.append(f"[bg{idx}][fg{idx}]overlay=(W-w)/2:(H-h)/2,setsar=1[l{idx}]")
    elif mode == "split":
        top, bottom = lay.get("top"), lay.get("bottom")
        if not top or not bottom:
            die("split layout needs 'top' and 'bottom' regions")
        tw, th, tx, ty = region_px(top, info, W / (H / 2))
        bw, bh, bx, by = region_px(bottom, info, W / (H / 2))
        lines.append(f"[{src}]split[s{idx}a][s{idx}b]")
        lines.append(f"[s{idx}a]crop={tw}:{th}:{tx}:{ty}[t{idx}]")
        lines.append(fill(f"t{idx}", f"tt{idx}", W, H // 2))
        lines.append(f"[s{idx}b]crop={bw}:{bh}:{bx}:{by}[b{idx}]")
        lines.append(fill(f"b{idx}", f"bb{idx}", W, H // 2))
        lines.append(f"[tt{idx}][bb{idx}]vstack,setsar=1[l{idx}]")
    else:
        die(f"unknown layout mode {mode!r} (use crop, fit or split)")
    dur = tc(seg["out"]) - seg_in
    lines.append(f"[l{idx}]fps={fps},format=yuv420p,setpts=PTS-STARTPTS[v{idx}]")
    fade = min(0.012, dur / 4)
    if info["has_audio"]:
        lines.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS,"
                     f"afade=t=in:d={fade:.3f},afade=t=out:st={dur - fade:.3f}:d={fade:.3f}[a{idx}]")
    else:
        lines.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{dur:.3f}[a{idx}]")
    return lines


# ---------- subtitles ----------

def word_times(caption):
    """Per-word (word, start) list; uses caption['words'] when given, else spreads by length."""
    if caption.get("words"):
        return [(w["w"], float(w["start"])) for w in caption["words"]]
    words = caption["text"].split()
    s, e = float(caption["start"]), float(caption["end"])
    span = max(0.2, (e - s) * 0.85)  # finish revealing a little before the caption ends
    total = sum(len(w) + 2 for w in words) or 1
    out, t = [], s
    for w in words:
        out.append((w, t))
        t += span * (len(w) + 2) / total
    return out


PARTICLES = {"الـ", "ال", "لل", "للـ", "بالـ", "و", "ب", "ل", "في", "من", "على", "le", "la", "les", "de", "du", "des", "un", "une"}


def split_keyword(text, kw):
    """Split a caption into (before, keyword, after) rows. A short particle right before the
    keyword ('الـ', 'ب', 'les' …) moves onto the keyword row so it isn't stranded alone at the end
    of the line above ('شوف الـ' / 'taux de retour' → 'شوف' / 'الـ taux de retour')."""
    if not kw:
        return text, "", "", ""
    i = text.find(kw)
    pre, post = text[:i].strip(), text[i + len(kw):].strip()
    words, lead = pre.split(), []
    while words and (words[-1] in PARTICLES or words[-1].endswith("ـ")):
        lead.insert(0, words.pop())
    return " ".join(words), " ".join(lead), kw, post


def build_ass(plan):
    st = plan["style"]
    size = int(st["size"])
    ksize = int(round(size * float(st["keyword_scale"])))
    outline_c = ass_color(st["outline_color"], 0.85)
    shadow_c = ass_color("#000000", 0.45)
    m = int(st["side_margin"])
    head = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}",
        "WrapStyle: 0", "ScaledBorderAndShadow: yes", "YCbCr Matrix: TV.709", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding",
        # Encoding -1 = libass per-line base-direction detection: without it, Arabic lines that mix
        # Latin words or numbers are laid out left-to-right (verified on libass 0.17).
        f"Style: Phrase,{st['font']},{size},{ass_color(st['text_color'])},&H000000FF,{outline_c},{shadow_c},"
        f"0,0,0,0,100,100,0,0,1,{st['outline']},{st['shadow']},5,{m},{m},0,-1",
        f"Style: Keyword,{st['keyword_font']},{ksize},{ass_color(st['keyword_color'])},&H000000FF,{outline_c},"
        f"{shadow_c},{-1 if st['keyword_bold'] else 0},0,0,0,100,100,0,0,1,{st['outline']},{st['shadow']},5,{m},{m},0,-1",
        f"Style: Label,{st['font']},40,{ass_color(st['label_text'])},&H000000FF,{ass_color(st['label_bg'])},"
        f"&H00000000,0,0,0,0,100,100,0,0,3,14,0,8,{m},{m},0,-1",
        f"Style: Card,{st['font']},54,{ass_color(st['label_text'])},&H000000FF,{ass_color(st['label_bg'], 0.92)},"
        f"&H00000000,0,0,0,0,100,100,0,0,3,22,0,8,{m},{m},0,-1",
        "", "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    ev = []
    cy = int(H * float(st["center_y"]))
    ghost = ass_alpha(float(st["ghost_alpha"]))
    gap = int(size * 0.35)

    def line_y(n_phrase_before, has_kw, n_phrase_after):
        """Centre y for each row of a stacked caption block."""
        rows = ([size] * n_phrase_before) + ([ksize] if has_kw else []) + ([size] * n_phrase_after)
        total = sum(rows) + gap * (len(rows) - 1)
        y = cy - total / 2
        out = []
        for r in rows:
            out.append(int(y + r / 2))
            y += r + gap
        return out

    for c in plan["captions"]:
        s, e = float(c["start"]), float(c["end"])
        pre, lead, kw_only, post = split_keyword(c["text"], c.get("keyword"))
        kw = f"{lead} {kw_only}".strip() if kw_only else ""
        times = word_times(c)
        pre_n = len(pre.split())
        ys = line_y(1 if pre else 0, bool(kw), 1 if post else 0)
        row_idx = 0
        word_cursor = 0
        kw_start = times[pre_n][1] if kw and pre_n < len(times) else s
        for kind, text in (("Phrase", pre), ("Keyword", kw), ("Phrase", post)):
            if not text:
                word_cursor += 0
                continue
            y = ys[row_idx]
            row_idx += 1
            words = text.split()
            wt = [t for (_, t) in times[word_cursor:word_cursor + len(words)]]
            while len(wt) < len(words):
                wt.append(s)
            word_cursor += len(words)
            pos = f"\\an5\\pos({W // 2},{y})"
            if kind == "Keyword":
                pop = f"\\fscx85\\fscy85\\t({0},{120},\\fscx100\\fscy100)"
                ks = max(s, kw_start)
                # a leading particle sits on the keyword row in the phrase look (size, colour, weight)
                body = esc(rtl(text))
                if lead:
                    body = (f"{{\\fn{st['font']}\\fs{size}\\b0\\1c{ass_color(st['text_color'])}}}"
                            f"{esc(rtl(lead))} {{\\fn{st['keyword_font']}\\fs{ksize}\\b{1 if st['keyword_bold'] else 0}"
                            f"\\1c{ass_color(st['keyword_color'])}}}{esc(kw_only)}")
                if st["reveal"] != "static" and ks > s:
                    ev.append(f"Dialogue: 1,{ass_time(s)},{ass_time(ks)},Keyword,,0,0,0,,"
                              f"{{{pos}\\alpha{ghost}}}{body}")
                ev.append(f"Dialogue: 1,{ass_time(ks)},{ass_time(e)},Keyword,,0,0,0,,"
                          f"{{{pos}{pop}}}{body}")
                continue
            mode = st["reveal"]
            if mode == "static":
                ev.append(f"Dialogue: 0,{ass_time(s)},{ass_time(e)},Phrase,,0,0,0,,{{{pos}}}{esc(rtl(text))}")
                continue
            first = max(s, wt[0])
            if mode == "ghost" and first > s + 0.01:
                # the whole row waits, ghosted, until its first word is spoken
                ev.append(f"Dialogue: 0,{ass_time(s)},{ass_time(first)},Phrase,,0,0,0,,"
                          f"{{{pos}\\alpha{ghost}}}{esc(rtl(text))}")
            # one event per reveal state; inline alpha tags ghost the words not yet spoken
            for k in range(len(words)):
                a = first if k == 0 else max(s, wt[k])
                b = e if k == len(words) - 1 else max(a + 0.01, wt[k + 1])
                if mode == "build":
                    body = esc(rtl(" ".join(words[:k + 1])))
                else:
                    shown = " ".join(words[:k + 1])
                    rest = " ".join(words[k + 1:])
                    body = esc(rtl(shown)) + (f"{{\\alpha{ghost}}} {esc(rest)}" if rest else "")
                ev.append(f"Dialogue: 0,{ass_time(a)},{ass_time(b)},Phrase,,0,0,0,,{{{pos}}}{body}")
    if plan.get("label"):
        end = float(plan.get("label_until", 3.0))
        ev.append(f"Dialogue: 2,{ass_time(0)},{ass_time(end)},Label,,0,0,0,,"
                  f"{{\\an8\\pos({W // 2},250)\\fad(150,250)}}{esc(rtl(plan['label']))}")
    for c in plan["cards"]:
        ev.append(f"Dialogue: 2,{ass_time(float(c['start']))},{ass_time(float(c['end']))},Card,,0,0,0,,"
                  f"{{\\an8\\pos({W // 2},340)\\fad(120,180)}}{esc(rtl(c['text']))}")
    return "\n".join(head + ev) + "\n"


def build_srt(plan):
    out = []
    for i, c in enumerate(plan["captions"], 1):
        out += [str(i), f"{srt_time(float(c['start']))} --> {srt_time(float(c['end']))}", rtl(c["text"]), ""]
    return "\n".join(out)


# ---------- main ----------

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan")
    ap.add_argument("--out", required=True, help="output folder (e.g. <workspace>/20_DELIVER/<job>)")
    ap.add_argument("--check", action="store_true", help="validate the plan against the source and stop")
    ap.add_argument("--force", action="store_true", help="allow replacing files of the SAME version")
    ap.add_argument("--fontsdir", help="extra folder of fonts (e.g. <workspace>/brand/fonts)")
    a = ap.parse_args()

    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            die(f"{tool} not found; stay in plan mode or run the kit setup")
    plan = load_plan(a.plan)
    src = Path(plan["source"]).expanduser().resolve()
    if not src.is_file():
        die(f"source not found: {src}")
    info = probe(src)
    problems, notes, final = check_plan(plan, info)
    stem = f"{plan['clip_id']}-v{int(plan['version']):02d}"
    out = Path(a.out).expanduser().resolve()
    report = {"clip_id": plan["clip_id"], "stem": stem, "source": str(src), "source_info": info,
              "source_ranges": [[seg["in"], seg["out"]] for seg in plan["segments"]],
              "source_span": fmt_tc(sum(tc(s["out"]) - tc(s["in"]) for s in plan["segments"])),
              "intended_duration_s": round(final, 3), "problems": problems, "notes": notes}
    if a.check or problems:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        sys.exit(1 if problems else 0)

    out.mkdir(parents=True, exist_ok=True)
    files = {k: out / f"{stem}{suffix}" for k, suffix in (
        ("master", "-master.mp4"), ("public", "-subtitled.mp4"), ("srt", ".srt"),
        ("ass", ".ass"), ("sheet", "-sheet.jpg"), ("report", "-render.json"))}
    if any(p.resolve() == src for p in files.values()):
        die("an output path equals the source; choose another --out")
    existing = [p.name for p in files.values() if p.exists()]
    if existing and not a.force:
        die(f"version {plan['version']} already exists ({', '.join(existing)}). "
            f"Bump 'version' in the plan for a re-render instead of overwriting.")

    fps = info["fps"]
    with tempfile.TemporaryDirectory() as tmpd:
        tmp = Path(tmpd)
        # 1) cut + layout + concat -> raw master
        cmd = ["ffmpeg", "-hide_banner", "-y"]
        for seg in plan["segments"]:
            a_in, b_out = tc(seg["in"]), tc(seg["out"])
            cmd += ["-ss", f"{a_in:.3f}", "-t", f"{b_out - a_in:.3f}", "-i", str(src)]
        graph = []
        for i, seg in enumerate(plan["segments"]):
            graph += segment_graph(i, seg, info, fps)
        n = len(plan["segments"])
        graph.append("".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[vout][aout]")
        raw = tmp / "raw.mp4"
        cmd += ["-filter_complex", ";".join(graph), "-map", "[vout]", "-map", "[aout]",
                "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
                "-c:a", "pcm_s16le", "-f", "mov", str(raw.with_suffix(".mov"))]
        run(cmd)
        raw = raw.with_suffix(".mov")
        # 2) two-pass loudness on the voice track (no pumping: linear mode)
        target = plan.get("audio", {}).get("loudness", -14)
        meas = run(["ffmpeg", "-hide_banner", "-i", str(raw), "-vn", "-af",
                    f"loudnorm=I={target}:TP=-1:LRA=11:print_format=json", "-f", "null", "-"])
        m = json.loads(meas[meas.rfind("{"):meas.rfind("}") + 1])
        ln = (f"loudnorm=I={target}:TP=-1:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
              f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:"
              f"linear=true")
        run(["ffmpeg", "-hide_banner", "-y", "-i", str(raw), "-c:v", "copy", "-af", f"{ln},aresample=48000",
             "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(files["master"])])
        # 3) subtitles
        files["ass"].write_text(build_ass(plan), encoding="utf-8")
        files["srt"].write_text(build_srt(plan), encoding="utf-8")
        # ffmpeg's filter syntax trips on drive letters (C:) and quotes in paths, so run from the
        # subtitle file's folder and pass plain relative names. Fonts are copied next to it.
        sub_dir = files["ass"].parent
        sub = f"subtitles={files['ass'].name}"
        if a.fontsdir:
            fdir = sub_dir / ".fonts-tmp"
            fdir.mkdir(exist_ok=True)
            for f in Path(a.fontsdir).expanduser().resolve().glob("*.[ot]tf"):
                shutil.copy2(f, fdir / f.name)
            sub += f":fontsdir={fdir.name}"
        try:
            run(["ffmpeg", "-hide_banner", "-y", "-i", str(files["master"].resolve()), "-vf", sub,
                 "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                 "-c:a", "copy", "-movflags", "+faststart", str(files["public"].resolve())], cwd=sub_dir)
        finally:
            shutil.rmtree(sub_dir / ".fonts-tmp", ignore_errors=True)
        # 4) contact sheet for eyes-on review (2 frames/s, timestamped)
        frames = max(1, math.ceil(final * 2))
        cols = 8
        rows = math.ceil(frames / cols)
        sheet = ["ffmpeg", "-hide_banner", "-y", "-i", str(files["public"]), "-frames:v", "1", "-vf"]
        stamped = (f"fps=2,scale=216:384,drawtext=text='%{{pts\\:hms}}':x=4:y=4:fontsize=16:fontcolor=yellow:"
                   f"box=1:boxcolor=black@0.6,tile={cols}x{rows}")
        # timestamps need a system font; some Windows ffmpeg builds have none configured
        if run(sheet + [stamped, str(files["sheet"])], must=False) is None:
            run(sheet + [f"fps=2,scale=216:384,tile={cols}x{rows}", str(files["sheet"])])

    out_info = {k: probe(files[k]) for k in ("master", "public")}
    report.update({
        "files": {k: str(v) for k, v in files.items()},
        "rendered": {k: {"duration": round(v["duration"], 3), "size": f"{v['width']}x{v['height']}",
                         "fps": v["fps"]} for k, v in out_info.items()},
        "loudness_target_lufs": target, "loudness_measured_before": m.get("input_i"),
        "review_status": "rendered, not reviewed: open the contact sheet and play the opening and ending "
                         "before calling this ready",
    })
    files["report"].write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
