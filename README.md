# icon-drawing-skill

A Claude skill for drawing, checking and reviewing SVG stroke icons so they match a given icon style. It goes from an icon name to named parts, draws them, and reads the drawing back as text and as an image ("x-ray"), so no icon is drawn blind.

## What's inside

| Path | What it is |
|---|---|
| `SKILL.md` | The skill: workflow, the safe-zone gate, balance, composition, speed |
| `references/card.md` | One-page rule card. Every rule is written as `ID` WHEN situation → DO action, followed by the THINK steps (pre-flight and critic pass) and a table from check findings to rules. Agents read this first. |
| `references/rules.md` | The full rules, with reasons and examples |
| `references/composition.md` | Composition and balance notes |
| `scripts/icon.py` | The tool: `profile`, `check`, `xray`, `render`, `slot`, `balance`, `clip`, `soften`, `set`, `make`, `widen` |
| `scripts/safeline.py` | Exact safe-line gate (see below) |
| `styles/` | Style profiles: S (16 grid, stroke 1.4), M (16 grid, stroke 1.2), HUD (24 grid, stroke 1.4) |

## Quick start

```bash
pip install numpy scipy pillow svgpathtools
python3 scripts/icon.py make my-icon.svg --style styles/s-16.json -o sheet.png   # soften, balance, check, render
python3 scripts/icon.py xray icons/*.svg --style styles/s-16.json -o review.html # review page (refuses safe-zone breaches)
```

## Hard gates

- **Safe line:** every stroke keeps half a stroke of clear space around it (0.7 at stroke 1.4). Ink may come closer only if it is one continuous drawing turning no sharper than 40°, or within 1.5 strokes of a join or sharp tip. It is measured exactly on centerlines (`safeline.py`). `check`, `make` and `xray` all refuse a breach.
- **Rounds:** `make` allows 3 rounds per icon file within 30 minutes.
- **Approved icons are frozen:** once an icon is voted good, later runs reuse it as is (`KEEP-1`–`KEEP-3` in the card).
