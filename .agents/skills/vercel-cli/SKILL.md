---
name: vercel-cli
description: Deploy the `frontend/` to Vercel and manage env vars with the Vercel CLI. Use for preview and production deploys, env vars, logs, and checking a deployment. Never deploy to production or change env vars without the PM's go.
---

# Vercel CLI (frontend role)

Condensed from the Vercel CLI skill. Docs: https://vercel.com/docs/cli

## Rules for this repo

- Only the Frontend role deploys. The PM approves any production deploy and any new Vercel project.
- Link once from `frontend/`: `vercel link`. Do not commit `.vercel/`.
- Git integration gives a preview URL per PR. Prefer it over manual deploys.
- Client env vars need the `VITE_` prefix and are public. Keys never go there.
- Do not disable deployment protection. Use `vercel curl <path> --deployment <url>` to test a protected preview.

## Commands

```bash
vercel                       # preview deploy
vercel --prod                # production deploy (needs PM go)
vercel deploy . --target preview --force   # fresh build from local checkout
vercel logs <deployment-url> # runtime logs
vercel env ls                # names and targets only
vercel env add VITE_CONVEX_URL production   # environment is a positional argument, not a flag
vercel env pull              # writes .env.local (already gitignored)
vercel promote <url>         # move a checked preview to production
vercel rollback <url>        # revert
```

In agent mode `env add` needs `--value` or stdin. Never paste a secret into chat or a command line you log. Pipe it from a file or a password manager.

## SPA setup

- Vite: add `vercel.json` with the rewrite `{"source": "/(.*)", "destination": "/index.html"}` so deep links work.
- Serve the cached demo graph and the narration mp3 as static files from `frontend/public/`. Do not bundle them into a function.
- Convex on Vercel: build command `npx convex deploy --cmd 'npm run build'` with a production deploy key set in Vercel. Name the target deployment and get a yes before a production deploy.

## Check after deploy

1. Open the preview URL with the network throttled. The cached demo path must render.
2. Hard-refresh a deep link. It must not 404.
3. Confirm no key appears in the built JS (`grep -r "xai-\|sk_" dist` finds nothing).

Source: Vercel CLI skill (deployment, environment-variables references) and https://vercel.com/docs/frameworks/frontend/vite
