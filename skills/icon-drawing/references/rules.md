# Icon rules

Hard rules hold in every style. Soft rules are defaults that a style profile can override; where the profile's `rules` say otherwise, follow the profile.

## Construction (hard)

- One grid, one stroke width, one cap and join style per set. Set them on the `<svg>` root.
- Every icon is a few **strokes**. Each stroke is a chain of **lines** and **arcs** joined either seamlessly (tangents match) or at a deliberate corner. A free curve is a last resort.
- An arc leaving a straight line must start tangent to it; otherwise there's a visible elbow. Rounded corners are a line, a quarter arc, a line.
- No piece shorter than the stroke width between two corners: it renders as a notch (kink).
- No duplicate points, no transforms, no hardcoded colours.
- Nothing outside the viewBox. Outer size = centerline extent + stroke width, on every side.

## Meaning: neighbours and conventions (hard)

- **Not everything can be the same.** Many concepts sit close together and still need their own icon: comment / message / chat, mail / send, bell / alarm, user / profile / account, settings / filter / sliders, link / attach, save / download. Each pair has its own usage culture. A comment is conventionally very simple (a rounded square with one sharp corner); a message is a speech bubble with a real tail. Drawing "message" in the comment's form works until the user asks for "comment" a minute later.
- **Before choosing a form, list the neighbours** of the name: the close concepts already in the set and the ones likely to be asked for next. Give each neighbour its conventional form and make sure the one you are drawing doesn't take it. Record the choices in the profile's `rules` so later batches (and other agents) keep them.
- **Follow how the icon is used in current interfaces**, not just what the object looks like. Where a strong convention exists, a user reads the convention first and the drawing second.
- **Look for the wrong reading.** After drawing, ask what else the shape could be, especially things unrelated to the meaning: a closed umbrella is also a fishing lure on a hook; a dial is also a clock; a clip on a sheet is also a bag. If the unintended reading is as strong as the intended one, the idea is wrong for this icon: pick another association rather than polishing details.
- This limits simplification: reduce an icon to its primary shape only as far as it stays distinct from its neighbours.

## Levels of construction (hard)

Every icon is built in levels. Decide them before drawing and mark them in the SVG (`data-level="1|2|3"`, default 1).

- **Primary**: the shape that makes the icon recognisable. Often it is the whole icon. It gets the keyline, the centering and most of the line length. The primary can even be a feature of one seamless shape: a comment is a fully rounded square whose bottom-left corner is left sharp; that one corner is the difference between "square" and "comment", so no separate tail is needed.
- **Secondary**: extra clues that confirm the reading: a door or window on a house, a lens on a camera, a clapper under a bell. Simpler atoms, less length, never competing with the primary.
- **Tertiary** (less frequent): detail and accent: notches on a key's tooth, a number line on a card, wheels, decoration. Dots, short lines. First to go when the icon gets crowded.

Rules that follow: weight by level (primary > secondary > tertiary in length and area); balance on the primary; lower levels hang off it and may enter the margin; if the icon reads without a lower-level part, question whether it is needed.

## Density: the safe stroke (hard)

