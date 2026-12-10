# Your Groq account

H-Ecom Clips uses one outside service, **Groq**, on your own account. Claude walks you through it
during setup. This page explains what it's for and what to do if the key stops working.

| Service | What it does in the kit | Cost | Key name |
|---|---|---|---|
| **Claude** (desktop app, Code tab) | The editor: reads the transcript, picks the clips, plans every cut, writes the Derja subtitles and checks the result | Your Claude Pro plan (no API key) | — |
| **Groq** (Whisper) | Turns the recording into a timed transcript, word by word, so Claude can find moments and cut on exact times | Free tier with limits, then pay as you go | `GROQ_API_KEY` |

Everything else (ffmpeg, Python, the caption font) is free and runs on your computer.

## Where the key is kept

In one private file on your computer, outside the kit folder:

- Windows: `C:\Users\<you>\.config\hecom-clips\keys.env`
- Mac: `~/.config/hecom-clips/keys.env`

Claude opens this file in Notepad (TextEdit on a Mac) when the key is needed. You paste the key
right after `GROQ_API_KEY=`, save and close. Claude then checks it with a read-only request that
costs nothing.

**Never paste the key into the chat.** If it happens, delete the message, create a new key on
Groq and delete the old one.

## Create your Groq key

1. Go to [console.groq.com](https://console.groq.com) and sign up (Google is quickest).
2. Open **API Keys** ([console.groq.com/keys](https://console.groq.com/keys)) → **Create API Key**,
   name it `hecom-clips` and click **Submit**.
3. Copy the key straight away. It starts with `gsk_` and Groq shows it only once.
4. Paste it after `GROQ_API_KEY=` in the file Claude opens, save and close.

What's sent: the recording's audio only (not the video). If you hit Groq's free-tier limit
during a long live, the kit waits and retries by itself, so it just takes a little longer.

## Replacing the key

Create a new key on Groq, then tell Claude "replace my Groq key". It opens the file, you paste the
new key over the old one, and it checks it again. Delete the old key on Groq.
