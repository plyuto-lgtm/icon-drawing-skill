# Composition for minimal icons

General composition principles, cut down to what still works inside a 16–24px square, then what one designer's examples show. Read before choosing a form and again before handing over. These explain *why* the rules in `rules.md` exist; when the two disagree, the designer's rules win.

## Principles

1. **Visual weight is not area.** Weight comes from size, darkness (ink density), closed shapes, isolation and position. An isolated small element weighs more than the same element among others (a lone dot pulls hard). Elements higher up and further from the center weigh more. Diagonals feel more active than horizontals and verticals. Use this to predict where an icon will tip; `icon.py`'s quadrants measure the ink part of it.
2. **Balance: symmetric by default, asymmetric on purpose.** Most interface icons are symmetric and therefore static and calm, which suits UI. An asymmetric icon (a pin, a bell with a badge, an arrow) balances one dominant element against lesser ones on the other side; it needs an explicit counterweight, not just centering by bounds.
3. **Simplest reading wins (Prägnanz).** People see the simplest whole that fits the marks. Three circles over an arc becomes a paw; a ring with a stem becomes the letter a. Check what the simplest reading of the drawn marks is, not what was intended.
4. **Closure lets you leave things out.** The eye completes a shape from enough of it, so a cut line, a three-quarter circle or an open corner still reads as the whole. That is what makes cuts and badges possible. Remove at structural points (a quadrant end, a corner), so the missing part is obvious to complete.
5. **Figure and ground are both drawn.** Counters, gaps and the space between parts are shapes too. Keep them even and open. A cramped corner reads as dirt, and a counter that closes up at 1x turns a ring into a blob.
6. **Proximity and similarity group things.** Equal elements close together read as one group, which is how a row of equal heads turns into a paw. Make the main element different from the rest in size or position, and keep unrelated parts a clear gap apart.
7. **No tangents.** Edges that just touch, lines that end exactly on another line without joining, and shapes that kiss the frame flatten the drawing and read as mistakes. Either join clearly (T, corner, crossing) or separate clearly, by at least the safe stroke. Near-alignments (two edges 0.2px apart) are tangents too: align them exactly or move them apart.
8. **Silhouette first.** At 16px the outer outline carries most of the recognition; inner detail is a confirmation. If the silhouette alone doesn't say the thing, inner detail won't save it.
9. **One focal element.** One primary shape; everything else supports it and stays lighter. When the supporting parts together outweigh the primary, the icon reads as its parts.
10. **Rhythm.** Repeated elements (lines, slots, dashes) use one interval and one length rule. Equal gaps read as order; slightly unequal gaps read as error.
11. **Simple proportions.** Use halves, thirds and quarters of the live area, and snap them to the pixel grid. At icon size the golden ratio is invisible next to grid snapping.
12. **Reduce to the essential.** Every element must earn its place. A detail nobody can see at 1x is noise.

## Balance theory, in icon terms