Every stroke carries a **safe stroke**: the same path at 2× the stroke width (the profile's `safe_stroke`). No other stroke's ink may enter it, unless the two strokes connect there (a T-junction, an X) or cross. The x-ray draws the safe stroke as a pale halo around the ink, so a violation is visible as ink sitting on someone else's halo, and reports it as `density`. This is the floor against crowding; the style's `min_gap` (measured from its references) is usually larger and is what to aim for. When an icon can't keep both, it is too dense: remove a tertiary part, then a secondary one.

- **How it is measured (exact, no blind zones):** two points of ink may be closer than the safe line only if they are one continuous drawing turning no sharper than 40° between them (the way along the drawing is at most 1/sin 20° ≈ 2.9 times their straight distance), or both lie within 1.5 strokes of a join or sharp tip. That is exactly the wedge a join must have. `scripts/safeline.py` measures it on centerlines sampled every 0.1px, and `check`, `make`, `xray` and the feedback page all refuse an icon that breaks it (`safeline` ERROR).
- **Facing arcs need only half the safe line.** Two arcs that bulge towards each other (a head over shoulders, two heads side by side) come closest at one point only, so 0.35 clear at a 1.4 stroke is enough there. This lets small people keep short necks and groups sit closer. Nested or parallel arcs, a line facing an arc, and cuts keep the full safe line.
- **The safe stroke holds everywhere, connected or not.** Two strokes that meet at a T or cross at an X are allowed to touch there, and only there: a few stroke widths away from that point they keep the full safe distance again. A stroke also keeps it from itself (a spiral, a hook, a folded outline).
- **No visual intersections that aren't joins.** An end that stops inside another stroke's ink without landing on its centerline looks like it touches but isn't connected. In a drawn icon that is a defect: land the end exactly on the line, or pull it clear by the safe stroke. (The exception is the deliberate overlap join below.)

## How strokes meet (hard, with one style-dependent case)

- **T-junction**: an end lands exactly on another stroke's centerline. Clean.
- **Crossing**: two strokes pass through each other. Fine when intended (calendar tabs through a frame).
- **End to end**: prefer one continuous path over two paths that meet.
- **Clear gap**: strokes that don't meet keep at least the style's `min_gap` of clear space, or they merge into a blob at real size.
- **Overlap join**: an end stops inside another stroke's ink without reaching its centerline. Some designers build this way on purpose in Figma, so that the bigger shape keeps its own corner rounding instead of being flattened by a joined node. Allowed in the S, M and L styles, and wherever a profile says so; otherwise prefer a T-junction.
- **Side overlap**: two strokes running alongside closer than one stroke width. Always a defect.
- Enclosed openings (counters) smaller than about one stroke width close up at real size.

## Icon grid and keylines (soft)

Most icon systems share one construction: a square canvas, a padding ring, a **live area** inside it, and four **keyline shapes** that make different silhouettes look the same size.

| System | Canvas | Padding | Keylines (outer) |
|---|---|---|---|
| Material | 24 | 2 (live 20) | circle 20, square 18, portrait 16×20, landscape 20×16 |
| Sky | 32 | 2 (live 28) | circle 28, square 24, portrait 20×28, landscape 28×20 |
| GitLab | 16 | 1 (live 14) | squares fill the live area; circles and rectangles may extend into the padding |
| Lucide, Tabler | 24, 2px stroke | at least 1 | no keylines; "similar optical volume to a circle and a square", 2px between elements |

What carries over to any style:

- Pick the keyline by silhouette: round → circle, boxy → square, tall → portrait, wide → landscape.
- **Rectangles read heavier.** A body that fills its box edge to edge (a plain rectangle or square) looks bigger than a round, pointed or open shape of the same outer size. Draw fully rectangular bodies about one step inside the keyline, the way the square keyline is smaller than the circle. Compare in the x-ray at real size, beside neighbours.
- **Fill the keyline by default.** Draw the body at the keyline's full size. Narrower or smaller needs a reason you can state (a simple glyph, room for a second icon, a round extreme); "it's a book, books are slim" is not one.
- **The keyline wins over the real object's proportions.** A credit card is 1.6:1 in life, but drawn that way it comes out thin and small beside its neighbours. Draw it clearly as "not a square" at the landscape keyline, and space its inner lines evenly. Icons in a set share a visual rhythm; they are not scale drawings.
- The circle is the largest keyline and the square the smallest (about 0.86-0.9 of it); rectangles take the circle's size on the long side and about 0.7-0.8 on the short side.
- Padding is for optical sizing, not empty by law: round and pointed extremes may enter it, flat edges stay out.
- Orthogonals (the center lines at 90° and 45°) are where main strokes and diagonals want to sit.
- A profile's `keylines` are these four sizes for its grid, measured from the set when references exist. Treat them as a starting point, not a hard rule; several of the systems above say the same.

## Size (soft)

- Icons share an outer size range, not one exact size. The profile's `size` gives it.
- Simple glyphs (check, chevron, plus, a plain arrow) are usually drawn a bit smaller than full icons.
- Round and pointed extremes may overshoot the usual margin; a flat edge may not. A circle at the same outer size as a square looks smaller.
- **Size by the rubber band, to catch anomalies.** Outer size alone misses icons that touch the keyline with a tip and still look tiny. Stretch a rubber band (convex hull) around the ink: the share of the slot it covers is the icon's visual size. An icon far under the set's median looks like a mistake next to its neighbours: scale it or open the shape up. Two limits: a keyline it already reaches stops the scaling (a slim icon at full height is slim, not small), and **icons with few points are not scaled up to match**: a check, a chevron or a plus blown up to the hull of a full icon turns heavy and crude. The tool's `small` note applies both.
- Don't judge consistency by amount of ink. What makes icons feel like one set is **density of lines, number of shapes and level of detail**. Compare against the profile's `detail` range and against neighbours in the render.

- **Body, core, additions.** Read a compound object as primitives and build in that order: the main body as a clean rectangle or circle on the grid, centered in the frame; the inner feature (a lens, a keyhole) centered in the body; additions (a camera's tab, a calendar's rings) attached last. Additions hang off the body toward the margin; they don't move it, resize it or re-center it. This keeps the geometry regular: equal margins, a centered core, symmetric radii.
- **Four kinds of curve. Know which one you are drawing.** In a rounded style everything looks like a curve, but curves do four different jobs, and treating them all as "round it" is the mistake:
  1. **Shape curve**: the curve is the form itself: a circle, a bowl, a bell's dome, an arc. It follows the object, not the style.
  2. **General rounding**: the style's corner radius on constructional parts: bodies, lids, frames, doors. This is what makes a set consistent, so it uses the profile's `radii` and nothing in between.
  3. **Reduction**: a deliberately tighter or sharp corner, a step back from the general rounding. It is a tool, not an oversight: use it for acute angles (arrow heads, tips, checks, folds), for small parts that the general radius would turn into blobs, and where the sharp corner is the sense (the comment's one corner). Don't round everything you see; don't leave a reduced corner where the general radius fits and nothing calls for sharpness.
  4. **Full rounding**: the radius is half the part: pills, capsules, round ends, knobs. It exists in any style, sharp ones included, because it is a way of shaping a figure, not a corner treatment.

  The report's `rounding` line sorts every curve of an icon into these. A decorative or added part with curves doesn't compensate for square corners on the construction.
- **Dots: rarely, and slightly larger.** An icon has construction parts, which make the shape, and significant parts, which make the sense. A dot earns its place only as a significant part: a real clue the icon needs (a cart's wheels, a ladybug's spots, a pin's point, a wallet's snap). Never add a dot to fill space or as detail nobody needs and nobody will see at real size: no rocket windows, hinge dots, rain, sparkle. If the icon reads without the dot, leave it out. When a dot is right, draw it as a zero-length line with round caps (`M6 14h.01`) and give it its own `stroke-width` of about 1.33× the set's stroke (the profile's `dot_scale`), because a dot at stroke width looks smaller than the lines beside it. The x-ray reports dots at the wrong size and icons with more than two dots.
- **Details stand clear or go.** A dot or small mark that sits on a line or overlaps it (a point on the end of a chart line, a knob on a slider track) merges into a blob at real size and adds no meaning. Give it the full safe stroke of clear space, or delete it. The x-ray reports this as `dot`.
- **Drop the short side instead of cutting.** When a part sits on a line near one end (a slider's knob on its track), push it further to that side and drop the short stub of the line completely. One long line plus the part reads cleaner than a line cut in two. Alternate the sides between rows (right, left, then center if there is a third). And prefer fewer rows: two slider rows with ring knobs say settings; three are usually too complex.
- **Cut to highlight.** The real cut is not only for combined icons. Where a line runs into the part that matters (a slider's track into its knob), cutting the line back so one full stroke width stays clear around the knob makes it stand out and read first. Use the same mask technique; a filled cut-out is a dot in the mask (`M9.5 3.5h.01`) with a wide stroke.
- **Curves don't shadow curves.** Two curves that overlay, nest closely or run alongside each other (scallops hugging a dome) turn into mush at real size. Make curves meet at points with a clear angle, or keep them well apart; prefer one clean curve to two competing ones.
- **No leftover tails.** Every end of a line should be there for a reason: it meets something, or it is a feature of the object. A stub that runs on past the last junction (a key's shaft continuing beyond its last tooth) means nothing and reads as noise; end the line in the feature instead.
- **Attachments never outweigh the forming shape, together.** Count paired parts as one mass: two handles, two ears, two wheels. If together they carry more than the shape they hang on, the icon reads as its attachments. Make the forming shape bigger or the attachments smaller. And place attachments by eye on the shape, not by its box: when the shape's top is curved or rounded, an attachment centered on the box looks dropped, so move it up onto the straight part.
- **Hierarchy of parts.** Visual weight follows importance: the part that carries the meaning gets the most length and area, and secondary parts (a funnel's spout, a bubble's tail, a stem) are kept short. Spend curves on the main shape. The smallest part (a bell's clapper, a keyhole, a button on a device) should be the simplest atom that still reads: a short line or a trimmed shallow arc. A small part drawn as a full curve competes with the icon it belongs to. It also grabs the visual balance: balance the icon on the sense-forming part (the bell's dome and rim) and let the minor part hang off it, rather than centering the box that includes it.

- **Arcs are not half circles.** A shoulder line, a dome, a bowl drawn as an exact half circle looks swollen and tall. Use about a third to two fifths of a circle (120°–144°) on the same chord: a larger radius, a flatter curve. The canonical bust in this skill: head r2.75 at 8,4.75; shoulders `M2.5 14A5.783 5.783 0 0 1 13.5 14` (2/5 of a circle). A full half circle stays only where the shape is round by nature (a pill end, a ring).
- **Know the glyphs people read.** A question mark is a hook over the top, a short stem, and a dot below; a curl that ends in a point is not one. Use the forms people already read: @, ?, !, #, check, plus.
- **Paired or repeated round shapes in a row read as a paw.** Three heads over one shared arc reads as a cat's paw or a three-headed monster. For a group, show one full person in front and the others only by their edges, or overlap them, so the heads don't line up as equal circles.
- **Soften sharp angles.** Where two pieces of one line meet at an acute angle (under about 80°: a pencil tip, a crown peak, a bell's flared foot, a bookmark notch, the corner where an arc meets a flat base), round the corner 0.5–1px. At 16px an unrounded acute corner reads as a spike, and a little rounding gives a soft "soap" shape. Crossings (an X, an hourglass neck) are not corners: keep them. The tool flags these (`sharp`), and `icon.py soften <svg> --r 0.75` rounds them.
- **A ring on a rectangle's corner sits on its diagonal.** When a ring badge overlays a rectangle's corner without cutting its lines, or when it replaces the corner (inject), its centre is the corner point. It may move in towards the rectangle, but by the same distance both ways, along the corner's diagonal. Balance ignores the ring: the rectangle alone is centred, and `balance --by auto` does this for combined icons. The checker warns when a ring is off the diagonal (`ring`).
- **Inject instead of cutting.** A second icon in a ring (an arrow, a clock) can replace the primary's corner: the ring takes the corner's place, and the primary's lines end exactly on the ring, as joins. No gap is cut around it. This is the fourth way to combine, next to the three cuts, and it suits round action badges.
  Inject only when the ring sits on the corner itself (offset up to about a stroke). A ring moved deeper inside the shape is cut around instead: the shape's lines are point-cut by the ring's rubber band plus the safe line.
- **Optical alignment of ends.** A flat line end beside a round edge (a track under a pill) sits about half a stroke inside that edge. At the same x, the line's full width meets the edge while the curve touches it at one point, so the line looks further out. A pill works the same way: its round ends add width that it doesn't optically fill. So a row aligned to a pill's width (a slider under a toggle) is shorter on both ends, about half a stroke each, and balancing counts the pill by its optical width, not its box.
- **Arrow heads are never small.** An arrow head is the part that carries the meaning, so it reads first: barbs at least 3px at 16px (about twice the stroke plus a bit), and the same length in every arrow of the set (the set memory's `arrow_barb`). A small head on a long curve reads as a stray tick.
- **Arrow heads follow the shaft.** A head sits on the shaft's direction at the tip. On a curved shaft, use the chord of the last stretch, one head-length back from the tip, to the tip. The tangent at the very end points outward from the curve and makes the head look bent off. Never use the direction to the center. Both barbs are the same length at the same angle either side. A head rotated a few degrees, or with one barb shorter, reads as broken at 16px. The tool flags it (`arrow`).

## Optical balance (soft)

From testing these models on a designer's hand-balanced 25-icon set, asking which "center" lands on the frame center. One set, so treat it as a starting point and re-check against the style in front of you (the profile's `center` counts show how its own icons behave):

| Model | What it is | Result |
|---|---|---|
| Bounds | center of the outer box | best default: 19/25 within 0.25px |
| Trimmed bounds | bounds ignoring the outermost 5% of ink on each side | best for lopsided icons, smallest worst case |
| Dominant symmetric shape | center of the largest closed, fully symmetric part | right when that part carries the icon |
| Rubber band (convex hull centroid) | center of the hull stretched around the ink | right for a body with a small protrusion (a battery and its terminal): the protrusion barely moves the hull, so the body stays near the middle |
| Ink centroid / blur ("squint") / enclosing circle | mass-based | fit worse; would lift triangles by 1px+, which that designer does not do |

So:

1. **Start box-centered.** Most good icons are.
2. **Compare opposite sides by how they meet the bound.** The report's `sides` line gives contacts and extent per side. A side that meets its bound with several ends or a flat edge reads heavier than a side with a single tip. Shift toward the single-tip side until the icon looks centered. Trimmed bounds puts a number on this.
3. **If the biggest part is fully symmetric** (a circle, a square), center mostly by that part and let small attachments (a handle, a badge) hang off it.
4. **Rays give size, not weight.** Single lines pointing at the boundary (a bulb's rays, a horn's sound lines, a sun's spokes when the disc is small) extend the bounds but add almost no mass. Balance on the body and let the lines reach the edge; a box-centered bulb-with-rays ends up low and small.
4b. **Weight is not outline.** A thin arc's extreme point weighs almost nothing; closed small shapes (pills, cups, knobs) read as solid and weigh a lot. Headphones balance on the two cups, not on the box that includes the band's top. Estimate where the mass is, put that near the middle, and let light parts overshoot.
3a. **Which shape forms the centre.** Usually, not always: if most of the icon is one closed shape and the other parts are too small to add weight, that closed shape forms the centre. Centre its bounds and let the small parts hang toward the margin. When other parts stick out far enough to carry weight of their own, they count, and the whole icon is balanced. `balance --by auto` uses this "forming" model when the largest closed stroke holds at least 60% of the line length and nothing sticks out of it by more than 1px, or when `data-center` says "forming".
4a. **If a compact body carries a small protrusion** on one side, balance by the rubber band rather than the box, and let the protrusion hang toward the margin.
5. **Textbook mass rules are optional.** Shifting a play triangle toward its point or lifting a warning triangle are style choices; check what the references do before applying them.
5a. **Quadrant weights don't decide balance.** Splitting the slot into four and weighing the ink was tried and dropped: the designer found it useless. Balance by the models above and by eye. The x-ray inspector still shows the four weights as information only.
6. **Rebalance after every change.** Removing a dot, shortening a tail, cutting a part or adding a badge changes the bounds and the weight. A fix is not finished until size and center are decided again by the icon's own rule (`icon.py balance`, then look). Balance is the most important thing in an icon; an icon that was fixed and left where it stood is still wrong.
7. **When the model is unclear, let the designer pick.** Often nobody can say in advance which model is right, and a designer won't give numbers. The review page's Centers tab switches the icon between models live and keeps the pick; ask for the Picks text and apply it with `icon.py balance --picks`. Record a pick that repeats as a rule in the profile.
8. The tool flags centering only when *no* model fits. That means "look again", not "wrong".

## Combined icons (soft)

Two icons combined into one: user-plus, user-check, bell-plus, bell-off. The **primary** icon carries the subject; the **second** icon adds sense to it.

- **Three ways to cut. Pick by what is cutting.**
  1. **Point cut**: put two points on a stroke and remove the piece between them. The stroke stays a normal stroke with its normal caps at the new ends, and those caps keep the safe line from every other stroke. Use it whenever one line has to stop for another.
  2. **Combined icons**: take the second icon's rubber band (the hull stretched around it), grow it by the safe line, and point-cut every stroke of the primary where it enters that area. Then remove the small pieces left over (shorter than two strokes). `icon.py clip` does exactly this (`--cutter "part,part"` when the cutter is not the badge, e.g. a front person cutting the one behind). Place the second icon so its rubber band doesn't reach parts that must stay whole (a head).
  3. **Shape cut**: knock the second icon's shape, grown by the safe line, out of the primary with a mask. Only for filled icons or icons combined with fills.
  - **Exception: a cross line** (a slash; horizontal, vertical or diagonal) cuts with its shape, not with points, and may cut one side only.
- **The primary stays the same every time.** It is the standalone icon, same size, same position, in every combination, so nothing jumps when icons swap. It is never shrunk or pushed aside to make room.
- **The second icon cuts into the primary, with a real cut.** Don't shorten the primary's lines by hand and leave round caps: knock a band **three stroke widths wide** along the second icon's path out of the primary, so the cut edges follow the second icon's shape and one full stroke width stays clear on each side of it. In SVG that is a mask, and the primary's own paths stay untouched:

  ```xml
  <mask id="cut"><rect width="16" height="16" fill="#fff"/>
    <path d="M2.5 2.5l11 11" stroke="#000" stroke-width="4.2"/></mask>   <!-- second icon at 3x width -->
  <g mask="url(#cut)"> ...the standalone primary, unchanged... </g>
  <path data-level="badge" d="M2.5 2.5l11 11"/>                          <!-- second icon itself -->
  ```

  The x-ray reads the mask, draws the cut and measures the cut ink.
- **Complex second icon: trim the lines, don't knock a shape out.** The shaped cut is for a second icon that is one simple cross line (a slash, a check, a plus). When the second icon is complex (an arrow, a lock, a key, a pencil, a ringed mark), a circle or blob knocked out of the primary looks bad. Instead simply end the primary's lines before the second icon: each line stops with the style's cap (a flat cap is fine too), about one stroke width clear of it, and pieces shorter than two strokes are dropped. No mask at all. `icon.py clip icon.svg` does it from the elements marked `data-level="badge"`.
- **A shaped cut needs a steep crossing.** The cut band severs a line cleanly only where it crosses it at a good angle. Where the line runs nearly along the band (a shoulder or a dome under the arm of a plus), the band shaves its side over a long stretch and leaves a sliver. Then don't cut: end the line before the second icon with its normal cap (`icon.py clip`). The tool flags a half-cut entry longer than one stroke width as `partial-cut`.
- **One shape makes the cut edge.** The edge of a cut is the second icon's band and nothing else. When a leftover tail has to go, remove it with an extra mask stroke that starts inside that band, with a butt cap, so its own end never shows. An extra stroke that starts outside the band adds a second curve to the edge, and the cut looks hacked from several shapes. After changing a cut, delete the old cut shapes instead of stacking new ones on top.
- **Clean cuts only.** A cut must sever a line all the way across. Two traps make dirty shapes: a **partial cut**, where the band only shaves the side of a line or bites a notch out of it (`partial-cut` in the x-ray), and a **leftover**, a short tail or corner that survives beyond the cut (`nub`). Fix a partial cut by removing that stretch of the line entirely or by moving the second icon; fix a leftover by adding one more black stroke to the mask over the tail. When the second icon lands on the end of a line, remove the rest of that line past it rather than leaving a stub. Give each icon's mask its own id only if several icons are inlined by hand in one page (the x-ray page does this itself). For tools that can't keep a mask, flatten with a boolean subtract.
- **Choose the place per primary:** put the second icon where the cut-off removes the fewest lines and touches the sense of the icon least. Cutting one line in one place beats cutting three; cutting a shoulder or a rim end beats cutting a head or the feature that makes the icon recognisable. `icon.py slot primary.svg --style style.json` lists the four corners with what each would cut, by level; use it, then judge which cut hurts the meaning least.
- **The second icon is its own icon, not a detail of the primary.** An arrow next to a picture is not part of the picture. So give it room: make it big, push it out into the corner, even past the primary's outline up to the frame margin, and clear more of the primary around it. A second icon tucked inside the primary's outline reads as one of its details and disappears.
- **Size the second icon to be read, not to fit:** 40–55% of the frame across (6.5–9 on a 16px grid). Keep that size the same across the set.
- **Strike-through** (bell-off, eye-off): the slash runs through the frame center over the standalone icon. The slash is the one case with a **one-sided cut**: knock out a band on one side of the slash only (from its centerline outward by one and a half stroke widths, so one full stroke stays clear), and let the icon's lines on the other side run into the slash and connect to it. In the mask that is the slash's path shifted sideways by 0.75 stroke, drawn 1.5 strokes wide. This works for a single cross line only; crosses, badges and other cut-offs are cut all round. Fix the slash once for the whole set (angle, direction, end points, which side gets the gap) and reuse it unchanged.
- Mark the second icon's elements `data-level="badge"`; the x-ray then stops judging the combined icon's centering, because the primary's position is given.

## At real size (hard)

Look at the 1x tile. If two lines merge, a counter fills in, or the metaphor is unreadable, simplify: fewer strokes, bigger gaps, drop the least important detail. Detail that only shows at 8x zoom is noise.

## Soft rules

These come from what the designer approved and rejected. They guide the drawing; they are not errors. Break one only for a reason you can name.

- **One rounding style.** The set has one corner radius (its `radii`, r2 here). Small parts use the set's reduced radius (`radii_reduced`: r1.25, or r0.75 for softening). Pills are full round. Any other radius is off the set (`radius` warns). A big frame with r2.5 next to one with r2 reads as two sets.
- **Content inside a frame sits in its middle.** Equal paddings left/right and top/bottom, measured from the frame's centreline to the content's ink. If a part sits off-centre (a "today" dot, a badge), put it on a clear grid position on purpose. Content that is almost centred, off by half a pixel, looks wrong (`inner` warns).
  Measure inside the right space: a full rule (a header line, a spine) splits the frame, and the content centres in its part. Content standing on an edge counts as anchored on that axis. In a round frame, centre on the circle's centre; hands that pivot there are centred by their pivot, not by their ink. An off-centre placement chosen on purpose is marked `data-inner="placed"` on the root, which skips the check.
- **Lengths are equal or clearly different.** Two lines of almost the same length (3 and 2.5) add noise without adding information. Make them equal, or make the difference obvious (3.5 and 2). The same goes for sizes, gaps and positions that are nearly but not exactly centred: a group that "pretends" to be centred and is off by half a pixel looks wrong.
- **Compound, don't place side by side.** Two icons that just sit next to each other (an eye with a bookmark floating below it) read as two icons. Overlap them: the second icon goes into the main one's corner, and the main shape goes behind it, cut by its rubber band plus the safe line.
- **Parts must add up.** Read each part on its own: if the parts are just a rectangle, a wave and a pen, they don't say "signature". Use the convention people know (an X mark on a signature line), or connect the parts so they act together (the scribble ends at the pen tip). Parts that only sit next to each other carry no meaning.
- **What's inside says what the frame is.** The same rounded rectangle reads as a calendar with date dots, a document or card with lines, and a photo with a peak and a sun. Choose the inner content for the meaning first, then draw it. Lines inside a frame read as text, so don't use them where text isn't meant.
- **Details stay light.** In approved icons the inner details (level 2) add up to at most about 40% of the main shape's line length, and a second icon or badge to about 40–50% of that length. Above that, the detail competes with the main shape (handles heavier than the trophy, a chart filling the book). The checker notes it (`details`).
- **A variant changes the outline.** Two variants that differ only in small details are one idea twice. Change the main shape itself: its outline, rounding, proportions or construction (a flared bell against a straight one), then let the details follow.
- **Combining two icons, in order of preference:**
  1. Put the second icon in a ring set into the main shape's corner (inject).
  2. Cut with the second icon's rubber band plus the safe line, then a point cut.
  3. Use a shape cut, only with fills.

  The second icon is its own icon: about 40–55% of the frame and out in the corner. Simple glyphs like a check or a plus can be smaller.
- **Shared parts keep their proportions.** People (the canonical bust: 2/5 shoulders, short neck), bells, comment bubbles, the @ and other parts used across a set keep their canonical shape whenever they are scaled, repeated or combined. Scale the whole part, never stretch one piece of it.
- **Natural proportions for known shapes.** An eye is an almond of about 3:2 (13 x 8.5 at 16px), not a thin slit; when there is room, give a shape its natural ratio, and keep the same shape at the same ratio across the set.
- **A badge must be seen at 1x.** A second icon (a play triangle, a check, a ring) needs 40–55% of the frame across (6.5–9px at 16). Smaller, nobody sees it; push it into the corner and cut the primary rather than shrink it.
- **A loop arrow (reload, repeat, sync) is built one way.** The designer's construction:
  - The loop is three quarters of a circle, with a 90° gap.
  - The arc ends at the 45° point.
  - A straight runs on from there along the tangent, about three quarters of a tail long (a third of both tails together).
  - The head is an L: two tails at 90°, symmetric on the straight. Each tail is about 0.6 of the loop's radius, so the tip lands outside the circle, in the gap.
  - Size the loop so its tails meet the set's arrow length, rather than shrinking the tails to fit a small loop.
  - Never turn the head off the straight, and never set the head right on the curve.
  - **A two-arrow loop (update, sync)** is the same construction twice, rotated 180°. Each arc runs back from its head's 45° point by about 120°, ending a little past the horizontal, so a clear gap separates it from the other arrow's head. The tails stay axis-aligned (horizontal and vertical) because the straights run at 45°.
- **Small figures: concave ones stay sharp, convex ones are well rounded.** A small closed figure with concave corners (a star, a sparkle) keeps sharp points: rounding smooths it into a blob at 16px. A convex one (a play triangle) gets generous rounding, about 1px, more than a normal corner. `soften` and the `sharp` check follow this.
- **A cut leaves one stroke width on every side.** When a second icon cuts the main shape, the clear space between the cut line ends and the second icon is the safe line plus half a stroke: one stroke width (1.4 at stroke 1.4). Tighter, the cut reads as a collision; much wider, the shape scatters into fragments. `clip` uses this by default, and the gap check holds cuts to it.
- **Parts that pair keep closer to each other than to anything else.** Two arrows of a swap sit at the minimum gap that keeps the safe space (about 1.0 clear). If they stand further apart than the distance to the main shape's content, they stop reading as one sign. Bring them closer or clear the content.
- **The idea is the specific thing a person would point at.** For each name, list the real objects and gestures people connect with it, and prefer a specific object with character over an abstract sign: a ring, a pulse or a chip says little on its own. Check the idea against the meaning, not against a reference that shares the name.
- **A second icon is a real icon.** Next to a main shape it is drawn at roughly 40–55% of the frame and placed in whichever corner it cuts least, top or bottom. A badge shrunk to a token is noise.
- **Shared objects are built once.** When several icons in a set share an object (a book, a page, a bell), define its construction once and reuse it exactly; the variants differ only by the sign or badge.
- **Inner content is bold and simple.** A few large marks (filled dots, a thick needle, one big sign) read at 1x; many thin lines read as text or noise.
- **One secondary sign at most.** A main shape carries one second icon or one inner sign, never two (a card with a question mark and a sparkle is overloaded). When a name needs two ideas, merge them into one glyph (a question mark whose dot is the sparkle) or drop the frame. Never merge into the main shape's defining part: a bust whose head became a question mark lost its sense as a person.
- **A second icon is one element when it can be.** Strip the second icon to the parts that carry its meaning (a bell is its dome and rim; the clapper goes). A small extra part competes with the main shape, and the space it frees makes the second icon bigger.
- **Too much symmetry loses the sense.** Content arranged into a perfectly symmetric block (a centred pill over a centred row of dots) turns abstract and starts to read as a face or a device. Keep the natural asymmetry of the meaning: an event spans some days, not the whole week.
- **Fixed signs scale as a whole.** When a sign such as "!" or "?" grows, its stem, gap and dot grow together. Lengthening only the stem breaks its proportion.
- **Dots stay on their grid.** Dates and other dot grids keep columns and rows aligned. When a dot has to go (for a badge or a cut), remove it from the end of its row, so every remaining dot still sits under the one above it.
- **A second icon may cut deep.** When the main shape stays readable, let the second icon cut through to its middle (a check cutting the eye through its centre). A badge that only nibbles at an edge looks stuck on.
- **Arrow tails are generous.** At 16px with a 1.4 stroke, an arrow tail is about 3.6, not the minimum. Chevrons without a shaft use the same tail length as the arrows. Short tails were the most common note on the sm set.
- **A standalone pair uses its space.** When an icon is only a pair of parts (sort, swap, compress arrows), spread them to use the frame, with about 2px or more of clear space between them. The rule that paired parts stay close holds only when the pair shares the frame with other content.
- **Crossing paths follow the cross-line rule.** When two lines cross (cross-path, shuffle), one passes over and the other is cut around it, so they read as two layers.
- **Repeated marks overlap as one sign.** A double tick reads as one sign when the second tick overlaps the first, with sharper angles, not when two small ticks sit side by side.
- **Every part earns its place.** Delete a line that only fills space: a centre line in a task list, a second text line in a small card, an inner fold on a page that already carries a badge.
- **A name that is a type of object needs its defining feature.** A root key is more than a key, and a briefcase has its clasp. If a drawing is "just a key", it has lost what the name adds.
- **Digits and letters are typography, built on one construction.** Set one cap height and one width for every round glyph, keep a narrow 1, and leave at least one stroke of clear space between glyphs. Build bowls from true arcs joined to straights by their tangents (a 2 is an arc that turns into one diagonal; a 3 is a smaller top bowl over a larger bottom bowl). Squashed or improvised curves read as "bad geometry" at once.
- **A corner badge takes all the corner it can.** A clock or other badge in a corner goes as far out as the safe zone allows and at the top of its size range (r about 3.8–3.9 at 16). Its inner parts (clock hands) keep one stroke of clear space to the ring, so a bigger badge gets longer hands, not hands that touch.
- **A table inside a page sits in the page, not across it.** Put the grid in the lower part of the page body: row rules can meet the page sides, but a column rule starts below the first row rule and never runs through the fold or the empty top.
- **A check mark's long arm is about 1.7 times its short arm.** A longer arm reaches up and reads as a stray tail, above all when the check is a badge on another shape.
- **Braces and brackets have round points.** A curly brace's point is made of two small arcs that meet, at the set's small radius, never a sharp chevron.
- **Two rejections of one idea mean change the idea.** When the same metaphor is voted down twice after real fixes (braces for "object" failed three times), stop polishing its geometry and draw a different, more general sign (a cube for "object"). Say in the `<desc>` that the idea changed and why.
- **A line through the middle makes a shape dirty.** A stand or axis drawn through stacked shapes (a rod through two hi-hat cymbals) crosses every part and reads as noise. Start such a line below the shapes it carries, or leave it out.
- **Full rings and outward parts read big.** A full circle with parts sitting on or outside its line (a tambourine's jingles) looks larger than neighbours of the same box. Size such icons by the rubber band beside the set, one step smaller.
- **Approved icons are frozen.** Once the designer votes an icon good, later runs reuse that file exactly. A fresh run, a new shared part or a set-wide fix must not redraw it, re-cut it or split its lines. Redrawing approved icons cost a whole voting round of "worse" votes on icons that were already fine. If a new rule flags an approved icon, show a before/after and let the designer decide; don't fix it quietly. When new shared parts would clash with approved icons, the approved icons win.
- **One slash per set.** 45°, top-left to bottom-right through the frame center ((2.5, 2.5) to (13.5, 13.5) at 16), cut back on the upper-right side. Never mirrored or re-angled per icon.
- **Settings is not a dial.** A dial with a pointer reads as a timer: settings is a gear, two slider rows, or a rounded hexagon with a ring inside.
- **A reminder is a notification** (bell, badge), never a clock, alarm or timer.
- **Check the second reading after a redraw.** A bug without feelers plus a band reads as theta; a compass with a cross bar reads as the letter A.
- **Repeated rows follow one rule** (slider knobs right / left / center, matching widths), and elements stacked in one icon share a width with aligned outer edges.
- **Different shapes say different parts** of one whole (departments: triangle, circle, square) better than repeated equal shapes; size them optically equal.
- **A touching end gets a decision:** land it exactly on the line or pull it clear. Never snap it onto a frame it was not meant to join.
- **Small people in a group** keep the canonical bust proportions; a small head keeps its neck at the safe-stroke minimum.
