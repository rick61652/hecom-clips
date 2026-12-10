# Install H-Ecom Clips (Windows)

About 15 minutes, once. You only click and paste. Claude does everything technical.

## What you need

- A Windows 10 or 11 computer with an internet connection.
- A **Claude Pro** (or higher) plan and the **Claude desktop app**: [claude.ai/download](https://claude.ai/download).
- A Google account or an email address, to open two free accounts during setup (Groq and Punica).

## Fastest way: paste one prompt

1. Open the Claude desktop app, click the **Code** tab and choose your **Documents** folder.
2. Copy this whole prompt, paste it into Claude and press Enter:

```text
Set up the H-Ecom Clips kit for me from https://github.com/rick61652/hecom-clips

1. Download it into my Documents folder as a folder named hecom-clips. Use git clone if Git is available. Otherwise download and extract https://github.com/rick61652/hecom-clips/archive/refs/heads/main.zip and rename the folder to hecom-clips.
2. Read hecom-clips/CLAUDE.md and follow its setup guide from start to finish: install anything missing, create my H-Ecom Clips workspace, download the caption font, and walk me through connecting Groq and Punica one step at a time.
3. Never ask me to paste a key into this chat. Use the private keys file the kit opens for me.
4. When everything is ready, make one test clip with me, then tell me how to open the kit next time.

I'm on Windows and I'm not technical: do everything yourself, ask me one question at a time, and keep it simple.
```

3. Follow along: click **Yes** if Windows asks for permission, and create the Groq and Punica keys
   when Claude asks. Then skip to [4. Make clips](#4-make-clips).

The steps below do the same thing by hand.

## 1. Download the kit

1. On the GitHub page, click the green **Code** button, then **Download ZIP**.
2. Open your **Downloads** folder, right-click `hecom-clips-main.zip` and choose **Extract All…**
3. Click **Browse…**, choose **Documents**, then click **Extract**.
4. Open **Documents**. Rename the `hecom-clips-main` folder to `hecom-clips`.

> **Check you have the right folder:** the kit folder directly contains `README.md` and
> `CLAUDE.md`. If you open it and only see another `hecom-clips-main` folder, use that inner one.

## 2. Open it in Claude

1. Open the Claude desktop app and click the **Code** tab.
2. Choose the `hecom-clips` folder in Documents.
3. If Claude asks whether you trust this folder, say yes. If it asks to install **Git for
   Windows** the first time, accept (it's free and only needs the default options).

## 3. Say "Set me up"

Type **Set me up** (or «سيتابيلي الكيت», or « Installe-moi le kit »). Claude then asks one thing at a
time:

| Step | What Claude does | What you do |
|---|---|---|
| Tools | Installs Python and ffmpeg (the video engine) with Windows' own installer, winget | Click **Yes** if Windows asks for permission |
| Workspace | Creates `Documents\H-Ecom Clips` with its folders | Say yes, or pick another place |
| Font | Downloads the caption font (IBM Plex Sans Arabic, free) | Nothing |
| Groq | Guides you to create a Groq key | Sign up, copy the key, paste it into the private file Claude opens |
| Punica | Same for the Punica (Fennec) key | Same |
| Brand | Asks for your official logo, colours, font, and any music or CTAs | Send what you have; the rest stays on safe defaults |
| First test | Makes one clip from a short recording | Watch it and say what to change |

Keys go into a private file on your computer, never into the chat. Details:
[CONNECTIONS.md](CONNECTIONS.md).

If you stop halfway, open the kit again and say **Set me up**. Claude continues where you left off.

## 4. Make clips

1. Put a recording (a live or a course chapter) in `Documents\H-Ecom Clips\00_SOURCE`.
2. In Claude's Code tab, with the `hecom-clips` folder open, say what you want:
   - "Make clips from yesterday's live"
   - «طلّعلي 10 كليبات من اللايف متاع البارح»
   - "Find the best answers in the pricing chapter and render the top 3"
3. Finished clips land in `Documents\H-Ecom Clips\20_DELIVER\<date-job>`. Claude opens the folder.

## Updating

Download the ZIP again, extract and rename it the same way, and replace the old `hecom-clips`
folder. Your recordings, clips, settings and keys live outside it, so nothing is lost.

## If something goes wrong

Tell Claude what you see, in your own words or with a screenshot. Common cases:

| You see | What it means |
|---|---|
| "ffmpeg is missing" right after setup | Close and reopen the Claude app, then say "continue setup" |
| Python opens the Microsoft Store | Close the Store; Claude installs Python itself in the next step |
| "refused the key" | Part of the key was not copied. Create a new key and paste it again |
| A clip says "rendered, not reviewed" | Claude hasn't looked at it yet. Ask it to review that clip |

---

<sub>On a Mac it works the same way: unzip into Documents, open the folder in the Code tab and say
"Set me up". Claude installs ffmpeg with Homebrew instead of winget.</sub>
