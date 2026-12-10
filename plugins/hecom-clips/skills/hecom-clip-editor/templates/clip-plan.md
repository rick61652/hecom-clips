# Clip plan template

Use this exact structure. Write it in the operator's language (English or French) and keep all
dialogue, subtitles and post captions in the source language (Derja with its French/English
words). In render mode, also save it as `20_DELIVER/<job>/clip-plan.md`.

---

## Batch: <job name>

- **Sources:** <file name> (<live|course>, <duration or "duration unknown">, timing basis: <media | SRT | ASR JSON | none>)
- **Mode:** <plan | render>. <one line on why, e.g. "transcript only, no media: timing and visual checks pending">
- **Result:** <N> candidates considered → <k> ready to review, <m> need source check, <s> skipped
- **Proposed defaults in use:** <font / colours / voice-only / no CTA / no logo …, or "all approved">

### Ranked candidates

| Rank | Clip ID | Seller question it answers | Status | Reason |
|---|---|---|---|---|
| 1 | hecom-course-pricing-01 | … | ready to review | … |
| … | … | … | needs source check | … |
| – | (skip) | … | skip | depends on chapter 3 / private order data / … |

---

### <Clip ID>: <working cover title>

| Field | Output |
|---|---|
| **ID and source** | `<clip-id>` · `<file name>` · **<live/course>** · source in → out `HH:MM:SS.mmm → HH:MM:SS.mmm` (or `P04.L2 → P06.L1`, timing pending) · internal cuts, in final order: `a→b`, `c→d` |
| **Durations** | Source span: <s>. Intended edit: <s> (after removing <what>) |
| **Decision** | <one sentence: the seller question it answers> · <why it made the cut> |
| **Opening** | First audible line: «…» <or: "Question card (editorial text): «…»"> · context included: <line before, if any> |
| **Payoff** | «…» (the line or moment that completes the thought) |
| **Edit notes** | 1. <segment order with layout: crop on Aziz / fit on spreadsheet / split screen+face> 2. <when each artefact is shown and for how long> 3. <punch-ins> 4. Subtitles: two-tier, keywords: «…», «…» 5. Audio: voice only, −14 LUFS 6. Redactions: <what, where, when, or "none needed: checked <how>"> 7. Operator-supplied assets needed: <or "none"> |
| **Subtitles** | Numbered, final-cut timing where verified: `1  0.10–2.60  كيفاش تسعّر البرودوي متاعك بالصحيح  [kw: بالصحيح]` … Unconfirmed words: `⟦…?⟧` |
| **Publish fields** | Source label: **من الكورس / من اللايف** · Cover title: «…» · Post caption (Derja, optional): «…» · Targets: IG Trial Reel → profile / TikTok / YouTube Shorts · CTA: <none (organic default) / assigned: «…» → <destination> / pending> |
| **Review** | Done: <list, each with how it was checked>. Pending: <list>. Permissions: <cleared / needs clearance: …>. Status: **<ready to review / needs source check>** |
| **Files** (render mode) | `<stem>-master.mp4`, `<stem>-subtitled.mp4`, `<stem>.srt`. <rendered + reviewed / rendered, not reviewed> |

---

### Open items for the operator
- <assets to supply, clearances to get, numbers or words to confirm, CTA/offer decisions>

---

## Worked example (synthetic source, for format only)

### hecom-course-pricing-01: «علاش تزيد الكوموندات و تخسر؟»

| Field | Output |
|---|---|
| **ID and source** | `hecom-course-pricing-01` · `chapitre-pricing.mp4` · **course** · `00:03:12.400 → 00:04:05.900` · internal cuts: `00:03:12.400→00:03:31.000`, `00:03:36.200→00:04:05.900` |
| **Durations** | Source span: 53.5 s. Intended edit: 48.3 s (5.2 s of repeated explanation removed) |
| **Decision** | Answers "why do my orders go up while I lose money?" · a complete worked example from price to delivered-order margin, ending on a clear rule |
| **Opening** | First audible line: «كيفاش تسعّر البرودوي متاعك بالصحيح» · no extra context needed |
| **Payoff** | «احسب على الكوموند الواصلة، موش على الكوموند المأكدة» |
| **Edit notes** | 1. Crop on Aziz (0–6 s) → fit on the spreadsheet (6–31 s) → crop on Aziz for the rule 2. Hold the margin row on screen ≥ 3 s 3. 1.2× punch-in on «الواصلة» 4. Two-tier subtitles, keywords «بالصحيح», «49 دينار», «الكوموند الواصلة» 5. Voice only, −14 LUFS 6. Redaction: none, as the spreadsheet shows teaching figures only (frame checked at 00:03:40) 7. No assets needed |
| **Publish fields** | Label: **من الكورس** · Cover: «علاش تزيد الكوموندات و تخسر؟» · Post caption: «الكوموند المأكدة موش هي الفلوس اللي تدخل جيبك» · CTA: none (organic default) |
| **Review** | Done: range checked against the media duration; opening and ending listened to; numbers 49 / 7 / 12 checked against the audio. Pending: none. Permissions: Aziz's own figures. Status: **ready to review** |
