# Icon drawing

A Claude skill that draws and reviews SVG stroke icons in your style. It checks every drawing as geometry and as an image before you see it.

<img src="docs/xray.png" width="340" alt="X-ray of a flag icon: lines, arcs, joins, safe zone and 1×, 2×, 3× previews">

## Commands

| Command | Result |
|---|---|
| `/create-icon flag, bell --style m-24` | New icons, then a voting page |
| `/review-icons icons/` | Table of issues per icon |
| `/xray icons/` | Construction view with safe zones, keylines and centres |
| `/icon-studio icons/ --before old/` | Old vs new, Good/Bad and comments |

Or just ask: "make me an icon for export".

## Styles

| Style | Grid | Stroke |
|---|---|---|
| `s-16` | 16 | 1.4 |
| `m-24` | 24 | 1.6 |
| `l-32` | 32 | 1.6 |

Change the stroke with `--stroke`. Have your own set? Share the stroke SVGs and Claude learns their style.

## Install

**Claude Code**

```bash
git clone https://github.com/plyuto-lgtm/icon-drawing-skill
```

```bash
claude --plugin-dir ./icon-drawing-skill
```

**claude.ai:** zip `skills/icon-drawing/` and upload it as a skill. Commands work as plain requests.

**Requires** Python 3:

```bash
pip install numpy scipy pillow svgpathtools
```

## How it works

1. **Think:** neighbours, idea, composition.
2. **Draw:** named parts in SVG.
3. **Check:** safe zone, balance, size, cuts. Three rounds at most.
4. **Vote:** your feedback comes back to Claude. Approved icons stay frozen.

In claude.ai, votes are saved on the page. Elsewhere, press **Export feedback** and paste the result into the chat.

## Inside

```
commands/                the four slash commands
skills/icon-drawing/
  SKILL.md               workflow
  references/            rule card, full rules, composition, SVG format, batches
  scripts/               check, x-ray and studio tools
  styles/                S, M, L
```
