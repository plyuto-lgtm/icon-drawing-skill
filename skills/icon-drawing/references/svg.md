# SVG format

```xml
<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor"
     stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"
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
- Straight edges on the profile's `snap` grid. Outer size = centerline + one stroke width, so centerlines live between `margin_min + stroke/2` and `grid - margin_min - stroke/2` (16px grid, 1.4 stroke, 0.4 margin: 1.1 to 14.9). Diagonal-only shapes can't snap; put their end points on the grid and move on.
- An end that meets another stroke lands exactly on its centerline, or stops short by at least `min_gap` of clear space. Never let a stroke enter another's safe stroke (2× its width) unless they connect or cross: that is the density floor.
