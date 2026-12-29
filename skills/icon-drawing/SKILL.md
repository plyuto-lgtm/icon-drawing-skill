---
name: icon-drawing
description: "Draw, check, review and judge SVG stroke icons so they match the icon style in play. Use this skill automatically whenever the work touches an icon: drawing, designing, creating, redrawing, reworking, extending or fixing an icon or icon set; adding icons to an existing set; reviewing icons against rules or for consistency; checking optical balance, centering, safe zones or stroke spacing; analysing or profiling an icon style; showing icons for feedback; or \"x-ray\", \"review-icons\", \"create-icon\" or \"icon-studio\". Trigger it even when the user only says \"make me an icon for X\", names an icon, pastes SVG code, a Figma link to icons, or a list of icon names, and for any UI work that needs a new glyph. Don't use it for raster illustrations, photos or logos."
---

# Icon drawing

Icons drawn from coordinates alone come out wrong because nobody saw them. The **x-ray** is your eyes: it reads your SVG back as its atoms (lines, arcs, curves), how they join, how strokes meet, where the bounds and centers are, and draws all of that over the icon. Draw, x-ray, look, correct. There is no fixed style and no icon library here: work out the style from the situation, and drive the loop yourself.

Tool: `scripts/icon.py` (needs `numpy scipy pillow svgpathtools`; install any that are missing with pip).

| Read | When |
|---|---|
| [references/card.md](references/card.md) | always, before drawing: every rule and number, THINK steps, critic pass |
| [references/rules.md](references/rules.md) | a card line is unclear or a check finding points there |
| [references/composition.md](references/composition.md) | choosing a form or judging balance |
| [references/svg.md](references/svg.md) | writing the SVG |
| [references/batch.md](references/batch.md) | more than ~4 icons, agents, keeping a set consistent |

Agents that only draw read the card, not this file.

## Commands

The four commands below work as slash commands where this skill is installed as a plugin (`/review-icons`, `/xray`, `/create-icon`, `/icon-studio`), and as plain requests anywhere else ("review these icons", "icon studio for the drum set").

| Command | What it does | How |
|---|---|---|
| **review-icons** | Checks icons against the rules and shows a table: one row per icon, one column per rule area (safe line, build, size, detail, curves, cuts, badge, arrows, dots, balance), each cell ✓ or the worst finding with its rule ID. | `icon.py review <svgs> --style S -o review.html`: put the markdown table in the reply, publish the HTML when the user wants to keep it. Then name the 2–3 icons that most need work and why. |
| **xray** | Shows the user's icons with their x-ray: lines, arcs, joins, safe zones, keylines, bounds and centres, with a legend, a 1×/2×/4× toggle and per-icon notes. | `icon.py xray <svgs> --style S -o xray.html`. Publish the page (artifact) or send the file. It refuses icons that break the safe line; `--force` only for your own look. |
| **create-icon** | Draws new icons by the full workflow: THINK steps, composition plan, draw, `make` (≤3 rounds), critic pass, then the studio for the user's verdict. | Follow sections 1–4 and the card's THINK steps. For more than ~4 icons use [references/batch.md](references/batch.md). Never redraw icons the user already approved (KEEP-1). End with icon-studio. |
| **icon-studio** | A page where the user judges icons: each icon beside its old version when it's a rework, 1×/2×/4×, x-ray toggle with legend, dark mode, Good/Bad (Better/Worse) and a comment per icon. The feedback comes back to you. | `icon.py studio <svgs> --style S [--before old_dir] --title T -o studio.html`. **In claude.ai:** publish it as an artifact, then declare its capabilities `{"db": {"rules": [{"path": "", "read": "view", "write": "interact"}]}, "downloads": true}` (the page uses `claude.use('db')` for votes and `claude.use('downloads')` for Export); read the votes with the artifact's `db_list` on collection `studio` (doc id `<session>__<icon>`, fields verdict, note, hash). **Elsewhere:** open the file; the user presses Export feedback and pastes or attaches the JSON; read it with `icon.py feedback <file>`. A vote whose hash no longer matches the icon is stale: the icon was redrawn after it. |

