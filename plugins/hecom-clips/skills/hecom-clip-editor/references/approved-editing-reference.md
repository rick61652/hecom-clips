# Approved editing reference: H-Ecom adaptation

The operator supplied an editing reference in chat. It was an 18-second vertical agency showcase:
the "Our Work" side of a "$5 edit vs. our work" comparison, a talking head about content for small
businesses. That video belongs to a third party, so **the skill doesn't ship it, and none of its
graphics, logos or text are reused**. Below are the reference's repeatable choices written as
rules, adapted to H-Ecom's language (Arabic script, right to left) and its blue palette.

If a later session needs to *see* the reference and doesn't have it, ask the operator for it again.
Otherwise apply these rules or the plain fallback at the end.

## What the reference does (observed)

| Time | Picture | On-screen text |
|---|---|---|
| 0–1.3 s | Talking head in a dark, warm-lit studio | Words build one by one; one word jumps out large in the accent colour |
| 1.3–3 s | Talking head | A small phrase line plus a large accent keyword, a small line again below |
| 3–5.5 s | A full-screen graphic scene illustrating the point (a phone showing a content grid) | Same caption system over the graphic |
| 5.7–10 s | Back to the talking head | A giant accent number ("3") then "types of content" |
| 10–13.7 s | B-roll of a real client shoot: wide, close, wide | "#1" huge, then the point in the small and large lines |
| 14–18 s | A graphic scene with the speaker shrunk into a round bubble while still talking, plus icon chips popping in as he names them | Keyword large; chips carry the two named items |

Sound: continuous voice with no audible pauses (tight jump cuts), a quiet music bed, and small hits
or whooshes as text pops in.

## Rules to apply on H-Ecom clips

### 1. Rhythm: give the eye something new every 1.5–3 seconds
- The reference changes the picture about every 2 s by alternating talking head, graphic and B-roll.
- **H-Ecom version:** use what the footage already has. Alternate between Aziz and the teaching
  artefact (calculation, product, page, dashboard), and use crops and punch-ins (a 1.15–1.3×
  scale change on a sentence boundary) to reset attention.
- **Never** cut away from a figure or step before it can be read. The lesson beats the rhythm:
  the brief says to hold evidence long enough to read it.
- Cut dead air and false starts so the delivery runs continuously, but keep Aziz's natural Derja
  phrasing. Don't chop inside a word or a qualifier.

### 2. Subtitles are designed, not dumped
The reference's signature is a **two-tier caption**: phrases in a modest weight and size, and the
one word that matters set much larger in the accent colour.

| Element | Reference | H-Ecom rule (proposed default) |
|---|---|---|
| Phrase text | Small white sans | **IBM Plex Sans Arabic SemiBold**, white, ~62 px on a 1080×1920 frame, dark outline and soft shadow for legibility |
| Keyword | Big italic serif or heavy sans in the accent colour | **IBM Plex Sans Arabic Bold**, bright blue `#387FF6`, ~1.7× the phrase size, dark outline |
| Contrast device | Italic vs. upright | Arabic has no true italic, so contrast comes from **size, weight and colour**. Don't fake a slant on Arabic text. |
| Reveal | Words appear one by one, ghosted grey before turning white | The whole phrase is laid out from the start, unspoken words ghosted at about 30% opacity, and each word turns solid as it's spoken. The keyword pops (a quick 85%→100% scale) when it's said. |
| Layout | 2–3 stacked lines at chest height, centred | Phrase line(s) above the keyword line, centred and stacked, around 55–68% of frame height. That clears the face and the bottom platform UI. |
| Numbers | A giant accent number ("3", "#1") | A number that *is* the lesson (a margin, a price, a count of steps) can be the keyword. Write it in Western digits, as Tunisian sellers do, and keep its unit. |
| Frequency | Almost every line has a keyword | **At most one keyword per caption, and not on every caption.** The brief asks for restrained highlighting of a meaningful term or number. |

Reading direction is right to left. Laid out from the start and turning solid word by word, the
line fills from the right. Mixed French or English words stay in Latin script inside the Arabic
line, and their order has to be checked at playback.

### 3. Illustrate the point with real artefacts
- The reference's graphic scenes show *what the words mean*: a phone with a content grid, chips
  saying "Price" and "Trust".
- **H-Ecom version:** the illustration is Aziz's real teaching material: the spreadsheet cell
  with the margin, the product sample, the ad metrics, the landing page. Crop to it so it's
  readable on a phone.
- Custom motion graphics (phone mock-ups, round speaker bubble, icon chips) aren't generated
  automatically. Propose them in the edit notes as **operator-built inserts** with exact text
  and timing, and only when they clarify a figure or a list. Never invent claims or numbers for
  them.

### 4. B-roll is proof, not decoration
In the reference, client-shoot B-roll lands while the speaker talks about customers. For H-Ecom,
use cutaways only from approved footage (products, samples, screens) that the batch lists as
cleared. Don't add stock footage.

### 5. Sound
- The reference has a music bed and text-pop effects. **H-Ecom stays voice-only by default** until
  the operator approves a licensed bed or effects. If approved, keep the bed about 18–24 dB under
  the voice, with no pumping.
- Loudness: −14 LUFS integrated, −1 dBTP (a proposed default).

### 6. Ending
The reference has no real ending because it loops back into an ad wrapper. H-Ecom clips **end on
the answer** (see the editorial rules), with no wrapper, logo sting or CTA unless one is assigned.

## Safe areas (1080×1920)

- Keep captions and figures between **y ≈ 300 and y ≈ 1450**. The top area holds the platform
  header and series label, and the bottom ~470 px holds the caption, buttons and progress bar.
- Keep **90 px side margins**, and stay clear of the right-hand action rail (x > ~950) around the
  lower half.

## Plain fallback (when the reference can't be applied)

If a later chat can't apply this treatment (for example a player without libass, or an operator
who wants a quick draft), use one or two short lines of white IBM Plex Sans Arabic SemiBold (or
Noto Sans Arabic) with a dark outline. Centre them at about 62% of frame height, highlight at
most one meaningful word or number in `#387FF6`, and leave out the word-by-word reveal.

## Worked example (synthetic, for style only)

Spoken (course chapter, ~6 s): «كان تبيع ب 49 دينار و التوصيل عليك، شوف قدّاش يقعدلك في الكوموند
الواصلة».

| Final time | Phrase line(s) | Keyword |
|---|---|---|
| 0.0–2.6 s | كان تبيع ب 49 دينار و التوصيل عليك | `49 دينار` (the number is the lesson) |
| 2.6–6.0 s | شوف قدّاش يقعدلك في … | `الكوموند الواصلة` (the delivered-order distinction) |

The picture cuts from Aziz to a 1.25× crop of the spreadsheet row at 2.6 s, holds the row for the
full 3.4 s, then returns to Aziz for the conclusion.
