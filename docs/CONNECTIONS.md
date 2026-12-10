# Accounts and keys

H-Ecom Clips uses two outside services, both on **your own** accounts. Claude walks you through
both during setup. This page explains what each one is for and what to do if a key stops working.

| Service | What it does in the kit | Cost | Key name |
|---|---|---|---|
| **Claude** (desktop app, Code tab) | The editor: reads the transcript, picks the clips, plans every cut and subtitle, checks the result | Your Claude Pro plan (no API key) | — |
| **Groq** (Whisper large-v3) | Turns the whole recording into a timed transcript, so Claude can find moments and cut on exact times | Free tier with an hourly limit, then pay as you go | `GROQ_API_KEY` |
| **Punica** (Fennec) | Tunisian speech recognition. It writes the Derja subtitle text for the chosen clips and keeps French/English in Latin letters | See punica.tn for current pricing | `PUNICA_API_KEY` |

Everything else (ffmpeg, Python, the caption font) is free and runs on your computer.

## Where keys are kept

In one private file on your computer, outside the kit folder:

- Windows: `C:\Users\<you>\.config\hecom-clips\keys.env`
- Mac: `~/.config/hecom-clips/keys.env`

Claude opens this file in Notepad (TextEdit on a Mac) when a key is needed. You paste the key
right after the `=` sign, save and close. Claude then checks it with a read-only request that
costs nothing.

**Never paste a key into the chat.** If it happens, delete the message, create a new key on the
provider's site and delete the old one.

## Groq

1. Go to [console.groq.com](https://console.groq.com) and sign up (Google is quickest).
2. Open **API Keys** ([console.groq.com/keys](https://console.groq.com/keys)) → **Create API Key**,
   name it `hecom-clips` and click **Submit**.
3. Copy the key straight away. It starts with `gsk_` and Groq shows it only once.
4. Paste it after `GROQ_API_KEY=` in the file Claude opens, save and close.

On the free tier, a long live can hit Groq's hourly audio limit. The kit then waits and retries by
itself, so a long recording may take a little longer, but you don't need to do anything.

What's sent: the recording's audio only (not the video), in pieces of about 10 minutes.

## Punica (Fennec)

1. Go to [punica.tn](https://punica.tn) and create an account.
2. In your account area, create an API key and copy it.
3. Paste it after `PUNICA_API_KEY=` in the same file, save and close.

What's sent: only the audio of the moments chosen for clips, in short pieces.

Without a Punica key the kit still works, but the subtitles come from Whisper, which often writes
French words in Arabic letters, so more words get flagged for you to check.

## Replacing a key

Create a new key on the provider's site, then tell Claude "replace my Groq key" (or Punica). It
opens the file, you paste the new key over the old one, and it checks it again. Delete the old
key on the provider's site.
