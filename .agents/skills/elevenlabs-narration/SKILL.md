---
name: elevenlabs-narration
description: Generate the single pre-recorded ElevenLabs narration mp3 for the cached demo. Use when writing the narration script, generating or replacing the audio file, or wiring playback. PM owns it. Pair with the elevenlabs-text-to-speech skill.
---

# ElevenLabs narration (PM role)

Decision D7: one narration of about 30 s, generated ahead of time. No ElevenLabs call at runtime. This earns the ElevenLabs sponsor angle at low risk.

## Steps

1. Write the script in `docs/narration.md` from the cached graph facts only (origin source and date, number of mentions, the named mutation). Every sentence must be true of `data/cache/demo-graph.json`. Short sentences, spoken style.
2. Generate once with the `elevenlabs-text-to-speech` skill (Python or JS SDK, `ELEVENLABS_API_KEY` from env). Save to `frontend/public/narration.mp3`. Commit the mp3, not the key.
3. Play it in the frontend with a plain `<audio>` element, triggered by a button or by the "origin found" step. Never autoplay on load (browsers block it).
4. Re-generate only when the cached graph changes. Note the voice id and model in the script file header.

## Facts

- Auth header `xi-api-key`. Keys are secrets and never go to the client.
- TTS: `POST https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128`. The official skill defaults to model `eleven_v4`. The older `eleven_multilingual_v2` is the "most stable on long-form". Pick one, test the audio, and record it.
- Pricing and free credits are not verified in this repo. Check the account before generating many takes.

## Never

- Never call ElevenLabs from the browser or from the demo path.
- Never narrate a claim the graph does not show.
