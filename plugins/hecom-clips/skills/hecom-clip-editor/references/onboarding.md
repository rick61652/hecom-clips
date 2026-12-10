# First-run setup (guided)

Run this the first time someone says "set me up", "install", "configure", or asks for clips while
`python3 scripts/hecom.py status` shows no workspace or no verified keys. You do the work. The
user only clicks, signs up for accounts and pastes keys into a private file.

**Talk like a helpful colleague, not a manual.** Use the language the user writes in (Derja,
French or English). Ask **one question at a time**, and say in one line what each step is for
before doing it. Assume they've never used a terminal: never ask them to type a command.

Save progress after each step with `hecom.py record <step> done|skipped`, so a later session can
resume where you stopped (`hecom.py status` → `onboarding_steps`).

## Step 1: Tools (`tools`)
Run `python3 scripts/hecom.py check`.
- If something is missing, install it yourself using the `how_to_fix` lines. **macOS:** Homebrew,
  then `brew install ffmpeg`. If Homebrew itself is missing, its installer asks for the Mac
  password, so ask the user to run that one installer line in the Terminal panel. **Windows:**
  `winget install --id Gyan.FFmpeg -e`, then a fresh terminal.
- If `python3` itself is missing: on macOS, accept the Command Line Tools prompt; on Windows,
  `winget install Python.Python.3.12`.
- Re-run `check` until ffmpeg, ffprobe and libass are true, then `record tools done`.

## Step 2: Workspace (`workspace`)
Explain: "I'll make one folder where you drop recordings and collect finished clips." Propose
`Documents/H-Ecom Clips` and ask if that's fine. Then run `hecom.py init` (with `--path` if they
chose another place). Show them the folder and its `READ ME FIRST.txt`.

## Step 3: Caption font (`fonts`)
Run `hecom.py fonts`. It downloads IBM Plex Sans Arabic (free, OFL licence) into `brand/fonts`.
If the download is blocked, follow the error's link and download it together with the user.

## Step 4: AssemblyAI, for finding clips (`assemblyai`)
Explain: "AssemblyAI turns a long recording into a timed transcript so I can find the best moments
and cut on exact times. You pay as you go on their site; check their current pricing."
1. Ask them to create an account at https://www.assemblyai.com and open the API key page in
   their dashboard.
2. Run `hecom.py keys`. It opens a private file (TextEdit on Mac, Notepad on Windows). Ask them
   to paste the key right after `ASSEMBLYAI_API_KEY=`, then save and close.
3. Run `hecom.py verify ASSEMBLYAI_API_KEY`. If it fails, have them re-copy the key.

**Never ask for a key in chat.** If they paste one anyway, don't repeat it. Tell them to delete it
from the chat and create a new key on the provider's site, because chat text isn't a safe place
for secrets.

## Step 5: Punica Fennec, for Derja subtitles (`punica`)
Explain: "Fennec is a Tunisian speech model. It writes Derja properly and keeps French words in
French letters, so your subtitles need far fewer fixes."
1. Ask them to create an account at https://punica.tn and create an API key.
2. Run `hecom.py keys` again (the same file opens) and have them paste it after `PUNICA_API_KEY=`.
3. Run `hecom.py verify PUNICA_API_KEY`.

If they want to skip it: `record punica skipped`. Subtitles then come from AssemblyAI text, and
more words will be flagged for checking.

## Step 6: Brand assets (`brand-assets`, may stay pending)
Ask, one at a time, whether they have:
- the official HEC logo file (transparent PNG or SVG) → `brand/logo/`
- an official colour palette, or approval of the sample blues `#0B249D` / `#387FF6`
- an approved caption font, or approval of IBM Plex Sans Arabic
- licensed music they want on clips → `brand/music/` (the default is voice only)

Record each answer in `settings.json`: set `status` to `"approved"` with the value. Anything
unanswered stays `"proposed"`. This step can stay pending, because clips work without it.

## Step 7: First test (`first-test`)
Ask for one short recording, ideally a 5–15-minute course chapter, placed in `00_SOURCE/`. Then
run the whole flow from `SKILL.md` for **one** clip: transcribe, pick, plan, render, review. Show
them:
- the subtitled clip and the clean master (open the `20_DELIVER/<job>` folder),
- the clip plan, with its cut ranges and the reasons behind them.

Ask what they'd change (subtitle size, colours, length, how it opens), then record their answers
in `settings.json` or the editorial rules. Finish with `record first-test done`.

## Done
Tell them in two lines how to use it from now on: drop recordings in `00_SOURCE` and say *"make
clips from <file>"*, or *"find 10 clips from last week's lives"*. Finished clips land in
`20_DELIVER`.
