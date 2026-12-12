---
name: ux-skill
description: >-
  Use when designing, building, redesigning, or auditing any website, landing
  page, or dashboard UI to apply Laith0003/ux-skill's 7-axis design synthesis,
  dashboard density rules, and 152 anti-AI-slop rules.
---
# UX Skill (Laith0003/ux-skill Design Intelligence Engine)

Use this skill whenever designing, building, auditing, refactoring, or polishing any web UI, landing page, dashboard, or component so the output reads as senior-designer craft rather than AI-generated slop.

## Installed CLI & Engine Location

The `uxskill` CLI is **optional**. It comes from the upstream [Laith0003/ux-skill](https://github.com/Laith0003/ux-skill) repository; install it locally if you want the Python engine (`recommend` / `synthesize` for a deterministic 7-axis design system, `lint` / `evolve` for the 152-rule anti-AI-slop linter and responsive gates on HTML/JSX/TSX/CSS).

This monorepo does not include that engine or machine-specific install paths. **The hard rules in the next section apply with or without the CLI.** Enforce them in design and code review. If you do install the upstream repo, its reference docs (anti-slop catalog, dashboard density, responsive and mobile-first, refactor workflow) live under that project's `references/` tree.

## Hard Anti-Slop & UX Rules (Always Enforce)
1. **Specificity & Restraint Over Decoration**:
   - One restrained primary accent color (used only on primary CTAs, active states, and focus rings). Neutral off-black (`#0a0a0a` / `#0B0F17`) or warm off-white (`#FAFAF8`) surfaces, never pure `#000000` or `#FFFFFF` slabs.
   - No purple-to-blue AI gradients, no neon outer glows, no multi-stop rainbow gradients, and no decorative floating blobs.
   - Replace heavy card-in-card boxing and multi-badge pill clutter with hairline dividers (`border-t`, `divide-y`), clean negative space, and progressive disclosure (tabs, segmented controls, or expandable drawers for secondary details).
2. **Typography & Numeric Discipline**:
   - Sentence case on headlines (never Title Case Across Every Word).
   - Tight display tracking (`-0.01em` to `-0.03em`), comfortable body copy (`max-w-[65ch]`), and tracked uppercase eyebrows (`+0.05em` to `+0.10em`, 10-12px) only for genuine category labels.
   - Mandatory `font-mono` + `tabular-nums` on every numeric readout, coordinate, wind speed, heading, frequency, price, and table column. No serifs on dashboards or software tools.
3. **Layout & Mobile-First Correctness**:
   - Zero horizontal scroll at 360-390px (`document.documentElement.scrollWidth <= window.innerWidth`).
   - Nav stays on a single row at 360px and short labels/CTAs never wrap (`white-space: nowrap` with responsive sizing).
   - No generic 3-equal-card feature rows; use asymmetric splits (7/5 or 60/40), bento layouts, or hairline-divided lists.
   - Never use `h-screen` (use `min-h-[100dvh]`).
4. **Content & Voice Honesty**:
   - Zero emojis as UI icons, zero filler verbs ("Elevate", "Seamless", "Unleash", "Next-Gen"), zero fake stats or placeholder names, and zero em dashes if forbidden by project rules.
   - Always ship all 4 states for interactive/data views (loading skeleton, empty state with guidance, inline error with fix, and default/live state).