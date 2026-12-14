# 🔗 Square Piper TTS
## Host a Text-to-Speech API for Your Bot on Square Cloud ☁️

> 🌐 Give your Discord bot a voice: send a text, get natural speech back as a WAV file, from your own server on Square Cloud. Powered by [Piper](https://github.com/OHF-Voice/piper1-gpl), which runs on the CPU with no paid API.

---

## 🚀 How to host this project on Square Cloud

New to Square Cloud? Follow these steps in order. You will create an account, choose a plan and upload a ready-made zip: no coding needed.

> 💡 **Installing from the template catalog in the Square Cloud dashboard?** The dashboard generates the API key for you and shows it once at the end of the installation: save it. The steps below are for uploading the `project.zip` yourself.

### 1️⃣ Create your Square Cloud account

Sign up on the [Square Cloud signup page](https://squarecloud.app/en/signup) with your email.

### 2️⃣ Choose a plan

Hosting on Square Cloud requires an active plan, and the upload in step 4 asks for one, so choose it now.

Piper TTS runs in **512 MB of RAM**: the **[Hobby plan](https://squarecloud.app/en/pricing)** runs it. Compare every plan and its price on the [pricing page](https://squarecloud.app/en/pricing).

### 3️⃣ Download the project

Download **`project.zip`** from the [latest release](https://github.com/squarecloud-education/piper-web/releases/latest). This is the file you upload in the next step: you don't need to extract it.

### 4️⃣ Upload it to Square Cloud

1. Open the [Square Cloud upload page](https://squarecloud.app/en/dashboard/new).
2. Select the **zip** option and send the `project.zip` you downloaded.
3. Select **Web Publication** and choose a subdomain, for example `my-piper`. Your API will be at `https://my-piper.squareweb.app`.
4. Open **Advanced configuration** and set the environment variable `PIPER_API_KEY` to your own random key, 32 characters or more (for example, the output of `openssl rand -hex 32`). Piper TTS does not start without it, and anyone who has it can use your server.
5. Click **Deploy**.

![Uploading a project to Square Cloud](https://cdn.squarecloud.app/docs/articles/dashboard/uploading.gif)

On the first start the app downloads its voice (about 60 MB), so give it a minute. `https://my-piper.squareweb.app/health` answers `{"status": "healthy"}` when it's ready.

---

## 🔊 Use it from your bot

`POST /synthesize` with your key and a JSON body returns the speech as `audio/wav`:

```bash
curl -X POST https://my-piper.squareweb.app/synthesize \
  -H "Authorization: Bearer YOUR_PIPER_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"text": "Olá! Eu sou o seu bot."}' \
  --output speech.wav
```

| Field | Required | What it does |
| --- | --- | --- |
| `text` | yes | What to say, up to 1,000 characters (`PIPER_MAX_CHARS` changes the limit). |
| `length_scale` | no | Speed, from `0.5` (faster) to `2` (slower). Default `1`. |
| `speaker_id` | no | For voices with more than one speaker. |

`GET /info` (with the key) tells the voice, its sample rate and its number of speakers. A missing or wrong key gets `401`, an invalid body `400` with the reason.

**discord.py**, playing the speech in a voice channel (the bot needs `discord.py[voice]` and FFmpeg, which Square Cloud already has):

```python
import io, os
import aiohttp, discord

async def speak(voice_client: discord.VoiceClient, text: str):
    async with aiohttp.ClientSession() as session:
        async with session.post(
            f"{os.environ['PIPER_URL']}/synthesize",
            json={"text": text},
            headers={"Authorization": f"Bearer {os.environ['PIPER_API_KEY']}"},
        ) as response:
            response.raise_for_status()
            audio = await response.read()
    voice_client.play(discord.FFmpegPCMAudio(io.BytesIO(audio), pipe=True))
```

**discord.js** with `@discordjs/voice`:

```js
const { Readable } = require("node:stream");
const { createAudioResource } = require("@discordjs/voice");

async function speak(player, text) {
  const response = await fetch(`${process.env.PIPER_URL}/synthesize`, {
    method: "POST",
    headers: { Authorization: `Bearer ${process.env.PIPER_API_KEY}`, "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
  });
  if (!response.ok) throw new Error(`Piper answered ${response.status}`);
  player.play(createAudioResource(Readable.from(Buffer.from(await response.arrayBuffer()))));
}
```

---

## 🗣️ Change the voice

The default voice is `pt_BR-faber-medium` (Brazilian Portuguese). To use another one, set `PIPER_VOICE` to any voice from [Piper's voice list](https://huggingface.co/rhasspy/piper-voices) and restart the app, for example `en_US-lessac-medium`, `es_ES-davefx-medium` or `de_DE-thorsten-medium`. The new voice is downloaded on that start. Each voice has its own license: check its `MODEL_CARD` in the list.

---

## 📦 What's inside

- `main.py`, a small HTTP server with an API key in front of **Piper 1.9**. It loads one voice once and synthesizes one text at a time.
- `requirements.txt`, every Python package pinned.
- `.squarecloud/.env`, the voice and the key variables.
- `squarecloud.app`, the Square Cloud configuration file.

---

## 📚 About the project

The goal of this project is to let you host a private text-to-speech server on Square Cloud, so your bots can talk without a paid API. Piper is open source under the GPL-3.0, and so is this project.

---

🙋‍♂️ **Questions or suggestions?** Contact [Square Cloud Support](https://squarecloud.app/sac) or open an issue in this repository!

---

## 🙏 Credits

Maintained by [@JoaoOtavioS](https://github.com/JoaoOtavioS) on GitHub.
