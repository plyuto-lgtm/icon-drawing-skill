# Rule card: read this first, the full rules only on demand

Every rule is written the same way: **`ID` WHEN situation → DO action**.
- The ID is `AREA-n`. It stays fixed, so notes, `[critic]` lines and reports can cite it ("broke CUT-2").
- WHEN is the trigger: read a rule when its situation is in front of you, and skip it otherwise.
- `§` points to the section of references/rules.md with the reasons and examples. Open it only when the rule is unclear, or when a check finding points there.

Numbers are for a 16 grid at stroke 1.4 (S). At other styles, stroke-based numbers stay the same and size numbers scale with the grid (×1.5 at 24).

## THINK: the steps that make a first attempt good (don't skip them for speed)
Speed comes from fewer rounds, not from less thinking. A run that skipped these steps came out faster and visibly worse.

**Before drawing, per icon (write it in your scratch notes, a few lines):**
1. **Neighbours:** the close names in this set and what each one looks like. Give this icon a form no neighbour uses.
2. **Associations:** 3–5 things the name brings to mind. Pick the one a person would point at, that reads fastest at 1x and isn't taken.
3. **Shape in words:** the main body as primitives (a circle, a cylinder, a trapezoid), what sits inside it, what is added on, and which keyline it fits.
4. **Levels:** primary, then at most one secondary sign, then tertiary only if it is a real clue. Count the elements and check the budget.
5. **Composition plan as numbers:** each element's size as a share of the frame, its position, and what cuts what. Size the second element first. Most misses are decided here.
6. **Set check:** the shared parts you reuse (exact), and how this icon differs from the two nearest icons in the set.

**Before shipping, the critic pass (one line each, in `<desc>` as `[critic]`):**
1. What does it read as at 1x, and what else could it be mistaken for? If the wrong reading is as strong, change the idea.
2. Next to its neighbours in the set: same size, weight and level of detail? Does any icon carry a part the others don't need (a stick, a cue)?
3. How many elements? Is anything decoration, or competing with the main shape?
4. Are standard glyphs and shared parts built exactly as everywhere else?
5. Are known objects at their natural ratio, with small figures open inside?
6. Do paired parts sit closer to each other than to anything else, and does content sit in the middle of its frame?
7. Did a simplification or a symmetric layout take the meaning away?
Fix any weak answer before shipping, even when `make` is clean. If you can't fix it within the round limit, say so in the report.

## KEEP: approved icons are frozen
- `KEEP-1` WHEN an icon was voted good → never redraw, re-cut, re-split or "clean up" it in a later run. Reuse the file exactly. A fresh run or a set-wide fix only touches names without a good vote. § Soft rules
- `KEEP-2` WHEN a new check or rule flags an approved icon → don't change it quietly. Show it to the designer as before/after, with the reason, and let them decide. § Soft rules
- `KEEP-3` WHEN new shared parts would differ from approved icons → the approved icons set the shared parts, not the other way round. § Soft rules

## ALL: always, for every icon
- `ALL-1` WHEN drawing anything → one grid, one stroke, round caps and joins; build from lines and arcs, tangent where they meet; no piece shorter than the stroke between two corners. § Construction
- `ALL-2` WHEN two bits of ink come within the safe line (0.7 clear at S) → they must be one join of at least 40°, or within 2.1 (1.5 strokes) of a join or sharp tip. Anything else (two strokes that come close without joining, a stroke folding back on itself, a line meeting a curve at a shallow angle, a thin lens) is a hard error, `safeline`. Aim for about 1.0–1.4 clear. Exception: two arcs bulging towards each other need only half (0.35 at S), never for a cut. § Density
- `ALL-3` WHEN you finish a round → look at the 1x tile: merged lines, parts under 2 strokes long, closed counters (under about 1 stroke) or an unreadable idea mean simplify. § At real size
- `ALL-4` WHEN any part changes → rebalance (`make` does it) and look again. § Optical balance 6

