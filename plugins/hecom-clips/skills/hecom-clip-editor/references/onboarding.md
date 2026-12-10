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
Run `python3 scripts/hecom.py check` (on Windows: `python scripts/hecom.py check`).
- **Windows** (Aziz's computer):
  - No Python yet (`python` opens the Microsoft Store or isn't found): run
    `winget install -e --id Python.Python.3.12 --scope user`. Then call it by its full path,
    `"$LOCALAPPDATA/Programs/Python/Python312/python.exe"`, until the Claude app is restarted.
  - No ffmpeg: run `winget install -e --id Gyan.FFmpeg`. It's the full build, with libass for
    subtitles. The kit finds it straight away, with no restart needed.
  - If winget asks to accept its source agreements the first time, explain what it is and add
    `--accept-source-agreements --accept-package-agreements` only after the user agrees.
  - If Windows shows a permission (UAC) prompt, tell the user to click **Yes**. It's the installer.
- **macOS:** Homebrew, then `brew install ffmpeg`. If Homebrew itself is missing, its installer
  asks for the Mac password, so ask the user to run that one installer line in the Terminal
  panel. No `python3`: accept the Command Line Tools prompt.
- Re-run `check` until ffmpeg, ffprobe and libass are true, then `record tools done`.

## Step 2: Workspace (`workspace`)
Explain: "I'll make one folder where you drop recordings and collect finished clips." Propose
`Documents/H-Ecom Clips` and ask if that's fine. Then run `hecom.py init` (with `--path` if they
chose another place). Show them the folder and its `READ ME FIRST.txt`.

## Step 3: Caption font (`fonts`)
Run `hecom.py fonts`. It downloads IBM Plex Sans Arabic (free, OFL licence) into `brand/fonts`.
If the download is blocked, follow the error's link and download it together with the user.

## Step 4: Groq, for finding clips (`groq`)
Explain: "Groq runs Whisper, a speech-to-text model, very fast. It turns a long recording into a
timed transcript so I can find the best moments and cut on exact times. There's a free tier with
an hourly limit, and paid usage beyond it; check their current pricing."
Walk them through it one small step at a time, waiting for "done" (or a question) after each step
before moving on:

1. **Open the site.** Give them the link https://console.groq.com and ask them to open it in their
   browser.
2. **Sign up.** "Click **Sign up** (or **Log in**). The quickest way is *Continue with Google*. With
   an email address instead, Groq sends a sign-in link, so open your inbox and click it."
3. **Find the keys page.** "Once you're in, look for **API Keys** in the menu on the left. If you
   don't see a menu, the direct link is https://console.groq.com/keys."
4. **Create the key.** "Click **Create API Key**, name it `hecom-clips`, and click **Submit**."
5. **Copy it right away.** "Groq shows the key **only once**: a long code that starts with
   `gsk_`. Click the copy button next to it. Don't close that window until we've saved it."
6. **Open the private keys file.** Run `hecom.py keys`. It opens a small private file on their
   computer (TextEdit on Mac, Notepad on Windows). Tell them: "A file just opened with a line
   `GROQ_API_KEY=`. Click right after the `=` sign and paste (⌘V on Mac, Ctrl+V on Windows).
   No spaces and no quotes, just the code."
7. **Save and close.** "Save (⌘S / Ctrl+S) and close the file, then tell me 'done'." Don't ask
   what they pasted.
8. **Check it.** Run `hecom.py verify GROQ_API_KEY`.
   - `verified` → "Groq is connected ✅" and `record groq done` (verify records it automatically).
   - "not saved yet" → the file wasn't saved, or the paste landed on another line. Run `keys`
     again and have them check that the code sits right after `GROQ_API_KEY=` on the same line.
   - "refused the key (HTTP 401)" → part of the code is missing. If they still have the Groq
     window, copy it again. If not, create a new key (step 4). The old one can be deleted on the
     same page.
   - "could not reach the service" → check the internet connection and retry.

If they get stuck on the website, ask what they see on screen (or for a screenshot) and guide them
from there. Don't guess button names that aren't on their screen.

**Never ask for a key in chat.** If they paste one anyway, don't repeat it. Tell them to delete the
message and create a new key on the provider's site (and delete the old one), because chat text
isn't a safe place for secrets.

## Step 5: Punica Fennec, for Derja subtitles (`punica`)
Explain: "Fennec is a Tunisian speech model. It writes Derja properly and keeps French words in
French letters, so your subtitles need far fewer fixes."
Same rhythm as Groq, one step at a time:
1. Ask them to open https://punica.tn, create an account, and find the API keys page in their
   account area. Ask what they see if it isn't obvious.
2. Create a key, copy it, and keep the window open.
3. Run `hecom.py keys` (the same private file opens). Paste right after `PUNICA_API_KEY=`, then
   save and close.
4. Run `hecom.py verify PUNICA_API_KEY` and handle the result as for Groq.

If they want to skip it: `record punica skipped`. Subtitles then come from the Whisper text, and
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
