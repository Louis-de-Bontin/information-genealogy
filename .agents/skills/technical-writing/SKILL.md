---
name: technical-writing
description: Short docs-style note for READMEs, DECISIONS.md, folder READMEs, PR descriptions and commit messages. Use when writing or reviewing any prose in the repo.
---

# Technical writing (short version)

Write so a tired engineer understands on the first read.

- Cut every word that does no work. Use "use", not "utilize".
- Write the real file, flag or command name, not a description of it.
- One document, one mode: tutorial, how-to, reference or explanation. Split and link instead of mixing.
- Instructions are commands, one per sentence, condition first. Warnings go before the step they guard.
- Name each thing one way everywhere (node, edge, mention, claim).
- Specific beats vague. Not "schema changes can cause issues" but "a column rename fails the build".
- No em dashes, no filler, no "simply" or "easy" in a procedure.
- PR description: what changed, why, how to check, in under a minute of reading. Link logs, do not paste them.
- Every count or path claim must be true at the commit that lands it.

Decision entries in `DECISIONS.md` use: decision, why, owner, revisit trigger. Never rewrite a past entry. Supersede it with a new dated entry.

Source: adapted from the pstack technical-writing skill (Diataxis, Google developer style, ASD-STE100 rules).