## IDEA: before the first coordinate
- `IDEA-1` WHEN choosing a form → pick the specific thing a person would point at, not an abstract sign. § Soft rules
- `IDEA-2` WHEN the name has close neighbours (comment/message, closed/open, crash/ride) → give each its own form and its defining feature, so they never swap readings. § Meaning
- `IDEA-3` WHEN the drawing is done → ask what else it could be (kettlebell, stick figure, UFO). If the wrong reading is as strong as the right one, change the idea, not the details. § Meaning
- `IDEA-4` WHEN the same idea has been voted down twice → change the idea itself. § Soft rules
- `IDEA-5` WHEN the name is a type of object (root key, snare, ride) → show the feature that makes it that type. § Soft rules

## SIZE: outline and keylines
- `SIZE-1` WHEN placing the main shape → fill its keyline by silhouette: circle 15.2, square 13.8, landscape 14.2×12.2, portrait 12.2×14.2 (×1.5 at 24). Draw rectangles one step inside. § Keylines
- `SIZE-2` WHEN it is a simple glyph (check, plus, chevron) → draw it a bit smaller. Never scale a few-point glyph up to a full icon's hull. § Size
- `SIZE-3` WHEN an icon looks bigger or smaller than its neighbours → compare the rubber band in the render beside the others and match the set. Full rings and outward rays read big. § Size
- `SIZE-4` WHEN the object has known proportions → use the keyline's rhythm over real proportions, but keep shapes people know by their ratio (eye about 3:2). § Keylines, Soft rules

## LEVEL: parts and weight
- `LEVEL-1` WHEN planning parts → mark levels: primary (the recognisable shape), secondary (confirms it), tertiary (accent, first to go). § Levels
- `LEVEL-2` WHEN adding detail → keep the inner details at about 40% of the main shape's line length or less. Every part must earn its place, and there are no leftover tails. § Soft rules, Size
- `LEVEL-3` WHEN a frame holds content → the content says what the frame is. Keep it bold and simple, centred in its space, with lines only where text is meant. § Soft rules
- `LEVEL-4` WHEN parts come in pairs (handles, cups, arrows) → count them as one mass, never heavier than the forming shape, and keep them closer to each other than to anything else. § Size, Soft rules
- `LEVEL-5` WHEN a shape is shared across the set (drum shell, stick, cymbal, bust, bell) → build it once and reuse it exactly. Scale it whole and never stretch one piece. § Soft rules

## CURVE: rounding and arcs
- `CURVE-1` WHEN rounding a corner → use the set radius r2, or the reduced r1.25/0.75 for small parts. Pills are fully round. Use no other radius. § Soft rules
- `CURVE-2` WHEN a corner is acute (under 80°) → soften it by 0.5–1. Small concave figures (stars, sparkles) stay sharp, and small convex ones (a play triangle) round about 1. A small closed figure encloses at least 12px² at S. § Size, Soft rules
- `CURVE-3` WHEN drawing a dome, shoulder or bowl → use 1/3 to 2/5 of a circle, not a half circle. § Size
- `CURVE-4` WHEN two curves run close → let them meet at a clear angle or keep them well apart. Curves never shadow each other. § Size

## CUT: one shape crosses another
- `CUT-1` WHEN one line must stop for another, or a second icon overlaps the main shape → cut with `clip`, leaving one stroke of clear space on every side (1.4 at S). Never shorten lines by hand. § Combined icons
- `CUT-2` WHEN two paths cross (crossing paths, sticks, front and back hands) → one passes over and the other is cut around it, so they read as two layers. § Soft rules
- `CUT-3` WHEN a line runs through the middle of a shape (a stand through stacked cymbals, a centre line in a list) → start it below the shapes it carries, or remove it. A through-line makes the shape dirty. § Soft rules
- `CUT-4` WHEN cutting → use one clean shape, no slivers (partial cuts) and no leftover stubs. Cut deep where the main shape stays readable. § Combined icons