From Arnheim (Art and Visual Perception) and the work testing it (McManus et al. 2011, Palmer's lab):

- **The frame has a structural skeleton.** The centre, the two axes and the diagonals attract; the edges pull. A part placed near the centre or on an axis feels settled. A part that is almost on an axis but not quite feels like a mistake. Put parts on the skeleton or clearly off it.
- **Visual weight** grows with:
  - **size**;
  - **darkness or density**: more strokes close together read darker, so heavier;
  - **isolation**: a lone dot weighs more than the same dot in a group;
  - **distance from the centre**: the lever arm, so a small part far out balances a big part near the centre;
  - **simple, regular shapes**: a circle or square weighs more than an irregular line;
  - **vertical orientation**: vertical forms weigh more than oblique ones.

  Closed shapes weigh more than open lines, and a line pointing at the edge adds size but little weight.
- **Asymmetric balance works like a seesaw.** The heavier part sits nearer the fulcrum (the centre). Measure it with the quadrant weights, then judge by eye.
- **The optical centre sits slightly above the geometric centre.** A shape centred by its box can look low, so heavy bottoms need a nudge up. Mats are wider at the bottom for this reason.
- **Negative space has weight too.** Equal paddings inside a frame read as calm, and unequal ones as a mistake unless they are clearly intended. That is why the content inside a frame must sit in its middle, or on a clear grid position.
- **Balance is perceived, not computed.** The tool's numbers point; the final call is the eye at 1x.

## The limits of the eye at 1x

- At a normal viewing distance, one CSS px of a 16px icon is about 1.5–2 arcminutes. Normal (20/20) acuity resolves about 1 arcminute, so a single px is near the limit of what the eye separates. On a non-retina screen, anything under a px is drawn as grey, not as a line.
- **Gaps:** a clear gap under about 1px merges at 1x. The safe zone is the floor; aim for 1.0 clear (Lucide's test is that a circle as wide as the stroke must fit in the gap).
- **Parts:** a separate part shorter than about twice the stroke (2.4 at 1.2, 2.8 at 1.4) reads as a speck. Signs (plus, minus, x), arrow heads and text lines need at least 3px to read. The checker flags parts that are too small (`tiny`).
- **Counters:** an enclosed hole under about 1.5px fills in. The checker flags it (`counter`).
- **Density:** many close strokes turn into a dark blot. Blur the 1x preview, and if an area goes dark, remove detail (Lucide's blur test).
- **Detail level:** a 16px icon is drawn for 16px. Detail that would read at 24 or 32 doesn't belong in it (Michelin: at 16px every detail must be at least 1px).

## The grid (one designer's 24px guide)

- **Live area:** 24 frame, padding 2, so the live area is 20.
- **Keylines:** circle 20, square 18, portrait 16×20, landscape 20×16, all with corner radius 2. Keylines are rounded, like the shapes drawn on them.
- **Construction:** center rings 12 and 4, quarter lines at 6, 12 and 18. Diagonals run corner to corner, plus two steeper pairs: (4,0)–(20,24) and (8,0)–(16,24), and their rotations.
- **Scaled to 16px (×2/3):** padding 1.33, circle 13.33, square 12, portrait 10.67×13.33, landscape 13.33×10.67, radius 1.33. The 16px plt-web set is drawn larger than this (square ≈13.8, stroke 1.2), so take the proportions from the guide and the sizes from the set's profile.
- **Keylines are maxima.** Real objects sit inside them: a card 18×14, a phone 12×18 with r3, a tablet 14×18, a monitor 18×13, a document 15×18, a clock circle 16–18.

## What the examples show (24px, stroke 1.6; examples, not rules)

- **Joins and caps:** joins are round. Open lines mostly use butt caps; round caps are for dots and short details. Dots are zero-length strokes with round caps, or 2px dashes with butt caps used in rows (calendar dates).
- **Corner radius:** 2 on most shapes (about 1/9 of the body), 1 on small parts, 3 on phones.
- **Combined icons:**
  - **Badge size and place:** the second icon is about 7–9 of 24 (30–37%). It sits in the bottom-right corner and reaches past the padding to about 22–22.5.
  - **Point cuts at construction points:** the primary is cut back to clean points. A clock keeps exactly three quarters of its circle (the bottom-right quadrant goes). A card or a calendar loses its bottom-right corner: the bottom edge stops near x = 10–11 and the right edge near y = 10–11.
  - **Clearance:** 2–3px of centerline gap between a cut end and the badge, so 0.4–1.4px of clear space.
  - **Badges are bare symbols** (plus, x, arrow, small clock, bust, lock) with no circle behind them in the outline style. The filled style uses a filled disc with the symbol knocked out, which is a shape cut.
  - **The primary is not always untouched:** a document shrank by 1px and moved 0.5px toward the opposite corner to make room for its badge.
  - **No recentering:** combined icons are left where the standalone primary sits, which puts them up to about 1.3px off center by bounds.
- **Header as a line:** a calendar header can be a separate line above the body instead of a line inside it.
- **Centering:** standalone icons are centered by bounds to within half a pixel (pixel-snapped).
