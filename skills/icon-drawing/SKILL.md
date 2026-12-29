---
name: icon-drawing
description: "Draw, check, review and judge SVG stroke icons so they match the icon style in play. Use this skill automatically whenever the work touches an icon: drawing, designing, creating, redrawing, reworking, extending or fixing an icon or icon set; adding icons to an existing set; reviewing icons against rules or for consistency; checking optical balance, centering, safe zones or stroke spacing; analysing or profiling an icon style; showing icons for feedback; or \"x-ray\", \"review-icons\", \"create-icon\" or \"icon-studio\". Trigger it even when the user only says \"make me an icon for X\", names an icon, pastes SVG code, a Figma link to icons, or a list of icon names, and for any UI work that needs a new glyph. Don't use it for raster illustrations, photos or logos."
---

# Icon drawing

Icons drawn from coordinates alone come out wrong because nobody saw them. The **x-ray** is your eyes: it reads your SVG back as its atoms (lines, arcs, curves), how they join, how strokes meet, where the bounds and centers are, and draws all of that over the icon. Draw, x-ray, look, correct. There is no fixed style and no icon library here: work out the style from the situation, and drive the loop yourself.

Tool: `scripts/icon.py` (needs `numpy scipy pillow svgpathtools`; `pip install svgpathtools` if missing).

**Fast path, for drawing in a batch or as an agent:** read only [references/card.md](references/card.md). It is one page: every rule as `ID` WHEN situation → DO action, a table from check findings to rules, and the batch workflow. Open a section of references/rules.md only when a card line points there and you need its reasons or examples. Read the rest of this file when you build a style, review a set, or change the tool.

## When this skill applies (automatically)

Use it without being asked whenever an icon is the work:
- **Drawing:** "draw/make/create an icon for X", a list of icon names, "add icons for …", "redraw/rework this icon", a UI that needs a glyph that doesn't exist yet.
- **Checking:** "is this icon right?", "check these icons", pasted SVG code, a Figma link to icons, "why does this look off-centre / heavy / small?".
- **Style:** "what's the style of this set?", "make it match our icons", "profile these icons".
- **Feedback:** "show me the icons", "let me vote on them", "what did I say about the icons?".

Not for raster illustration, photos, mascots or logos.

## Commands

The four commands below work as slash commands where this skill is installed as a plugin (`/review-icons`, `/xray`, `/create-icon`, `/icon-studio`), and as plain requests anywhere else ("review these icons", "icon studio for the drum set").

| Command | What it does | How |
|---|---|---|
| **review-icons** | Checks icons against the rules and shows a table: one row per icon, one column per rule area (safe line, build, size, detail, curves, cuts, badge, arrows, dots, balance), each cell ✓ or the worst finding with its rule ID. | `icon.py review <svgs> --style S -o review.html`: put the markdown table in the reply, publish the HTML when the user wants to keep it. Then name the 2–3 icons that most need work and why. |
| **xray** | Shows the user's icons with their x-ray: lines, arcs, joins, safe zones, keylines, bounds and centres, with a legend, a 1×/2×/4× toggle and per-icon notes. | `icon.py xray <svgs> --style S -o xray.html`. Publish the page (artifact) or send the file. It refuses icons that break the safe line; `--force` only for your own look. |
| **create-icon** | Draws new icons by the full workflow: pre-flight, composition plan, draw, `make` (≤3 rounds), critic pass, then the studio for the user's verdict. | Follow "Pre-flight", sections 2–4 and the card's THINK steps. For more than ~4 icons use the two-stage agent workflow (Speed). Never redraw icons the user already approved (KEEP-1). End with icon-studio. |
| **icon-studio** | A page where the user judges icons: each icon beside its old version when it's a rework, 1×/2×/4×, x-ray toggle with legend, dark mode, Good/Bad (Better/Worse) and a comment per icon. The feedback comes back to you. | `icon.py studio <svgs> --style S [--before old_dir] --title T -o studio.html`. **In claude.ai:** publish it as an artifact, then declare its capabilities `{"db": {"rules": [{"path": "", "read": "view", "write": "interact"}]}, "downloads": true}` (the page uses `claude.use('db')` for votes and `claude.use('downloads')` for Export); read the votes with the artifact's `db_list` on collection `studio` (doc id `<session>__<icon>`, fields verdict, note, hash). **Elsewhere:** open the file; the user presses Export feedback and pastes or attaches the JSON; read it with `icon.py feedback <file>`. A vote whose hash no longer matches the icon is stale: the icon was redrawn after it. |

