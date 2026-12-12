---
name: elevenlabs-narration
description: Generate the single pre-recorded ElevenLabs narration mp3 for the cached demo. Use when writing the narration script, generating or replacing the audio file, or wiring playback. PM owns it. Pair with the elevenlabs-text-to-speech skill.
---

# ElevenLabs narration (PM role)

Decision D7: one narration of about 30 s, generated ahead of time. No ElevenLabs call at runtime.

## Steps

1. Write the script in `docs/narration.md` from `contracts/fixtures/demo-claim.ts` facts only (upstream placeholder, Mario post as amplifier, wording_changed milestone, unresolved conclusion). Short spoken sentences.
2. Generate once with `elevenlabs-text-to-speech` (`ELEVENLABS_API_KEY` server-side). Save to `frontend/public/narration.mp3`.
3. Trigger from a button; do not autoplay on load.

## Never

- No runtime ElevenLabs on the demo path.
- Do not attribute real reporting to placeholder excerpts.