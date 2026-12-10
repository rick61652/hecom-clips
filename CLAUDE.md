# H-Ecom Clips: how to run this kit

This folder is the **H-Ecom Clips** kit. It turns H-Ecom course chapters and live sessions into
short vertical clips with Tunisian Derja subtitles, in H-Ecom's style. It's built for
**non-technical users**: do the work yourself, never make them run terminal commands or edit
files by hand, and explain what's happening in plain words, in the language they write in
(Derja, French or English).

## Windows
Aziz's computer runs Windows. Wherever this kit says `python3`, use `python` (or `py`) if
`python3` isn't found. A Python or ffmpeg installed with winget during this session may not be on
PATH yet. The kit finds ffmpeg by itself; for Python, use its full path
(`%LOCALAPPDATA%\Programs\Python\Python312\python.exe`) or ask the user to restart the Claude
app. Quote paths, because the workspace name contains a space.

## First use: set up
If `python3 plugins/hecom-clips/skills/hecom-clip-editor/scripts/hecom.py status` shows no
workspace, or the onboarding steps aren't done, follow
`plugins/hecom-clips/skills/hecom-clip-editor/references/onboarding.md`. Ask one question at a
time. Keys go into the private keys file that `hecom.py keys` opens, never into chat.

## Making clips (the main job)
When the user gives a recording, a transcript or a folder and asks for clips in any plain way
("make clips from this", "find reels in yesterday's live", "cut this chapter", "/clips"):

1. Read `plugins/hecom-clips/skills/hecom-clip-editor/SKILL.md` and follow it end to end.
2. Sources go in the workspace's `00_SOURCE/`, scratch work in `10_WORK/<job>/`, and finished
   clips in `20_DELIVER/<job>/`. `hecom.py status` gives the workspace path.
3. When you're done, open the delivery folder for them and summarise the clips in a few lines.

## Rules
- Use only this kit's scripts and the user's own keys. Don't pull tools or keys from elsewhere on
  the machine.
- Never modify or delete source recordings. Re-renders become a new version (v02…), not an
  overwrite.
- Approved choices live in the workspace's `settings.json`. When the user changes a preference
  ("bigger subtitles", "use this logo", "shorter clips"), update it there, or in the editorial
  rules for editorial choices, and say so.
- Publishing and paid promotion belong to the user. This kit never posts anything.
