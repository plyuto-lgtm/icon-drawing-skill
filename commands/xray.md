---
description: Show icons with their x-ray (lines, arcs, joins, safe zones, keylines, centres) and a legend
argument-hint: <svg files or folder> [--style s-16|m-24|l-32] [--stroke W]
---

Use the icon-drawing skill. X-ray these icons: $ARGUMENTS

1. Pick the style as in /review-icons (named style, or by grid: 16 → s-16, 24 → m-24, 32 → l-32; `--stroke` when it differs).
2. Run `python3 ${CLAUDE_PLUGIN_ROOT}/skills/icon-drawing/scripts/icon.py xray <files> --style <style> [--stroke W] -o xray.html`. This writes xray.html for the user and xray.png for you.
3. Open xray.png and look before you say anything about the icons.
4. Give the user the page: publish it as an artifact where you can, otherwise send the file. The page opens as plain icons. Its X-ray toggle shows the construction and the legend, and clicking an icon opens its notes.
5. If the command prints BLOCKED, some icons break the safe line. Say which ones and offer to fix them. Don't publish a forced page.