After feedback: bad icons are fixed (or their idea changed after two rejections, IDEA-4), good icons are frozen (KEEP-1), and every comment that states a rule goes into references/rules.md and the card.

## Styles

| Size | Grid | Stroke (usual) | File |
|---|---|---|---|
| S | 16 | 1.4 | `styles/s-16.json` |
| M | 24 | 1.6 | `styles/m-24.json` |
| L | 32 | 1.6 | `styles/l-32.json` |

Stroke is variable: a set can use another stroke on the same grid. Pass `--stroke 1.4` (or any width) to any command; the stroke-based limits (gaps, openings, safe zone, cut) follow it, the sizes stay. When the user has reference icons, `icon.py profile` learns their exact style instead.

```
python3 scripts/icon.py profile <svgs-or-dir> --name NAME -o style.json   # measure a style from icons
python3 scripts/icon.py profile --grid 20 --stroke 1.5 -o style.json      # no icons: start from two numbers
python3 scripts/icon.py xray <svgs-or-dir> --style style.json --drawn -o xray.html
    # prints the text report, writes xray.png (open it: your eyes) and xray.html (the user's review page)
python3 scripts/icon.py check <svgs> --style style.json --drawn           # text report only
python3 scripts/icon.py slot primary.svg --style style.json               # where a second icon would cut this icon least
python3 scripts/icon.py clip icon.svg                                     # complex second icon: end the primary's lines before it (no mask)
python3 scripts/icon.py soften icon.svg --r 0.75                          # round acute angles 0.5-1px (soap shape); crossings stay sharp
python3 scripts/icon.py balance <svgs> --by bounds|trimmed|rubber|primary|symmetric   # move the icon so that center sits on the frame center
python3 scripts/icon.py balance <svgs> --by auto                         # each icon by its own model: the forming closed shape, the main shape of a combined icon, or data-center
python3 scripts/icon.py balance <dir> --picks picks.txt                   # apply the designer's picks from the review page
python3 scripts/icon.py make <svgs> --style style.json -o sheet.png      # one drawing round in one call: soften, balance --by auto, check, render; prints only what needs work
python3 scripts/icon.py widen <svgs>                                      # open existing cuts to the cut rule: line ends trimmed back to one stroke width from the second icon
    # add -q to either for a batch: prints only the icons and lines that need attention
```

## The safe zone is a hard gate

The safe zone is locked: no style profile can lower it, and the tool enforces at least twice the stroke width. Every stroke carries a safe zone: a band twice its width (half a stroke of clear space on each side, 0.7 at 1.4). No other stroke, dot, cap or badge may enter it unless the two really connect. "Connect" is measured exactly (`scripts/safeline.py`): the ink must be one continuous drawing turning no sharper than 40° between the two points, or both points must lie within 1.5 strokes of a join or sharp tip. One exception: two arcs that bulge towards each other (a head over shoulders) need only half of it (0.35 at 1.4). Aim for 1.0 clear; the safe zone is only the floor.

- Run `icon.py check --drawn` after every edit, including cuts, moves, rescales and soften. A safeline, density, overlap, lap or dot-hit finding means the icon is not done.
- Never explain a breach away. "Slightly under", "it's a badge" and "it reads fine at 1x" don't count. Fix it by moving, shortening, scaling or dropping a part.
- `icon.py xray` refuses to write the page while any icon breaks the safe zone, and prints BLOCKED with the names. The feedback page builder runs the same gate on the newest round, and blocks if the gate itself can't run (fail closed). Don't hand the designer a page or file until it passes. `--force` is only for looking at it yourself.
- When you delegate drawing, put this gate in the brief, and re-check everything that comes back before showing it.

## 1. Work out the style

The style profile is a working file for this job. Build it from what the situation offers:

