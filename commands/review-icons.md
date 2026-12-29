---
description: Check icons against the rules and show a comparison table (one row per icon, one column per rule area)
argument-hint: <svg files or folder> [--style s-16|m-24|l-32] [--stroke W]
---

Use the icon-drawing skill. Review these icons: $ARGUMENTS

1. Pick the style. If the user named one, use `${CLAUDE_PLUGIN_ROOT}/skills/icon-drawing/styles/<name>.json`. Otherwise use the grid of the files (16 → s-16, 24 → m-24, 32 → l-32). Pass `--stroke` when the icons' stroke differs from the style's.
2. Run `python3 ${CLAUDE_PLUGIN_ROOT}/skills/icon-drawing/scripts/icon.py review <files> --style <style> [--stroke W] -o review.html`.
3. Put the markdown table it prints in your reply. Under it, name the 2–3 icons that most need work, each with its rule ID (from references/card.md) and the fix in one line.
4. Look at `icon.py xray ... -o xray.html` (its PNG) before you judge anything by eye. A `safeline` error is always a fix, never a judgement call.
5. Offer the HTML table (review.html) and the icon studio, for when the user wants to keep the table or vote on the icons.