After feedback: bad icons are fixed (or their idea changed after two rejections, IDEA-4), good icons are frozen (KEEP-1), and every comment that states a rule goes into references/rules.md and the card.

## Styles

| Size | Grid | Stroke (usual) | File |
|---|---|---|---|
| S | 16 | 1.4 | `styles/s-16.json` |
| M | 24 | 1.6 | `styles/m-24.json` |
| L | 32 | 1.6 | `styles/l-32.json` |

Stroke is variable: a set can use another stroke on the same grid. Pass `--stroke 1.4` (or any width) to any command; the stroke-based limits (gaps, openings, safe zone, cut) follow it, the sizes stay. When the user has reference icons, `icon.py profile` learns their exact style instead.

## Numbers to keep in view (16px frame; scale with the grid)

| What | Value |
|---|---|
| Safe zone around a stroke | half a stroke clear (0.7 at 1.4), measured exactly (`safeline`); no exceptions for facing arcs |
| Clear space you aim for | 1.0 |
| Cut around a second icon | one stroke width clear on every side (1.2) |
| Second icon | 40–55% of the frame across (6.5–9 at 16), deep in its corner |
| Small closed figure (sparkle, play, star) | at least 12px² inside, sharp points |
| Smallest readable part | twice the stroke (2.4) |
| Arrow tail | at least 2·stroke+0.2; loop arrows by the reload construction |
| Elements | one main shape plus at most one secondary sign |
| Dots | stroke 1.6 zero-length lines, only as real clues |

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


## Pre-flight, per icon (do this before drawing)

Most corrections come from four causes: the second icon is too small, the icon is overloaded, a standard glyph was improvised, or parts were placed by fit instead of by relation. Run through these before drawing:

1. **Idea:** the name gives the object a person would point at. Never take the idea from a reference.
2. **Budget:** one main shape and at most one secondary sign, each stripped to the parts that carry its meaning.
3. **Second icon first:** 40–55% of the frame, as deep into its corner as the margin allows. Then cut the main shape at one stroke width.
4. **Standard glyphs** (loop arrow, check, star, sparkle, bell, eye, link) come from one construction each. Never improvise them.
5. **Proportion:** known objects keep their natural ratio. A small closed figure stays sharp and encloses at least 12px².
6. **Relations:** parts that pair stay closer to each other than to anything else, and content sits in the middle of its frame.
7. **Look at 1x:** render the icon and say what it reads as before trusting the numbers. The checks catch geometry, not meaning or size.
8. **Feedback:** restate an ambiguous rule with numbers before applying it. After one miss, ask for a reference instead of guessing.

## The safe zone is a hard gate

The safe zone is locked: no style profile can lower it, and the tool enforces at least twice the stroke width. Every stroke carries a safe zone: a band twice its width (half a stroke of clear space on each side, 0.6 at a 1.2 stroke and 0.7 at 1.4). No other stroke, dot, cap or badge may enter it unless the two really connect. "Connect" is measured exactly (`scripts/safeline.py`): the ink must be one continuous drawing turning no sharper than 40° between the two points, or both points must lie within 1.5 strokes of a join or sharp tip. There are no other exceptions; the old half allowance for facing arcs is retired. Aim for 1.0 clear; the safe zone is only the floor.

- Run `icon.py check --drawn` after every edit, including cuts, moves, rescales and soften. A safeline, density, overlap, lap or dot-hit finding means the icon is not done.
- Never explain a breach away. "Slightly under", "it's a badge" and "it reads fine at 1x" don't count. Fix it by moving, shortening, scaling or dropping a part.
- `icon.py xray` refuses to write the page while any icon breaks the safe zone, and prints BLOCKED with the names. The feedback page builder runs the same gate on the newest round, and blocks if the gate itself can't run (fail closed). Don't hand the designer a page or file until it passes. `--force` is only for looking at it yourself.
- When you delegate drawing, put this gate in the brief, and re-check everything that comes back before showing it.


## Set memory: keep the set consistent

