# Batches, agents and set memory

## Speed

Work in batches, not icon by icon:

- **Agents in small, equal groups.** When subagents are available, hand drawing out in two stages: one agent designs and checks the shared parts and 2–3 anchor icons, then parallel groups of about 4 icons of equal difficulty reuse them. Quality comes first. Wall time is the slowest group. Give each agent references/card.md (not the whole skill), the style profile path, the shared parts it must reuse, the icon names and an output folder.
- **Three rounds, enforced.** `make` refuses a fourth round on the same icon within 30 minutes (`--more` only when the user asks for more).
- One file per batch that writes all the SVGs (a short Python script is fine when trigonometry is needed), then **one** `make` over the batch (soften, balance, check and a render sheet in one call), **one** look at the sheet, then fix only what was flagged or looks wrong. Two rounds is normal; three is the limit, and `make` enforces it. The tool itself takes under a second a call; the time goes into turns, so fewer, bigger calls are the whole game.
- **Split by difficulty, not by count.** Wall time is the slowest agent. A family with a shared base and badges (books with links, eyes, people) costs two to three times a group of simple signs: give it fewer icons or two agents.
- **Settle shared parts first.** When several icons share a part (a book, a page, a link, a bell), fix that part's geometry once, at the size where its gaps pass, before anyone draws variants.
- **Each agent gets its own scratch folder** (`/tmp/<group>/`). Shared scratch names let one agent's generator overwrite another's icons.
- **Cut with `clip`, never by hand.** `clip` records the main shape's whole box (`data-home`), so `balance` centres the shape as it stood before the cut; a hand-cut shape looks off-centre by its missing part, and balance leaves it alone rather than push it off the frame.
- Don't narrate. Notes live in the SVG (below), where the x-ray shows them.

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
