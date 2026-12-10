# H-Ecom Clips

Turn H-Ecom course chapters and live sessions into short vertical clips (Reels, TikTok, Shorts)
with Tunisian Derja subtitles, chosen and cut the way a good editor would, in H-Ecom's style.

You talk to Claude. Claude does the rest: it finds the strongest moments, cuts them, frames them
for a phone, writes the subtitles, renders the files and tells you what still needs your eyes.

---

## What you need

- A **Claude Pro** (or higher) subscription, with the **Claude desktop app** (Windows or Mac).
- About 15 minutes for the first setup.
- Two accounts you create during setup. Claude walks you through both:
  - **Groq**: fast Whisper transcription with exact timings, so Claude can find and cut the right
    moments. It has a free tier, and you pay as you go beyond it.
  - **Punica (Fennec)**: Tunisian speech recognition for clean Derja subtitles.

## Install (one time)

**Fastest:** open the Claude desktop app, click the **Code** tab, choose your **Documents** folder,
then paste this whole prompt and press Enter. Claude downloads the kit and sets everything up.

```text
Set up the H-Ecom Clips kit for me from https://github.com/rick61652/hecom-clips

1. Download it into my Documents folder as a folder named hecom-clips. Use git clone if Git is available. Otherwise download and extract https://github.com/rick61652/hecom-clips/archive/refs/heads/main.zip and rename the folder to hecom-clips.
2. Read hecom-clips/CLAUDE.md and follow its setup guide from start to finish: install anything missing, create my H-Ecom Clips workspace, download the caption font, and walk me through connecting Groq and Punica one step at a time.
3. Never ask me to paste a key into this chat. Use the private keys file the kit opens for me.
4. When everything is ready, make one test clip with me, then tell me how to open the kit next time.

I'm on Windows and I'm not technical: do everything yourself, ask me one question at a time, and keep it simple.
```

**Or by hand:**

1. On this GitHub page, click **Code → Download ZIP**.
2. In **Downloads**, right-click `hecom-clips-main.zip` → **Extract All…** → **Browse…** →
   **Documents** → **Extract**. Rename the new folder to `hecom-clips`.
3. Open the Claude desktop app, go to the **Code** tab, and choose the `hecom-clips` folder.
4. Type: **"Set me up"** (or «سيتابيلي الكيت»).

Step-by-step guide with screens and fixes: **[docs/INSTALL.md](docs/INSTALL.md)**. The full
picture of how the kit works: **[H-Ecom Clips Playbook (PDF)](docs/H-Ecom-Clips-Playbook.pdf)**.

Claude checks your computer, installs what's missing, creates a **H-Ecom Clips** folder in your
Documents, and helps you connect the two accounts. Keys are saved privately on your computer,
never in the chat ([docs/CONNECTIONS.md](docs/CONNECTIONS.md)).

## Every day

Put a recording in `Documents/H-Ecom Clips/00_SOURCE`, open this kit in Claude's Code tab, and
say for example:

- "Make clips from the pricing chapter"
- «طلّعلي 10 كليبات من اللايف متاع البارح»
- "Find the best answers in last week's live and render the top 3"

Your clips land in `Documents/H-Ecom Clips/20_DELIVER/`. For each clip you get:

| File | Use |
|---|---|
| `…-subtitled.mp4` | Ready to post, with burned-in Derja subtitles |
| `…-master.mp4` | Clean version with no text, for re-editing or cross-posting |
| `….srt` | The subtitles as a file, for platforms that take them |
| `clip-plan.md` | Why each clip was chosen, exact cut times, and anything still to check |

Your original recordings are never changed or deleted.

## Updating

Download the ZIP again, unzip it, rename it to `hecom-clips` and replace the old folder. Your recordings, clips, settings and
keys live outside it, so nothing is lost.

---

## En bref (FR)

1. **Code → Download ZIP**, puis clic droit sur le ZIP → **Extraire tout…** vers *Documents*, et renommez le dossier `hecom-clips-main` en `hecom-clips`.
2. Ouvrez l'app Claude, onglet **Code**, et choisissez le dossier `hecom-clips`.
3. Écrivez **« Installe-moi le kit »**. Claude s'occupe du reste et vous guide pour les deux comptes
   (Groq et Punica).
4. Ensuite, déposez vos enregistrements dans `Documents/H-Ecom Clips/00_SOURCE` et dites
   « Fais-moi des clips de ce live ». Les clips arrivent dans `20_DELIVER`.

---

<sub>For editors: the clip rules live in
`plugins/hecom-clips/skills/hecom-clip-editor/references/`. The skill also works on its own in
Claude (upload the `hecom-clip-editor` folder as a custom skill) to produce cut plans from
transcripts.</sub>
