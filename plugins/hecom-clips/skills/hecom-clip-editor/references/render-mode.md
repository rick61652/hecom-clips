# Render mode

Use render mode only when the source video is on disk here, `python3 scripts/hecom.py check` says
`"render_ready": true`, and the operator asked for rendered files. Every script lives in this
skill's `scripts/` folder. Run them yourself; the user never types commands.

## Workspace layout (created by `hecom.py init`)

```
H-Ecom Clips/
  00_SOURCE/            recordings (never modified, never deleted)
  10_WORK/<job>/        transcript.json, lines.txt, frames, plan JSONs
  20_DELIVER/<job>/     <stem>-master.mp4, <stem>-subtitled.mp4, <stem>.srt, <stem>-sheet.jpg, report
  brand/fonts|logo|music  approved assets only
  settings.json         approved choices; read it before every job and respect "status"
```

`<job>` = `YYYY-MM-DD-<live|course>-<short-name>`, e.g. `2026-12-12-course-pricing`.

## 1. Transcribe

```bash
python3 scripts/transcribe.py "<source>" --out "<ws>/10_WORK/<job>"
python3 scripts/transcript_tool.py "<ws>/10_WORK/<job>/transcript.json" > "<ws>/10_WORK/<job>/lines.txt"
```

This sends the recording's audio to Groq (Whisper large-v3-turbo, Arabic, word timestamps) and
writes `transcript.json`: every word with its time, plus `lines`, the words grouped at pauses.
Read `lines.txt` to find candidates and cite its line numbers. A recording too big for one upload
is sent in parts, cut at pauses, with times put back on the original timeline. If Groq's rate
limit is reached, the script waits and retries by itself.

Whisper's text gives you the moments and exact times. It isn't final subtitle text: it can write
French words in Arabic letters, misspell Derja and has no speaker labels. **You write the
subtitles**: correct the words for each selected range following
`caption-and-review-checklist.md` (Derja in Arabic script, French/English in Latin, exact numbers),
and mark every word you can't confirm `⟦…?⟧` for the operator. `render_clip.py` refuses to burn a
caption that still has a `⟦`. In lives, work out who is speaking from the content, and say so
when it's uncertain. Take caption word timings from the `words` in `transcript.json`, shifted to
final-cut time.

If the batch arrives with its own SRT/VTT, skip the Groq step and run `transcript_tool.py` on that
file instead.

## 2. Look before you crop

Grab frames from each candidate range before deciding on a layout or redactions:

```bash
ffmpeg -ss 00:12:10 -i "<source>" -frames:v 1 -vf scale=960:-1 "<ws>/10_WORK/<job>/f_121000.jpg"
```

Read the frames. Note where Aziz's face, the screen and any private data sit, as fractions of the
frame (0–1).

## 3. Write the plan JSON (one per clip) in `10_WORK/<job>/`

```json
{
  "clip_id": "hecom-course-pricing-01",
  "version": 1,
  "source": "/abs/path/00_SOURCE/chapter-pricing.mp4",
  "source_type": "course",
  "segments": [
    {"in": "00:12:03.400", "out": "00:12:21.900", "layout": {"mode": "crop", "region": {"x": 0.30, "y": 0, "w": 0.32, "h": 1}}},
    {"in": "00:12:31.200", "out": "00:12:47.000", "layout": {"mode": "fit"},
     "redact": [{"x": 0.62, "y": 0.08, "w": 0.30, "h": 0.07, "from": "00:12:31.2", "to": "00:12:40.0"}]},
    {"in": "00:12:47.000", "out": "00:12:58.000", "layout": {"mode": "split",
      "top": {"x": 0.0, "y": 0.0, "w": 0.66, "h": 0.66}, "bottom": {"x": 0.68, "y": 0.6, "w": 0.32, "h": 0.4}}}
  ],
  "captions": [
    {"start": 0.10, "end": 2.60, "text": "كيفاش تسعّر البرودوي متاعك بالصحيح", "keyword": "بالصحيح"},
    {"start": 2.60, "end": 5.00, "text": "كان تبيع ب 49 دينار و التوصيل عليك", "keyword": "49 دينار"}
  ],
  "cards": [{"start": 0.0, "end": 2.5, "text": "سؤال: علاش نزيد في الكوموندات و نخسر؟"}],
  "label": null,
  "audio": {"loudness": -14},
  "style": {}
}
```

- **segments** are in *source* time, in final order. Internal cuts are just consecutive segments.
- **layout** per segment:
  - `crop`: fill 9:16 from a region. Omit `region` for a centred full-height crop. A smaller
    region is a punch-in.
  - `fit`: the whole frame, or `region`, fitted over a blurred copy of itself. Use it for a
    screen that must stay complete.
  - `split`: `top` and `bottom` regions stacked, each 1080×960. Use it for a screen plus Aziz's
    face cam.
- **redact**: a source-frame rectangle, filled solid, applied *before* the crop so it holds for
  every layout. `from`/`to` are source times; leave them out to cover the whole segment. Moving
  content needs one rectangle per position and time range.
- **captions**: in *final-cut* seconds. `keyword` must be words from `text`, used at most once per
  caption and not on every caption. Add `"words": [{"w": "…", "start": s}, …]` for exact word
  timing. Otherwise the reveal is spread by word length.
- **cards**: editorial on-screen text, such as a question card. List each one as "editorial text"
  in the plan.
- **label**: `"من الكورس"` or `"من اللايف"` shows a small label for the first 3 s. Leave it
  `null` unless the operator turned labels on (`settings.json`).
- **style**: overrides of the defaults in `render_clip.py`, for example `"reveal": "static"` for
  the plain fallback, or an approved font and colours.

## 4. Check, then render

```bash
python3 scripts/render_clip.py "<plan>.json" --out "<ws>/20_DELIVER/<job>" --check
python3 scripts/render_clip.py "<plan>.json" --out "<ws>/20_DELIVER/<job>" --fontsdir "<ws>/brand/fonts"
```

`--check` validates the ranges against the real source duration, captions against the cut length,
keywords against the text, and blocks unconfirmed `⟦…?⟧` words. Rendering never overwrites an
existing version, so bump `version` for a re-render.

## 5. Look at what you rendered (this is required)

1. Open `<stem>-sheet.jpg`, 2 frames per second, timestamped. Check:
   - Arabic is joined and reads right to left;
   - mixed Latin words and numbers are in spoken order;
   - captions sit inside the safe area and off the face where possible;
   - redactions cover the private data on **every** frame where it appears;
   - figures stay readable.
2. Pull 2–3 full-size frames wherever the sheet is too small to judge.
3. Check the opening and ending audio:
   `ffmpeg -ss 0 -t 3 -i <stem>-master.mp4 -f null -` should be error-free, and the first and
   last spoken words must match the plan.
4. Report each file as **rendered + reviewed** or **rendered, not reviewed**, and list what you
   checked.

## Known limits

- Face tracking is not automatic. Crops are static per segment, so split a segment where Aziz
  moves.
- Graphic inserts (phone mock-ups, icon chips, round face bubble) are operator-built. Describe them
  in the edit notes.
- Music beds are only mixed when one is approved. The script outputs voice-only.
