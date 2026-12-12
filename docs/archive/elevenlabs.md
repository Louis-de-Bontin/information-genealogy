# ElevenLabs (retired)

**Not used** (D14). Archived from `docs/stack/elevenlabs.md`.

---

The chat names ElevenLabs only as a sponsor for bonus points and as an "optional voice layer that narrates the ancestry". It is a real option, not a requirement.

## What it adds
A spoken narration of the provenance ("This claim first appeared in [source] on [date], then mutated in these three articles...") to support the ElevenLabs sponsor nomination. Pre-generate the audio for the cached demo so playback needs no live call (judgment).

## API basics (verified 12 Dec 2026)
- Auth: header `xi-api-key: $ELEVENLABS_API_KEY`. Keys are secrets; never expose them client-side. Single-use tokens exist for some client-side cases.
- Text to speech: `POST https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128`, JSON body `{"text": "...", "model_id": "eleven_multilingual_v2"}`. Returns audio. `model_id` defaults to `eleven_multilingual_v2`.
- SDKs: Python `elevenlabs` (`from elevenlabs.client import ElevenLabs`), JS `@elevenlabs/elevenlabs-js` (`ElevenLabsClient`).
- TTS models listed: Eleven v4 (100,000 char limit), Eleven v4 Turbo, Eleven v3 (5,000 char limit), Eleven v3 Conversational, Multilingual v2 (10,000 char limit, "Most stable on long-form generations"), Flash v2.5 (40,000 char limit, "50% lower price per character for API generations").
- Pricing and free-tier credits: not checked (unverified).
- Sources: https://elevenlabs.io/docs/api-reference/text-to-speech/convert , https://elevenlabs.io/docs/api-reference/authentication , https://elevenlabs.io/docs/overview/models