---
description: Draw new icons by the full workflow (think, plan, draw, check, critic) and open the studio for a verdict
argument-hint: <icon names or descriptions> [--style s-16|m-24|l-32] [--stroke W]
---

Use the icon-drawing skill. Create these icons: $ARGUMENTS

1. **Style.** Use the style the user named. Without one, ask in one short question: S (16, stroke 1.4), M (24, 1.6) or L (32, 1.6). The stroke can be changed with `--stroke`. If the user has reference icons, profile them instead (`icon.py profile`).
2. **Read** `${CLAUDE_PLUGIN_ROOT}/skills/icon-drawing/references/card.md`, the THINK steps above all. Approved icons are frozen (KEEP-1): reuse them and never redraw them.
3. **Per icon, before drawing:** neighbours, associations, shape in words, levels, a composition plan as numbers, and the set check (card, THINK 1–6).
4. **Draw** all icons in one generator script. Then run `python3 ${CLAUDE_PLUGIN_ROOT}/skills/icon-drawing/scripts/icon.py make <files> --style <style> [--stroke W] -o sheet.png` and look at the sheet. That is one round; three rounds at most.
5. **Critic pass** (card, THINK "before shipping"): write the `[critic]` lines into each `<desc>`. Nothing with a `safeline` error ships.
6. **More than ~4 icons:** use the two-stage workflow in `${CLAUDE_PLUGIN_ROOT}/skills/icon-drawing/references/batch.md`. One agent designs the shared parts and 2–3 anchors, then parallel groups of about 4 reuse them. Check the whole set together at the end.
7. **Finish with /icon-studio** on the new icons, with `--before` pointing at the old versions for reworks, so the user can vote.
