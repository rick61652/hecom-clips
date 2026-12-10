# Caption and review checklist

Subtitle accuracy comes from the **source audio**. Subtitle styling comes from the **editing
reference** (`approved-editing-reference.md`). Don't let either override the other.

## A. Writing the subtitles

1. **Caption what Aziz says, in readable Derja.** Write Derja in Arabic script. Keep familiar
   French and English words and acronyms in Latin script where that reads naturally (landing page,
   KPI, les packs, ads, scaling, CPA). Keep the real language switch. Don't translate it into MSA,
   and don't transliterate French into Arabic letters («باك كريفيات» ✗ → «pas qualifiés» ✓).
2. **Break by phrase or thought.** A phrase is roughly 2–7 words and 1–3 seconds long. Keep at
   most **two short lines** on screen, with no orphan single word. Never split a number from its
   unit, or a negation from its verb.
3. **Numbers keep their meaning and unit.** Use Western digits for amounts, counts and
   percentages, such as «49 دينار», «3 packs» and «70%». Never round, convert or "fix" a figure.
   If the audio is unclear (49 or 45? دينار or مليم? confirmed or delivered?), write your best
   reading and **flag it**.
4. **Keep the qualifiers that change the advice:** «كان», «مثلاً», «في الحالة هاذي», «تقريباً»,
   «موش ديما», confirmed vs. delivered.
5. **Trim filler only where it helps:** euh, يعني used as filler, repeated starts. Keep natural
   pauses and explanatory phrases. The text must match the **final edit**. If a cut removes words,
   they disappear from the subtitles too.
6. **ASR text is a review cue, not the truth.** Mark every word you couldn't confirm against the
   audio as `⟦word?⟧` in the plan, and hold it from the final burned caption until the audio or
   the operator confirms it.
7. **Post caption ≠ on-screen subtitles.** The optional post caption is a separate field, written in
   Derja for a general audience unless the operator asks otherwise. Add a CTA only if the batch
   assigns one.
8. **Extra language versions** (MSA, French or English) are made only on request, as separate
   files.

## B. Arabic rendering checks (render mode, or at playback)

- Arabic letters are joined correctly (shaping), not shown as isolated letters.
- The line reads **right to left**. Mixed spans (Arabic + French word + number + %) come out in the
  spoken order. Check especially phrases that *start* with a Latin word or a number. The render
  script adds a right-to-left mark at the start of Arabic lines for this.
- Punctuation (، ؟ .) sits on the correct side.
- No line overflows the 90 px side margins, and lines break naturally.
- The keyword highlight lands on the right word and doesn't split a word.

## C. Review before calling a clip "ready to review"

| Check | Plan mode | Render mode |
|---|---|---|
| Source range exists and in < out | From the transcript times only, marked "transcript timing" | `render_clip.py --check` against the real duration |
| Opening line is complete (no pronoun with nothing before it) | ✓ | ✓, and listen to the first 3 s |
| Payoff present and ending is natural | ✓ | ✓, and listen to the last 3 s |
| Qualifiers and numbers kept | ✓ | ✓ |
| Unclear words flagged | ✓ | ✓, resolved or still flagged |
| Private data identified, redaction planned | From the transcript and any frame notes | Contact sheet viewed across the **whole** clip |
| Captions inside safe areas, not under the UI | Pending | Contact sheet viewed |
| Language switches readable | Pending | Spot-check every Latin word or number in the contact sheet or frames |
| CTA status | "none (organic default)", "assigned: …" or "pending" | Same |
| Rights and clearance | Listed | Listed |

Every review line in the output says **done** (with how it was checked) or **pending**. "Rendered"
and "reviewed" are different statuses. Only claim the second after viewing the output.

## D. Readiness labels

- **ready to review**: every check this mode can do is done, and nothing is blocking.
- **needs source check**: the clip is worth making, but a timing, audio, visual, clearance or
  number check is still open. Name it.
- **skip**: fails the fit check. Give a one-line reason.
