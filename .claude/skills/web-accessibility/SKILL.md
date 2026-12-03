---
name: web-accessibility
description: Build, audit and fix web accessibility (WCAG 2.2 AA and the French RGAA 4.1), including 3D/WebGL/Three.js scenes. Use this whenever you build or review any web page, component or site, review a pull request that touches UI, prepare a site for a jury or hand-in, or the user mentions accessibility, a11y, accessible, accessibilité, RGAA, WCAG, screen reader, keyboard navigation, contrast, alt text, reduced motion, or "open to all". Also use it for any Three.js / canvas / 3D scene that people must be able to use, and for the Nuit de l'Info museum project, even if accessibility isn't named.
---

# Web accessibility

Goal: a site that blind, keyboard-only, motion-sensitive and low-end-device users can fully use, and that a French jury checking RGAA will score well. Accessibility is cheapest when built in from the first component, so apply the patterns while building, then audit.

## Workflow

1. **While building**, use the ready patterns in `references/fix-patterns.md` (skip link, focus styles, dialogs, forms, live regions, reduced motion). Prefer native HTML elements (`<button>`, `<a>`, `<dialog>`, `<label>`): they come with keyboard and screen-reader support for free, while a `<div onclick>` needs five extra fixes.
2. **3D / canvas content**: read `references/3d.md` before writing the scene. A canvas is one opaque image to assistive tech, so it needs the parallel-DOM approach described there.
3. **Audit a running page** (local dev server or deployed URL):
   ```bash
   node ~/.claude/skills/web-accessibility/scripts/audit.mjs <url> [more urls...]
   ```
   It runs axe-core (WCAG 2.0–2.2 A/AA rules) in headless Chromium plus a keyboard Tab walk that flags missing focus styles and focus traps. Exit code 1 means critical/serious issues. First run on a new machine: `cd ~/.claude/skills/web-accessibility/scripts && npm install` (and `npx playwright install chromium` if Chromium is missing).
4. **Manual checks** the script cannot do (automated tools find roughly a third of real problems), from `references/checklist.md` → "Manual checks". At minimum: whole journey with keyboard only, zoom to 200%, phone width 320px, reduced motion on, and read a page with a screen reader (NVDA on Windows, VoiceOver on Mac/iOS) for the main journey.
5. **Report** using the format below, fix critical and serious first.

## Report format

Use this for audits and for PR review comments. Address the PR author by name when reviewing a PR so they know it's for them.

```
## Accessibility review — <page or PR> (<author>)
Verdict: ✅ OK to merge | ⚠️ Merge after fixes | ❌ Blocks merge

| # | Severity | Problem | Where | WCAG / RGAA | Fix |
|---|----------|---------|-------|-------------|-----|
| 1 | critical | Exhibit buttons have no name | `.exhibit-btn` (12×) | 4.1.2 / RGAA 7.1 | add `aria-label="Smartphone, 2007"` |

Manual checks still needed: <list>
```

Severity: **critical** = someone cannot complete the main journey (keyboard trap, unlabeled control, no alternative to 3D); **serious** = major barrier (contrast fails, missing alt on informative image, no focus style); **moderate/minor** = friction. Block a merge only for critical, or for serious issues on the main journey; otherwise approve with notes, because in a one-night hackathon unfinished work costs more than minor friction.

## References

- `references/checklist.md` — WCAG 2.2 AA criteria that matter for a web app, grouped by RGAA theme, plus manual checks.
- `references/fix-patterns.md` — copy-paste fixes (HTML/CSS/JS/React).
- `references/3d.md` — making a Three.js / WebGL scene accessible: two visit modes, keyboard, live descriptions, reduced motion, performance fallback.
