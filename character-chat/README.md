# Character Chat

A WhatsApp-style app for chatting with characters you create, using Pollinations
language models. Characters can send photos of themselves, generated with Z-Image
from their saved appearance plus a scene the model writes from the conversation.
"Meet up" switches to an in-person view: you talk over a full-length photo of the
character, and the photo is regenerated from the conversation every two replies.
In-person photos use Seedream 5.5 Uncensored on Wiro (profile picture as the face reference) when `WIRO_API_KEY` and
`WIRO_API_SECRET` are set (local `.env`, Netlify env vars); otherwise Pollinations Z-Image.
Characters also speak first: after 45-90s of quiet in person, 3-7 minutes when
texting, or when you reopen a chat after 3+ hours away (at most 2 unanswered in a row).
Every 10 messages (and after each meet-up) the character's memory, relationship and
tendencies are updated from the conversation (`/api/learn`).

- `lib/api.mjs`: the API (web Request/Response). Holds the Pollinations key, builds each
  character's instructions, streams replies, generates photos and stores them on
  `media.pollinations.ai`.
- `netlify/functions/api.mjs`: runs the API on Netlify, saving characters, settings and
  conversations in Netlify Blobs (store `character-chat`).
- `server.mjs`: runs it locally, saving to `./data`.
- `public/index.html`: the whole interface.

## Run locally

```bash
npm install
cp .env.example .env   # then put your sk_ key in POLLINATIONS_KEY
npm start              # http://localhost:3000
```

## Deploy

Netlify project `character-chat`, deployed from this folder. Set `POLLINATIONS_KEY` in the
project's environment variables.

## Voice notes, map mode and the bank

- **Voice notes:** while texting, characters sometimes send a voice note (ElevenLabs speech through Pollinations, `/api/voice`). Choose each character's voice in their profile. When you meet in person, 🔊 reads their replies aloud.
- **Chat photos** use the character's avatar as a face reference on Wiro when the keys are set.
- **Gallery slideshow:** tap ▶ Slideshow in a character's gallery.
- **Map of Auckland** (🗺️, or 🤝 Meet up): meet characters at places, which costs money from your bank account. Quests unlock more places and pay bonuses. Pay day adds $60 a day. Newmarket and Commercial Bay sell outfits for characters or for you, and characters know what they and you are wearing. All of this is saved in one `game` document (`/api/game`), and the rules are in `public/game.js`.
- **Homes:** set your address and describe your home in Settings, and do the same for each character in their profile. Addresses are looked up on OpenStreetMap (Nominatim) from the browser. If one isn't found, its pin waits near the city centre until you use 📍 Move pin. Visiting a home or inviting someone over is free, and characters know where you both live.
