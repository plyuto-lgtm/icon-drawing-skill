# icon-drawing-skill

A Claude skill and plugin for drawing, checking, reviewing and judging SVG stroke icons so they match a given style. It goes from an icon name to named parts, draws them, and reads the drawing back as text and as an image (the "x-ray"), so no icon is drawn blind. A studio page collects the designer's verdicts and brings them back to Claude.

## Commands

| Command | What it does |
|---|---|
| `/review-icons` | Checks icons against the rules: one row per icon and one column per rule area (safe line, build, size, detail, curves, cuts, badge, arrows, dots, balance). Each cell is ✓ or the worst finding with its rule ID. |
| `/xray` | Shows icons with their x-ray (lines, arcs, joins, safe zones, keylines, bounds, centres) and a legend, with a 1×/2×/4× size toggle and notes per icon. |
| `/create-icon` | Draws new icons by the full workflow: THINK steps, composition plan, draw, check (3 rounds at most), critic pass. It ends in the studio. |
| `/icon-studio` | Opens a page for judging icons: each new icon beside its old version, 1×/2×/4×, x-ray toggle, dark mode, Good/Bad and a comment per icon. The feedback goes back to Claude (see below). |

The skill also triggers on its own whenever the work is about icons: "make an icon for X", a list of icon names, pasted SVG, a Figma link to icons, "why does this look off-centre?".

## Styles

| | Grid | Usual stroke | File |
|---|---|---|---|
| S | 16 | 1.4 | `styles/s-16.json` |
| M | 24 | 1.6 | `styles/m-24.json` |
| L | 32 | 1.6 | `styles/l-32.json` |

Stroke is variable: pass `--stroke W` to any command. The stroke-based limits (gaps, openings, safe zone) follow it; sizes stay. To learn the exact style of an existing set, run `icon.py profile <reference icons>`.

## How the studio feedback reaches Claude

- **In claude.ai:** Claude publishes the studio as an artifact with a database. Votes and comments are saved to the collection `studio` as the designer clicks, and Claude reads them back when the designer says "done".
- **Anywhere else:** votes are kept in the browser. **Export feedback** copies them and downloads `feedback-<session>.json`; paste or attach it in the chat, and Claude reads it with `icon.py feedback`.
- Each vote stores a hash of the icon it judged. If the icon is redrawn afterwards, the vote shows as stale, so it is never applied to the wrong drawing.

## Hard rules the tool enforces

- **Safe line:** every stroke keeps half a stroke of clear space. Ink may come closer only if it is one continuous drawing turning no sharper than 40°, or within 1.5 strokes of a join or sharp tip. It is measured exactly on the centrelines (`safeline.py`). `check`, `make`, `xray` and `studio` refuse a breach.
- **Rounds:** `make` allows 3 rounds per icon file within 30 minutes.
- **Approved icons are frozen:** once an icon is voted good, later runs reuse it as it is (KEEP-1 to KEEP-3 in the rule card).

## Layout

```
.claude-plugin/plugin.json      plugin manifest (Claude Code)
commands/                       /review-icons, /xray, /create-icon, /icon-studio
skills/icon-drawing/
  SKILL.md                      workflow, triggers, commands, styles
  references/card.md            one-page rule card: ID / WHEN / → DO, THINK steps, finding → rule table
  references/rules.md           the full rules, with reasons
  references/composition.md     composition and balance notes
  references/svg.md             SVG format
  references/batch.md           batches, agents, set memory
  scripts/icon.py               profile, check, review, xray, studio, feedback, make, balance, clip, soften, ...
  scripts/safeline.py           exact safe-line gate
  scripts/studio.py             studio page and review table
  styles/                       s-16, m-24, l-32
```

## Install

- **Claude Code:** add this repo as a plugin (marketplace or local path). The commands and the skill load together.
- **claude.ai:** zip `skills/icon-drawing/` and upload it as a skill. In claude.ai, the commands work as plain requests ("review these icons", "icon studio for …").
- **Requirements:** Python 3 with `numpy scipy pillow svgpathtools`.

```bash
pip install numpy scipy pillow svgpathtools
python3 skills/icon-drawing/scripts/icon.py review icons/*.svg --style skills/icon-drawing/styles/m-24.json
```