A set remembers what it has settled on, and every new icon repeats it. This covers:
- cap style and line joins, stroke width and dot size;
- corner radii (the set's main radii, with reductions only for a reason);
- curvature (which arc kinds the set uses: 2/5 shoulders, quarter corners);
- arrow heads (one barb length);
- repeated elements (bust head and shoulders, bell, carton, tape, rings, pin, check), which keep their size from icon to icon.

- After every batch, run `icon.py set <every icon in the set> --style style.json`. It writes `set_memory` into the style and prints the parts that are OFF THE SET.
- Before drawing a new icon, read `set_memory` in the style and reuse the set's sizes and shapes. Reuse an existing part's geometry instead of drawing it again.
- `check` compares every icon with the set memory: it warns when arrow heads differ (`set`) and notes when a repeated part has drifted in size.
- When delegating, hand the set memory to every drawing agent, and run `set` again on what comes back.

## Speed

The target is fast. Work in batches, not icon by icon:

- **Agents in small, equal groups.** When subagents are available, hand drawing out in two stages: one agent designs and checks the shared parts and 2–3 anchor icons, then parallel groups of about 4 icons of equal difficulty reuse them. Quality comes first; time is measured, not targeted. Wall time is the slowest group: 6 hard icons in one group took 14 minutes, while 3 simple ones took 10 only because that agent overran the round limit. Give each agent references/card.md (not the whole skill), the style profile path, the shared parts it must reuse, the icon names and an output folder.
- **Agents read the card, not the skill.** Reading the whole skill (about 13,000 words) took agents 2–5 minutes before the first drawing. The card is one page.
- **Three rounds, enforced.** `make` refuses a fourth round on the same icon within 30 minutes (`--more` only when the user asks for more).
- One file per batch that writes all the SVGs (a short Python script is fine when trigonometry is needed), then **one** `make` over the batch (soften, balance, check and a render sheet in one call), **one** look at the sheet, then fix only what was flagged or looks wrong. Two rounds is normal; three is the limit, and `make` enforces it. The tool itself takes under a second a call; the time goes into turns, so fewer, bigger calls are the whole game.
- **Split by difficulty, not by count.** Wall time is the slowest agent. A family with a shared base and badges (books with links, eyes, people) costs two to three times a group of simple signs: give it fewer icons or two agents.
- **Settle shared parts first.** When several icons share a part (a book, a page, a link, a bell), fix that part's geometry once, at the size where its gaps pass, before anyone draws variants. Most of a slow agent's time goes into finding that a part can't shrink below a size (a chain link needs about 7.7 at 1.2 stroke to keep its gaps).
- **Each agent gets its own scratch folder** (`/tmp/<group>/`). Shared scratch names let one agent's generator overwrite another's icons.
- **Cut with `clip`, never by hand.** `clip` records the main shape's whole box (`data-home`), so `balance` centres the shape as it stood before the cut; a hand-cut shape looks off-centre by its missing part, and balance leaves it alone rather than push it off the frame.
- Don't narrate. Notes live in the SVG (below), where the x-ray shows them.

## 1. Work out the style

The style profile is a working file for this job. Build it from what the situation offers:

- **Icons exist** (files, a Figma link, the product's own icons): get a handful as stroke SVGs and run `profile` on them. From Figma: `exportAsync({format: "SVG_STRING"})`. Outlined (filled) icons can't be read; ask for the stroke version.
- **Only a description** ("like Lucide", "16px, thin, soft"): `profile --grid --stroke`, then edit the JSON.
- **Nothing**: decide a style that suits the use, say it in one line, go.

The profile's **numbers** are measurements or starting guesses (grid, stroke, margins, gaps, size range, radii, keylines). Its **`rules`** list is the style in words: what you infer from x-raying the references and everything the user says about their style. A rule beats a number. Reference icons are evidence, not law: if the user says their own set has exceptions, believe them.

`keylines` is the icon grid: the outer size for a circle, a square, a portrait and a landscape shape, so different shapes look the same size. Circles and tips run to the largest; squares sit inside. See `references/rules.md`.

**Rules first, references second.** The rules on how to build an icon (safe zone, cuts, balance, size, readability) are fundamental and hold for any set. Reference icons only show a style: stroke, corners, proportions, the look. Never take an icon's idea or metaphor from a reference, even when a reference shares the name. Copying a reference brings its author's choices and mistakes with it, and closes off better ideas. Find the idea from the meaning, then build it by the rules in the set's style. Before drawing, read the Soft rules at the end of `references/rules.md` and `references/composition.md` (weight, balance, simplest reading, closure, tangents, silhouette, the keyline grid and what real examples do). It is short and explains why the rules exist.

## 2. From name to atoms

For each icon, in this order. Keep it to a few lines; it goes into the SVG.

0. **Neighbours.** Name the close concepts (message: comment, chat, mail). Each needs its own form by convention; don't spend a neighbour's form on this icon, even if that neighbour hasn't been asked for yet.
1. **Associations.** List what the name brings to mind, literal and abstract (flag: cloth on a pole, milestone, report, country, wind). Pick the one that reads fastest at small size and isn't already taken by another icon in the set. Use the form that icon has today in current interface sets, not a dated depiction of the object.
2. **General shape.** Describe the picked thing as a shape in plain words, reading it as primitives: the main body (a rectangle, a circle), what sits centered inside it, and what is added on (a camera = rectangle, circle in its center, a tab added on top). Say which keyline the body fits (a flag: a pole, and a cloth with a wavy top and bottom edge and a straight outer edge; portrait).
3. **Levels, then parts from atoms.** Sort the shape into levels: **primary** (what makes it recognisable; sometimes the whole icon, sometimes just one feature of a seamless shape), **secondary** (extra clues, like a door on a house), **tertiary** (rare: detail and accent). Add a secondary or tertiary part only if it is a real clue to the meaning; no decoration, and dots least of all. Then rebuild it part by part, primary first, naming each part and the atoms it is made of. Atoms are `line`, `arc`, `curve`; a join between atoms is seamless or a corner. Example: *top edge = arc up, arc down (seamless): the fold of the cloth. Bottom edge = the same, 6 lower. Fly edge = a vertical line joining their ends. Pole = a vertical line from the top edge's start.* Now you know where the fold is and how it is built, so you can change it on purpose (deeper fold, shorter cloth) without redrawing blind.
4. **Size and center.** Choose the keyline and outer size, and decide how it is centered (see rules). One short sentence each.
5. **Composition plan, before any coordinate.** Write the plan as numbers: each element, its size as a share of the frame, its position, and which element cuts which. Example: *book 10 x 12 centred; link 7 x 7 (45%) in the bottom right, its centre on the corner's diagonal; the book is cut around the link at 1.2.* Then check the plan against the numbers card above: count the elements (one main shape plus at most one secondary sign), size the second icon first, and take standard glyphs from their construction. Most first-attempt misses are decided here, not in the geometry.

Cuts come in three kinds (point cut; rubber band + safe line + point cut for combined icons; shape cut only for filled icons and for cross lines): see `references/rules.md`, Combined icons. A combined icon (user-plus, bell-off) keeps the primary icon exactly as it is standalone and lets the second icon cut into it with a real cut: a mask that knocks a band three strokes wide along the second icon out of the primary, so the cut follows its shape and leaves one stroke width clear on each side (the safe line plus half a stroke). Cuts must be clean: no line only half cut, no leftover tail. Place the second icon where the cut removes the fewest lines and hurts the meaning least (`icon.py slot` lists the options). See "Combined icons" in `references/rules.md`.

### Variants

There is no single correct icon. The same name can be drawn many ways in the same style, each with a different vibe: a different association, a different reading of the shape, more literal or more abstract, calmer or livelier. Unless the user asked for one, draw **2-4 variants per icon** that differ in idea, not in a nudge of coordinates, and let the user choose. Name them `name--a.svg`, `name--b.svg`, ... and put a few words on the root as `data-vibe` ("literal: cup with steam", "abstract: bean"). The x-ray page groups variants of one icon side by side. Every variant follows the style and the rules equally; the choice between them is taste, and the user's picks are evidence of the vibe they want for the rest of the set.

Some icons are fixed signs (@, ?, #, %, $, &, a check, a plus): people read one exact form. Their variants stay that form and change only its construction: more or less rounded, built on a circle or a squircle, core larger or smaller. Never invent a new form for them; a new idea is only for icons that name a thing or an action.

## 3. Write the SVG, with its parts named

```xml
<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor"
     stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round"
     data-size="Portrait-ish, 10.2 × 12.9." data-center="Box-centered: pole on the left, cloth bulges right.">
  <desc>Associations: flag, report, milestone, country. A cloth waving on a pole.</desc>
  <path data-part="pole" d="M3.5 14V3"/>
  <path data-part="top edge (wave)" d="M3.5 3a4 4 0 0 1 4.5 0 4 4 0 0 0 4.5 0"/>
  <path data-part="fly edge" d="M12.5 3v6"/>
  <path data-part="bottom edge (wave)" d="M3.5 9a4 4 0 0 1 4.5 0 4 4 0 0 0 4.5 0"/>
</svg>
```

- One element per part, `data-part` on each, and `data-level="2"` or `"3"` on secondary and tertiary parts (`"badge"` on a combined second icon; primary is the default). `<desc>` holds associations and shape; `data-size` and `data-center` on the root hold the two decisions. The x-ray reads all of these back and shows each part with the atoms it really contains, so a part you meant as "arc, arc" that came out as "curve ∠ line" is visible at once. Strip these attributes for production if the user wants bare SVGs.
- Grid, stroke, caps and joins from the profile, on the root. `currentColor`, no transforms.
- Atoms: `rect`, `circle`, `line`, and paths of `M L H V A`. A cubic only where no arc fits, tangent to its neighbours.
- Straight edges on the profile's `snap` grid. Outer size = centerline + one stroke width, so centerlines live between `margin_min + stroke/2` and `grid - margin_min - stroke/2` (16px grid, 1.2 stroke, 0.4 margin: 1 to 15). Diagonal-only shapes can't snap; put their end points on the grid and move on.
- An end that meets another stroke lands exactly on its centerline, or stops short by at least `min_gap` of clear space. Never let a stroke enter another's safe stroke (2× its width) unless they connect or cross: that is the density floor.

## 4. X-ray, look, fix

Run `xray` on the batch, read the text, then open `xray.png` and look.

- Text: **ERROR** breaks the style, **WARN** is a likely defect (kink, tight gap, side overlap, closing counter, edge): fix all. **NOTE** is a judgement call (size, centering, radius, detail, snapping): decide from the profile's rules and what you see. **INFO** needs nothing. The `part` lines must match the atoms you planned.
- Image: each tile shows the icon's atoms (blue lines, green arcs, orange free curves), joins (○ seamless, ■ corner), meetings (violet), problems (red ring), the safe stroke (pale halo around the ink), bounds, frame center (+) and best-fit center (◯), with 1x/2x/3x real-size tiles beside it. Ask: recognisable at 1x? Anything merged or vanished? Same size and level of detail as its neighbours? Does the family base stay put? And the critic's question: what else could this be mistaken for? If an unrelated reading is as strong as the intended one, change the idea.

**Strokes never touch unless they join.** Before handing over, every `lap`, `gap`, `overlap` and `density` finding must be gone: an end lands exactly on a line or stays a full safe stroke away, and strokes that join stay clear of each other everywhere else. These are not judgement calls.

**Every fix ends with a rebalance.** After any change to an icon (a part removed, shortened, cut, added), decide its size and center again by its rule, run `balance`, and x-ray once more. Never remove something and leave the rest where it stood.

A clean report is the floor. Numbers can't tell you it reads as a bell; the image can't tell you a gap is 0.3 short. Don't hand over an icon you haven't x-rayed.

**The critic pass is the stopping rule, not a clean report.** A checker that passes means the geometry is legal, nothing more. Before handing over, look at the 1x tiles next to two approved icons of the set (`icon.py render yours.svg approved.svg -o cmp.png`). Answer these questions in writing, one line each, and add them to `<desc>` as `[critic] ...`. They are the comments designers make most often:
1. What does it read as at 1x, and what else could it be mistaken for?
2. Is the second icon visible at 1x, at 40–55% of the frame and deep in its corner?
3. How many elements does it have? Is anything there only to decorate, or competing with the main shape?
4. Does any standard glyph (arrow head, check, star, sparkle, bell, eye, link) differ from its construction?
5. Are known objects at their natural ratio, and do small figures keep sharp points and an open inside?
6. Do paired parts sit closer to each other than to anything else, and does the content sit in the middle of its frame?
7. Next to the approved icons, is it the same size, weight and level of detail?
8. Did a merge, a simplification or a symmetric layout take away the meaning? Each part must still read as what it is.
If any answer is weak, fix it before handing over, even when the checker is clean.

## 5. Show the user

Publish or send `xray.html` as the review surface and deliver the `.svg` files. The page opens as bare icon tiles (1×/2×/4×, light or dark); an X-ray toggle switches every tile to its x-ray marks; clicking a tile opens its idea, parts, size and center notes and findings. The Centers tab in that panel is a switcher: tapping a model (bounds, trimmed, rubber band, primary, symmetric, ink) moves the icon live, on the tile too, and the pick is kept in the header's Picks list. When the user sends that list back, save it as `picks.txt` and run `balance --picks`. Designers react to this page faster than to prose, so keep the message to a couple of lines.

## 6. Learn from every correction

A correction to one icon or one finding is a rule in disguise. Write the rule into the working profile's `rules`, in the user's meaning, with the example; re-x-ray the batch against it. If the tool flagged something the designer does on purpose, record that so it reads as allowed. If it would hold for any style, it belongs in `references/rules.md`; offer the user the updated skill, since these files only change for future sessions if they save it. Hand the profile back with the icons.
