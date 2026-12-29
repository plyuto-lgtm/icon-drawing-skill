"""Exact safe-line gate.

One definition, two numbers:
  Two points of ink may be closer than the safe line (centerline distance < 1.5 x stroke, i.e. less than half a
  stroke of clear space) only if they are one continuous drawing that turns no sharper than MIN_ANGLE between
  them: the way along the drawing (strokes, T-joins, crossings) is at most 1 / sin(MIN_ANGLE / 2) times their
  straight distance. That is exactly the wedge any join of at least MIN_ANGLE must have near its vertex
  (arrow heads at 45 degrees pass); a hairpin (a lens tip, a folded stroke), a line meeting a curve at a shallow
  angle, and two separate strokes don't. Right at a join or a sharp tip, ink may merge up to TIP strokes from it
  (the way between the two points is at most 2 x TIP strokes): that is the join itself, nothing more.

One exception, facing arcs: two arcs that bulge towards each other (a head over shoulders, two heads side by side)
come closest at one point only, so half the safe line (a quarter stroke of clear space) is enough between them.
Nested or parallel arcs, and a line near an arc, keep the full safe line.

Everything else is a breach: two strokes that come close without joining, the arms of an acute join beyond the
join, a stroke folding back on itself, a dot near a line. Apart from facing arcs there is no per-case allowance
(no blind radius around joins), so what it accepts is exactly what the definition says.
"""
import math
import numpy as np
from scipy.spatial import cKDTree
from svgpathtools import Arc

STEP = 0.1       # sampling step along every centerline (px)
TOUCH = 0.12     # points of different strokes this close are joined (T, crossing)
MIN_ANGLE = 40   # degrees: the sharpest join whose near-vertex wedge is accepted
TIP = 1.5        # x stroke: right at a join or sharp tip, ink may merge this far from it (the designer: "a few stroke widths away from the join it keeps the full distance")


def sample(strokes, step=STEP):
    """centerline points of every stroke and the edges between consecutive samples (per segment, no arc-length
    inversion: fast and robust). ctr: the arc center of each sample, nan for anything that is not an arc"""
    pts, sid, edges, ctr = [], [], [], []
    for k, sp in enumerate(strokes):
        if sp.length() < 0.1:  # a dot
            pts.append(sp.start); sid.append(k); ctr.append(np.nan)
            continue
        base = len(pts)
        for x in sp:
            L = x.length()
            if L < 1e-6:
                continue
            n = max(2, int(math.ceil(L / step)) + 1)
            ts = np.linspace(0, 1, n)[(1 if len(pts) > base else 0):]
            for t in ts:
                pts.append(x.point(t)); sid.append(k)
                ctr.append(x.center if isinstance(x, Arc) else np.nan)
        m = len(pts) - base
        edges += [(base + i, base + i + 1) for i in range(m - 1)]
        if abs(sp.start - sp.end) < 0.02:
            edges.append((base + m - 1, base))
    return np.array(pts), np.array(sid), edges, np.array(ctr, dtype=complex)


def facing(p, q, cp, cq):
    """both points are on arcs, and each arc's center lies away from the other point: the arcs bulge towards each other"""
    if np.isnan(cp) or np.isnan(cq):
        return False
    return ((cp - p) * (q - p).conjugate()).real < 0 and ((cq - q) * (p - q).conjugate()).real < 0


def breaches(strokes, widths, sw, visible=None):
    """Return [(clear_px, needed_px, point)] for every place the safe line is broken.
    widths: stroke width per stroke (dots have their own). visible: optional bool mask per sample (cut ink)."""
    P, S, E, C = sample(strokes)
    if visible is not None:
        keep = visible(P)
    else:
        keep = np.ones(len(P), bool)
    xy = np.c_[P.real, P.imag]
    tree = cKDTree(xy)
    adj = [[] for _ in range(len(P))]
    for a, b in E:
        adj[a].append(b); adj[b].append(a)
    for a, b in tree.query_pairs(TOUCH):  # joins: T-ends and crossings, between strokes or within one (a ring closing on its handle)
        adj[a].append(b); adj[b].append(a)
    rad = np.array([widths[s] / 2 for s in S])
    reach = rad.max() + sw / 2 + sw  # the largest distance that can still be a breach
    out = []
    seen = set()
    pairs = tree.query_pairs(rad.max() * 2 + sw / 2, output_type="ndarray")
    if len(pairs):
        dd = np.abs(P[pairs[:, 0]] - P[pairs[:, 1]])
        pairs = pairs[dd < rad[pairs[:, 0]] + rad[pairs[:, 1]] + sw / 2 - 1e-6]
    hot = np.unique(pairs) if len(pairs) else []
    for a in hot:
        if not keep[a]:
            continue
        near = tree.query_ball_point(xy[a], reach)
        cand = [b for b in near if b != a and keep[b] and abs(P[a] - P[b]) < rad[a] + rad[b] + sw / 2 - 1e-6]
        if not cand:
            continue
        # the way along the drawing from a, bounded: Dijkstra up to the longest way that could still be allowed
        R = 1 / math.sin(math.radians(MIN_ANGLE) / 2)
        lim = max(R * max(abs(P[b] - P[a]) for b in cand), 2 * TIP * sw) + 1e-6
        dist = {a: 0.0}
        heap = [(0.0, a)]
        import heapq
        while heap:
            d0, u = heapq.heappop(heap)
            if d0 > dist.get(u, 1e9) or d0 > lim:
                continue
            for v in adj[u]:
                nd = d0 + abs(P[v] - P[u])
                if nd < dist.get(v, 1e9) and nd <= lim:
                    dist[v] = nd
                    heapq.heappush(heap, (nd, v))
        lim2 = 2 * TIP * sw
        loc = {b for b in cand if dist.get(b, 1e9) <= max(R * abs(P[b] - P[a]), lim2) + 2 * STEP}
        for b in cand:
            if b in loc:
                continue
            key = (min(a, b), max(a, b))
            if key in seen:
                continue
            seen.add(key)
            clear = abs(P[a] - P[b]) - rad[a] - rad[b]
            need = sw / 4 if facing(P[a], P[b], C[a], C[b]) else sw / 2
            if clear < need:
                out.append((clear, need, (P[a] + P[b]) / 2))
    # keep the worst breach per neighbourhood
    out.sort(key=lambda x: x[0])
    picked = []
    for c, need, z in out:
        if all(abs(z - z2) > 2 * sw for _, _, z2 in picked):
            picked.append((c, need, z))
    return picked