## BADGE: a second icon on a main shape
- `BADGE-1` WHEN combining two icons → the main shape keeps its standalone size and position. The badge is a real icon of about 40–55% of the frame, out in the corner where it cuts least. § Combined icons
- `BADGE-2` WHEN choosing how to combine → prefer a ring injected on the corner, then a rubber-band cut, then a shape cut (fills only). § Soft rules
- `BADGE-3` WHEN the badge is a ring on a rectangle's corner → put its centre on the corner's diagonal, pushed as far out and as big as the safe zone allows. § Soft rules
- `BADGE-4` WHEN tempted to add a second sign → don't. One secondary sign at most, as one element. § Soft rules

## ARROW
- `ARROW-1` WHEN drawing an arrow head → tails about 3.6 at S (at least twice the stroke plus 0.2), the same in every arrow of the set, symmetric on the shaft's direction (on a curve, the last chord). § Size
- `ARROW-2` WHEN drawing a loop arrow → three-quarter circle, the arc ending at 45°, a straight of about 0.76 of a tail, an L head. For two arrows, the same thing rotated 180°. § Soft rules
- `ARROW-3` WHEN a pair of arrows stands alone (sort, swap) → spread them over the frame with 2 or more of clear space. § Soft rules

## GLYPH: signs people already read
- `GLYPH-1` WHEN drawing x, +, −, =, check, #, @, *, ?, !, digits or letters → use the form people read, on one construction (one cap height, true arcs, even gaps). It scales as a whole. § Size, Soft rules
- `GLYPH-2` WHEN drawing a check → make the long arm about 1.7 times the short arm. § Soft rules
- `GLYPH-3` WHEN drawing braces or brackets → round points made of two small arcs. § Soft rules
- `GLYPH-4` WHEN placing dots → only where they carry meaning. Draw them as zero-length lines at 1.33× the stroke (1.86 at S), clear of lines, and kept on their grid. § Size, Soft rules

## BAL: balance (`make` runs `balance --by auto`)
- `BAL-1` WHEN the icon is combined → centre the main shape as it stood before the cut; the badge hangs. § Optical balance
- `BAL-2` WHEN one closed shape holds most of the lines → centre that shape and let small parts hang toward the margin. § Optical balance 3a
- `BAL-3` WHEN a compact body has a small protrusion (terminal, tail, handle) → use the rubber band. § Optical balance 4a
- `BAL-4` WHEN rays or thin lines reach outward → they add size, not weight, so centre on the body. § Optical balance 4
- `BAL-5` WHEN the silhouette is lopsided (flat on one side, a tip on the other) → use trimmed bounds or shift toward the tip, and mark `data-center`. § Optical balance 2
- `BAL-6` WHEN none of the above applies → centre the outer box. Quadrant weights are not used. § Optical balance

## Check finding → rule
`safeline`/`density`/`overlap`/`lap` → ALL-2 · `gap`/`uncut` → CUT-1 · `counter` → ALL-3 · `sharp` → CURVE-2 · `radius` → CURVE-1 · `kink` → ALL-1 · `arrow` → ARROW-1 · `ring` → BADGE-3 · `badge-size` → BADGE-1 · `inner` → LEVEL-3 · `details` → LEVEL-2 · `dot` → GLYPH-4 · `small` → SIZE-2/3 · `partial-cut`/`nub` → CUT-4

## Workflow for a batch
1. Per icon, write the THINK "before drawing" notes (steps 1–6), with the rule IDs you expect to apply.
2. Draw all your icons in one generator script (file format: references/svg.md) and run `make` on the whole group. That is one round.
3. Look at the sheet with the whole group and the shared anchors beside it, and run the THINK critic pass. Then use the findings → rules table.
4. Three rounds at most: `make` refuses a fourth. Then report each icon with its idea and anything still weak, citing rule IDs.
