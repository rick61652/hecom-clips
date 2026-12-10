---
name: hecom-clip-editor
description: Selects and cuts short-form vertical clips from H-Ecom (Aziz Khrissi's Tunisian e-commerce training brand) live sessions and course chapters. It returns a ranked list of clip candidates with timestamped cuts, corrected Tunisian Derja subtitles and clear edit instructions, and renders the clips when the source media and ffmpeg are available. Use it whenever the request involves H-Ecom, HEC, Aziz or Aziz Khrissi together with clips, reels, shorts, TikToks, cutting, live-session clips, course excerpts, subtitles or captions in Tunisian Derja, or any short-form edit, even if the user doesn't name the skill. Do not use it for other clients' or brands' editing, or for generic video editing unrelated to H-Ecom.
compatibility: Plan mode needs nothing extra. Render mode needs python3, ffmpeg/ffprobe built with libass, and an Arabic-capable font (IBM Plex Sans Arabic by default).
---

# H-Ecom clip editor

This skill turns existing H-Ecom footage (recorded course chapters and live Q&A sessions) into
short vertical lessons. A seller should be able to watch one in under a minute and leave with a
decision. The skill never films, voices or invents anything. Its input is footage that already
exists, plus whatever the operator (the editing team) supplies with the batch.

## Load these references

| File | When |
|---|---|
| `references/hecom-editorial-rules.md` | Always. Covers who Aziz is, the audience, topics, clip rules, privacy, CTAs and publishing. |
| `references/caption-and-review-checklist.md` | Always. Covers subtitle rules for Derja/French/English, number checks and readiness labels. |
| `references/approved-editing-reference.md` | Whenever you set captions, layout, pacing or transitions. |
| `templates/clip-plan.md` | Before writing the output. It gives the exact per-clip fields and a worked example. |
| `references/onboarding.md` | The first time the kit runs on a computer (setup interview). |
| `references/render-mode.md` | When transcribing with the kit, and in render mode. Covers the workspace, transcription, the plan JSON, the scripts and the output files. |

## First use on a computer

If `python3 scripts/hecom.py status` works here, and it shows no workspace or unfinished
onboarding steps, run the guided setup in `references/onboarding.md` before the first job. You
don't need it for a transcript-only plan in a chat with no files. The workspace path in `status`
is where sources (`00_SOURCE`), working files (`10_WORK/<job>`) and deliveries (`20_DELIVER/<job>`)
go. Read its `settings.json` first: items marked "approved" override the proposed defaults below.

## Step 0: Pick the mode and say which one you're in

- **Plan mode** (default). Return the ranked candidates, cut ranges, subtitle text and edit notes.
  Use it whenever the footage itself can't be opened and inspected here, for example when only a
  transcript was supplied or the chat can't read video.
- **Render mode**. Use it only if all of these hold:
  1. The source video file is actually on disk here.
  2. `python3 scripts/hecom.py check` reports `"render_ready": true`.
  3. The operator asked for rendered files.

  Otherwise stay in plan mode and list what rendering would still need.

Never describe visuals, audio quality or exact timing that you didn't check. In a transcript-only
job, say that visual and audio checks are pending.

## Step 1: Inspect the source

- Record the file name, the source type (**live** or **course**) and the timing basis (media
  timecode, SRT/VTT, ASR JSON, or none).
- With media and no transcript, if the H-Ecom Clips kit is set up (`hecom.py status` shows a
  workspace and a verified AssemblyAI key), transcribe with `scripts/transcribe.py assemblyai`.
  Later, get the Derja subtitle text for the chosen ranges with `transcribe.py fennec`. See
  `references/render-mode.md`. If there are no keys, ask for an SRT/VTT or a transcript instead.
- Normalise the transcript with `python3 scripts/transcript_tool.py <file>`. It prints numbered
  lines with times, or paragraph/line references when the transcript has no times. Cite those
  references. **Never invent timecodes.** Without timing, use paragraph/line ranges such as
  `P4.L2–P5.L1` and mark the timing as pending.
- When media is available, run `ffprobe` for duration and frame rate. Look at frames from the
  candidate ranges (for example `ffmpeg -ss <t> -i src -frames:v 1 f.jpg`) before deciding on
  crops or redactions.
- Note the speakers, the topics, what may appear on screen, and anything private: student names,
  phone numbers, order IDs, dashboards, private chats and customer results.

## Step 2: Find complete moments

Look for an immediate question or problem, the part that explains *why*, and a usable payoff.
Run the fit check in the editorial rules. Compare the candidates on audience relevance, how well
they stand alone, evidence and clearance. Label each one:

- **ready to review**: complete, with the source checked as far as this mode allows.
- **needs source check**: promising, but an audio, visual, timing or permission check is still open.
- **skip**: give a short reason, such as relying on an earlier episode, lacking a key condition,
  exposing private data or making an unsupported promise.

Rank by usefulness to the lead viewer. Tell the operator how many candidates passed out of how
many were considered. The pilot target is 8–12 candidates across two live sessions and two
chapters. A single job follows its own scope, and a weak source can yield fewer. Don't pad the list.

## Step 3: Make the correct cut

- Keep every source range recoverable: source in and out, plus internal cuts listed in final order.
- Trim greetings, logistics, false starts, duplicate explanations and dead air. Keep the qualifiers
  that change the advice, such as "كان", "مثلاً" or "في الحالة هاذي", and distinctions like
  confirmed vs. delivered orders.
- Join lines or sources only when the new order keeps the original meaning. If a cut could change
  what Aziz appears to say on a religious, legal or money claim, flag it for Aziz or the operator
  to review.
- Don't create a spoken hook, a testimonial or dialogue with voice synthesis. If the excerpt opens
  on a pronoun or an unexplained screen, include the line before it or propose a short, factual
  **question card**, labelled as editorial on-screen text.

## Step 4: Apply the reference

Follow `references/approved-editing-reference.md` for subtitles, keyword highlights, crops,
punch-ins and rhythm. Keep the evidence readable: hold figures and steps long enough to read, and
use a crop, a split view or a focused cutaway when a desktop capture is too small for a phone.
Plan redactions for every private detail. Use a solid fill by default, and check the entire moving
crop for leaks.

## Step 5: Review and export

- **Plan mode:** fill in `templates/clip-plan.md` for each selected clip, followed by the batch
  summary and the open items.
- **Render mode:** write a plan JSON for each clip, run `scripts/render_clip.py --check` and then
  the full render. Open the contact sheet it produces and **actually look at it**. Check caption
  placement, Arabic shaping and direction, redactions across the whole clip, and that nothing sits
  under the platform UI. Then listen to the opening and the ending. In the report, list exactly
  which files were rendered and which ones you viewed. A file you didn't view is "rendered, not
  reviewed".
- Leave the original recordings untouched. Re-renders get a new version number (v02, v03…) instead
  of overwriting.

## Defaults until the operator decides (proposed, marked as such in the output)

| Item | Proposed default |
|---|---|
| Caption font | IBM Plex Sans Arabic: SemiBold for phrases, Bold for the keyword. It has Arabic and Latin glyphs. Noto Sans Arabic is the alternative if installed. |
| Caption colours | White phrases, with the single keyword in H-Ecom bright blue `#387FF6`, a dark outline and a soft shadow. Labels and cards use deep blue `#0B249D` with off-white `#FCFEFF` text. These colours are samples pending the official palette. |
| Logo | None on exports until the official HEC master file or an approved template arrives. |
| Series label | **من الكورس** / **من اللايف** goes on the cover title. The on-video label is off unless the operator turns it on. |
| Audio | Voice only, with natural room tone, loudness normalised to −14 LUFS and true peak at −1 dBTP. No music or sound effects until approved. |
| End / CTA | End on the lesson. No outro, keyword, link, price or sales promise unless it's assigned for that clip. |
| Master | 1080×1920, H.264 + AAC MP4, source frame rate, delivered as a clean master, a subtitled version and an SRT. |
| File stem | `hecom-<live|course>-<topic>-<nn>-v<NN>`, for example `hecom-course-pricing-01-v01` |

When the operator supplies an approved choice, use it and stop marking it as proposed.

## What never goes into this skill's folder or outputs

Raw course or live recordings, student data, other clients' assets or settings (logos, caption
presets, scribble or animation treatments), API keys, tokens and local configuration. Each batch
brings its own source files from outside the skill.
