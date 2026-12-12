# Skills pack

Skills for coding agents and humans on this repo. Each folder has a `SKILL.md` (Agent Skills format: `name` matches the folder, `description` says when to use it). Agents load a skill when its description matches the task. Humans can read them as short how-tos.

## Where agents read them

- `.agents/skills/` is the source of truth. Cursor reads project skills from `.agents/skills/` and `.cursor/skills/` (checked at https://cursor.com/docs/skills on 12 Dec 2026). So no `.cursor/skills` copy exists. A copy would list every skill twice.
- Claude Code reads `.claude/skills/`. `.claude/skills` is a symlink to `../.agents/skills`. FastAPI's docs confirm `.agents/skills` for Codex and most agents and `.claude/skills` for Claude Code (https://fastapi.tiangolo.com/ai-development/). On Windows, run `git config core.symlinks true` or copy the folder.
- The Agent Skills format: https://github.com/agentskills/agentskills

## Which skills each role loads

| Role | Load |
|---|---|
| 1 Frontend | `reactflow-provenance-graph`, `react-best-practices`, `typescript-best-practices`, `ux-skill`, `convex`, `convex-graph-schema`, `convex-design`, `convex-reviewer`, `convex-env`, `convex-seed`, `convex-docs`, `convex-expert`, `convex-deploy-guard`, `vercel-cli`, `playback-contract`, `offline-demo-mode` |
| 2 Data engineer | `exa-snapshot`, `build-with-exa`, `exa-layer-contract`, `offline-demo-mode` |
| 3 AI layer | `grok-llm-judge`, `playback-contract`, `exa-layer-contract`, `fastapi` and `vercel-functions` (backend glue), `offline-demo-mode` |
| 4 PM | `offline-demo-mode`, `elevenlabs-narration`, `elevenlabs-text-to-speech`, `playback-contract`, `technical-writing`, `unslop` (pitch script and docs) |
| Everyone | `technical-writing` for any doc, PR or commit message; `unslop` for docs and UI copy |
| Reference only | `appllama-app-design-skill` (Expo / React Native; our app is web, not mobile native) |

## Inventory

### Project skills (written for this repo)

| Skill | Purpose |
|---|---|
| `playback-contract` | InvestigationPlayback types, validators, fixtures, `npm run validate`. |
| `exa-layer-contract` | The Data to AI handoff shape and how it maps into nodes. |
| `exa-snapshot` | Exa plan limits, costs, caching and the Snapshot ledger rules. |
| `offline-demo-mode` | How cached mode works. The invariants that must not break. |
| `grok-llm-judge` | Grok extraction and judge prompts, structured output, caching. |
| `reactflow-provenance-graph` | React Flow plus dagre graph, node and edge mapping, diff panel. |
| `convex-graph-schema` | Convex tables vs the contract, streaming, limits. |
| `elevenlabs-narration` | The single pre-generated narration mp3. |
| `ux-skill` | Web dashboard and landing anti-slop rules (Laith0003/ux-skill; CLI optional). |

### Official skills, copied (one rename noted)

| Skill | Source |
|---|---|
| `build-with-exa` (SKILL.md plus 13 references, includes Snapshot) | https://github.com/exa-labs/agent-skills/tree/main/skills/build-with-exa (MIT, Exa Labs) |
| `elevenlabs-text-to-speech` (only the `name` field changed, from `text-to-speech`, to match the folder) | https://github.com/elevenlabs/skills/tree/main/text-to-speech (MIT, ElevenLabs) |
| `fastapi` | Bundled in the FastAPI package (`fastapi/.agents/skills/fastapi`, wheel 0.168.0). Install or update: `uvx library-skills install --skill fastapi --yes`. https://fastapi.tiangolo.com/ai-development/ |
| `convex`, `convex-design`, `convex-reviewer`, `convex-deploy-guard`, `convex-env`, `convex-seed`, `convex-docs`, `convex-expert` | https://github.com/convex/agent-skills/tree/main/skills . Docs: https://docs.convex.dev/ai/agent-skills . Install more: `npx skills add convex/agent-skills` |

### Adapted skills (condensed, other-project content removed)

| Skill | Adapted from |
|---|---|
| `react-best-practices` | Vercel's react-best-practices, https://github.com/vercel-labs/agent-skills (Next.js rules dropped, React Flow rules added) |
| `typescript-best-practices` | pstack typescript-best-practices (references to other skills removed) |
| `vercel-cli` | Vercel CLI skill (deployment and env references), condensed with repo rules |
| `vercel-functions` | Vercel Functions skill and `docs/stack/vercel-deploy.md`, limited to FastAPI and limits |
| `technical-writing` | pstack technical-writing, cut to a short note |
| `unslop` | pstack unslop (AI writing patterns to cut). |
| `ux-skill` | Laith0003/ux-skill (hard rules vendored; CLI section adapted for this repo). |
| `appllama-app-design-skill` (reference only) | Appllama (appllama.io), MIT v1.3.0. Mobile native patterns; not the primary stack here. |

## Not included, on purpose

- `ai-sdk` (Vercel AI SDK): the LLM calls run server-side in Python through the OpenAI SDK or `xai-sdk`. The frontend makes no LLM calls. Add it only if the team moves Grok calls into Next.js or Convex actions.
- `exa-best-practices` (Cursor plugin): it covers the Exa MCP tools for chat, not API code. `build-with-exa` and `exa-snapshot` cover the code.
- Other official skills worth knowing, not copied: Exa `exa-search`, `exa-contents`, `company-research` (https://github.com/exa-labs/agent-skills), ElevenLabs `agents`, `speech-to-text`, `sound-effects` (https://github.com/elevenlabs/skills), the other Convex skills (`convex-crons`, `convex-test`, `convex-verify` and more at https://github.com/convex/agent-skills), and Vercel's `web-design-guidelines` and `composition-patterns` (https://github.com/vercel-labs/agent-skills).

## Gaps and community options

- No official React Flow (xyflow) skill exists. xyflow says it tried agent skills and found them of little help. It publishes docs indexes for agents instead: https://reactflow.dev/llms.txt , `/llms-medium.txt` and `/llms-full.txt` (https://xyflow.com/blog/llms-txt-agent-skills-ai-development). Community skill, not vendored: https://github.com/framara/react-flow-skill (MIT, `npx skills add framara/react-flow-skill`). Review it before installing.
- Official Exa and ElevenLabs skills do not cover this project's rules (ledger, caching, one narration). The project skills above do.

## Adding or changing a skill

1. One folder, one `SKILL.md`, `name` equal to the folder name. Keep the description to when to use it.
2. Keep it generic to this repo. No secrets, no personal paths, no other projects.
3. Copied official skills stay unchanged so they can be updated from source. Put project rules in a project skill.
4. PR with the PM as reviewer. Skills are shared rules, so treat them like docs.