- **Icons exist** (files, a Figma link, the product's own icons): get a handful as stroke SVGs and run `profile` on them. From Figma: `exportAsync({format: "SVG_STRING"})`. Outlined (filled) icons can't be read; ask for the stroke version.
- **Only a description** ("like Lucide", "16px, thin, soft"): `profile --grid --stroke`, then edit the JSON.
- **Nothing**: decide a style that suits the use, say it in one line, go.

The profile's **numbers** are measurements or starting guesses (grid, stroke, margins, gaps, size range, radii, keylines). Its **`rules`** list (empty in S, M and L) holds what is specific to this set: what you infer from x-raying the references and everything the user says about their style. A rule beats a number. Reference icons are evidence, not law: if the user says their own set has exceptions, believe them.

`keylines` is the icon grid: the outer size for a circle, a square, a portrait and a landscape shape, so different shapes look the same size. Circles and tips run to the largest; squares sit inside. See `references/rules.md`.

**Rules first, references second.** The rules on how to build an icon (safe zone, cuts, balance, size, readability) are fundamental and hold for any set. Reference icons only show a style: stroke, corners, proportions, the look. Never take an icon's idea or metaphor from a reference, even when a reference shares the name. Copying a reference brings its author's choices and mistakes with it, and closes off better ideas. Find the idea from the meaning, then build it by the rules in the set's style.

## 2. From name to atoms

For each icon, in this order. Keep it to a few lines; it goes into the SVG.

0. **Neighbours.** Name the close concepts (message: comment, chat, mail). Each needs its own form by convention; don't spend a neighbour's form on this icon, even if that neighbour hasn't been asked for yet.
1. **Associations.** List what the name brings to mind, literal and abstract (flag: cloth on a pole, milestone, report, country, wind). Pick the one that reads fastest at small size and isn't already taken by another icon in the set. Use the form that icon has today in current interface sets, not a dated depiction of the object.
2. **General shape.** Describe the picked thing as a shape in plain words, reading it as primitives: the main body (a rectangle, a circle), what sits centered inside it, and what is added on (a camera = rectangle, circle in its center, a tab added on top). Say which keyline the body fits (a flag: a pole, and a cloth with a wavy top and bottom edge and a straight outer edge; portrait).
3. **Levels, then parts from atoms.** Sort the shape into levels: **primary** (what makes it recognisable; sometimes the whole icon, sometimes just one feature of a seamless shape), **secondary** (extra clues, like a door on a house), **tertiary** (rare: detail and accent). Add a secondary or tertiary part only if it is a real clue to the meaning; no decoration, and dots least of all. Then rebuild it part by part, primary first, naming each part and the atoms it is made of. Atoms are `line`, `arc`, `curve`; a join between atoms is seamless or a corner. Example: *top edge = arc up, arc down (seamless): the fold of the cloth. Bottom edge = the same, 6 lower. Fly edge = a vertical line joining their ends. Pole = a vertical line from the top edge's start.* Now you know where the fold is and how it is built, so you can change it on purpose (deeper fold, shorter cloth) without redrawing blind.
4. **Size and center.** Choose the keyline and outer size, and decide how it is centered (see rules). One short sentence each.
5. **Composition plan, before any coordinate.** Write the plan as numbers: each element, its size as a share of the frame, its position, and which element cuts which. Example: *book 10 x 12 centred; link 7 x 7 (45%) in the bottom right, its centre on the corner's diagonal; the book is cut around the link at 1.4.* Then check the plan against the card: count the elements (one main shape plus at most one secondary sign), size the second icon first, and take standard glyphs from their construction. Most first-attempt misses are decided here, not in the geometry.

Cuts come in three kinds (point cut; rubber band + safe line + point cut for combined icons; shape cut only for filled icons and for cross lines): see `references/rules.md`, Combined icons. A combined icon (user-plus, bell-off) keeps the primary icon exactly as it is standalone and lets the second icon cut into it with a real cut: a mask that knocks a band three strokes wide along the second icon out of the primary, so the cut follows its shape and leaves one stroke width clear on each side (the safe line plus half a stroke). Cuts must be clean: no line only half cut, no leftover tail. Place the second icon where the cut removes the fewest lines and hurts the meaning least (`icon.py slot` lists the options). See "Combined icons" in `references/rules.md`.

### Variants

There is no single correct icon. The same name can be drawn many ways in the same style, each with a different vibe: a different association, a different reading of the shape, more literal or more abstract, calmer or livelier. Unless the user asked for one, draw **2-4 variants per icon** that differ in idea, not in a nudge of coordinates, and let the user choose. Name them `name--a.svg`, `name--b.svg`, ... and put a few words on the root as `data-vibe` ("literal: cup with steam", "abstract: bean"). The x-ray page groups variants of one icon side by side. Every variant follows the style and the rules equally; the choice between them is taste, and the user's picks are evidence of the vibe they want for the rest of the set.

Some icons are fixed signs (@, ?, #, %, $, &, a check, a plus): people read one exact form. Their variants stay that form and change only its construction: more or less rounded, built on a circle or a squircle, core larger or smaller. Never invent a new form for them; a new idea is only for icons that name a thing or an action.

## 3. Write the SVG

Follow [references/svg.md](references/svg.md): one element per part with `data-part`, idea and size/center notes inside the file.

## 4. X-ray, look, fix

Run `xray` on the batch, read the text, then open `xray.png` and look.

- Text: **ERROR** breaks the style, **WARN** is a likely defect (kink, tight gap, side overlap, closing counter, edge): fix all. **NOTE** is a judgement call (size, centering, radius, detail, snapping): decide from the profile's rules and what you see. **INFO** needs nothing. The `part` lines must match the atoms you planned.
- Image: each tile shows the icon's atoms (blue lines, green arcs, orange free curves), joins (○ seamless, ■ corner), meetings (violet), problems (red ring), the safe stroke (pale halo around the ink), bounds, frame center (+) and best-fit center (◯), with 1x/2x/3x real-size tiles beside it. Ask: recognisable at 1x? Anything merged or vanished? Same size and level of detail as its neighbours? Does the family base stay put? And the critic's question: what else could this be mistaken for? If an unrelated reading is as strong as the intended one, change the idea.

**Strokes never touch unless they join.** Before handing over, every `lap`, `gap`, `overlap` and `density` finding must be gone: an end lands exactly on a line or stays a full safe stroke away, and strokes that join stay clear of each other everywhere else. These are not judgement calls.

**Every fix ends with a rebalance.** After any change to an icon (a part removed, shortened, cut, added), decide its size and center again by its rule, run `balance`, and x-ray once more. Never remove something and leave the rest where it stood.

A clean report is the floor. Numbers can't tell you it reads as a bell; the image can't tell you a gap is 0.3 short. Don't hand over an icon you haven't x-rayed.

**A clean report is not the finish.** Compare the 1x tiles with two approved icons (`icon.py render yours.svg approved.svg -o cmp.png`), run the critic pass in [references/card.md](references/card.md), and add its answers to `<desc>` as `[critic] ...`.

## 5. Show the user

Publish or send `xray.html` as the review surface and deliver the `.svg` files. The page opens as bare icon tiles (1×/2×/4×, light or dark); an X-ray toggle switches every tile to its x-ray marks; clicking a tile opens its idea, parts, size and center notes and findings. The Centers tab in that panel is a switcher: tapping a model (bounds, trimmed, rubber band, primary, symmetric, ink) moves the icon live, on the tile too, and the pick is kept in the header's Picks list. When the user sends that list back, save it as `picks.txt` and run `balance --picks`. Designers react to this page faster than to prose, so keep the message to a couple of lines.

## 6. Learn from every correction

A correction to one icon or one finding is a rule in disguise. Write the rule into the working profile's `rules`, in the user's meaning, with the example; re-x-ray the batch against it. If the tool flagged something the designer does on purpose, record that so it reads as allowed. If it would hold for any style, it belongs in `references/rules.md`; offer the user the updated skill, since these files only change for future sessions if they save it. Hand the profile back with the icons. Restate an ambiguous comment with numbers before applying it; after one miss, ask for a reference.
