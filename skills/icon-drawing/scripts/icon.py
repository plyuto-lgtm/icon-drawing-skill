#!/usr/bin/env python3
"""icon.py - read, check and show stroke icons against a style profile.

  icon.py profile <svg-or-dir>... -o style.json     learn a style from reference icons
  icon.py profile --grid 20 --stroke 1.5 -o style.json   no references: start a style from two numbers
  icon.py check   <svg>... --style style.json       text report + findings (exit 1 on error/warn)
  icon.py xray    <svg>... --style style.json -o x.html   visual x-ray page for the user
  icon.py render  <svg>... -o sheet.png             zoomed grid + real-size previews to look at
  icon.py slot    <svg> --style style.json          where a second icon (badge) would cut this icon least

Needs: numpy, scipy, pillow, svgpathtools.
"""
import argparse, cmath, glob, html, json, math, os, re, statistics as stat, sys, tempfile, time
import xml.etree.ElementTree as ET
from collections import Counter
import numpy as np
from scipy import ndimage as ndi
from svgpathtools import Path, Line, Arc, parse_path

S = 16          # raster samples per icon unit
TOUCH = 0.05    # centerlines this close meet
SMOOTH = 4.0    # degrees: a join below this is seamless
SHAPES = ("path", "rect", "circle", "ellipse", "line", "polyline", "polygon")
LEVELS = ("error", "warn", "note", "info", "ok")
LEVEL_NAME = {"1": "primary", "2": "secondary", "3": "tertiary", "badge": "second icon"}


# ---------------------------------------------------------------- loading

def tag(el):
    return el.tag.split("}")[-1]


def _num(el, k, d=0.0):
    v = el.get(k)
    return float(v) if v not in (None, "") else d


def _rect(x, y, w, h, rx, ry):
    p = complex
    if rx == 0 and ry == 0:
        c = [p(x, y), p(x + w, y), p(x + w, y + h), p(x, y + h)]
        return Path(*[Line(c[i], c[(i + 1) % 4]) for i in range(4)])
    r = p(rx, ry)
    return Path(
        Line(p(x + rx, y), p(x + w - rx, y)), Arc(p(x + w - rx, y), r, 0, False, True, p(x + w, y + ry)),
        Line(p(x + w, y + ry), p(x + w, y + h - ry)), Arc(p(x + w, y + h - ry), r, 0, False, True, p(x + w - rx, y + h)),
        Line(p(x + w - rx, y + h), p(x + rx, y + h)), Arc(p(x + rx, y + h), r, 0, False, True, p(x, y + h - ry)),
        Line(p(x, y + h - ry), p(x, y + ry)), Arc(p(x, y + ry), r, 0, False, True, p(x + rx, y)))


def _ellipse(cx, cy, rx, ry):
    r = complex(rx, ry)
    a, b = complex(cx + rx, cy), complex(cx - rx, cy)
    return Path(Arc(a, r, 0, False, True, b), Arc(b, r, 0, False, True, a))


def _to_path(el):
    t = tag(el)
    if t == "path":
        return parse_path(el.get("d", ""))
    if t == "rect":
        rx, ry = el.get("rx"), el.get("ry")
        rx = float(rx) if rx else (float(ry) if ry else 0)
        ry = float(ry) if ry else rx
        return _rect(_num(el, "x"), _num(el, "y"), _num(el, "width"), _num(el, "height"), rx, ry)
    if t == "circle":
        return _ellipse(_num(el, "cx"), _num(el, "cy"), _num(el, "r"), _num(el, "r"))
    if t == "ellipse":
        return _ellipse(_num(el, "cx"), _num(el, "cy"), _num(el, "rx"), _num(el, "ry"))
    if t == "line":
        return Path(Line(complex(_num(el, "x1"), _num(el, "y1")), complex(_num(el, "x2"), _num(el, "y2"))))
    n = [float(v) for v in re.findall(r"-?\d*\.?\d+(?:e-?\d+)?", el.get("points", ""))]
    p = [complex(n[i], n[i + 1]) for i in range(0, len(n) - 1, 2)]
    segs = [Line(p[i], p[i + 1]) for i in range(len(p) - 1)]
    if t == "polygon" and len(p) > 2:
        segs.append(Line(p[-1], p[0]))
    return Path(*segs)


def load(path):
    root = ET.parse(path).getroot()
    raw = open(path).read()
    vb = [float(v) for v in re.split(r"[ ,]+", root.get("viewBox", "0 0 24 24").strip())]
    ic = dict(name=os.path.splitext(os.path.basename(path))[0], path=path, grid=vb[2], gridh=vb[3], strokes=[],
              widths=Counter(), caps=Counter(), joins=Counter(), filled=0, elements=0, transforms=0, raw=raw[raw.find("<svg"):], parts=[], levels=[], masked=[], knock=[], krects=[], swidths=[],
              desc=" ".join((e.text or "").strip() for e in root.iter() if tag(e) == "desc"),
              why_center=root.get("data-center", ""), why_size=root.get("data-size", ""), vibe=root.get("data-vibe", ""))

    def walk(el, inh):
        a = dict(inh)
        for k in ("stroke", "stroke-width", "stroke-linecap", "stroke-linejoin", "fill"):
            if el.get(k) is not None:
                a[k] = el.get(k)
        t = tag(el)
        if el.get("data-part"):
            a["part"] = el.get("data-part")
        if el.get("data-level"):
            a["level"] = el.get("data-level")
        if t == "mask":  # a real cut: black strokes in the mask knock a band out of the masked group
            for m in el.iter():
                if tag(m) == "rect" and m.get("fill") in ("#000", "black", "#000000"):  # a clip box: lines simply end at its edges
                    ic["krects"].append((_num(m, "x"), _num(m, "y"), _num(m, "x") + _num(m, "width"), _num(m, "y") + _num(m, "height")))
                    continue
                if tag(m) in SHAPES and m.get("stroke") not in (None, "none", "#fff", "white", "#ffffff"):
                    mp = _to_path(m)
                    if mp is not None and len(mp):
                        ic["knock"] += [(sp, float(m.get("stroke-width", 1))) for sp in mp.continuous_subpaths() if len(sp)]
            return
        if el.get("mask"):
            a["masked"] = True
        if t in ("defs", "clipPath", "symbol"):
            return
        if el.get("transform"):
            ic["transforms"] += 1
        if t in SHAPES:
            ic["elements"] += 1
            if a.get("fill", "black") != "none":
                ic["filled"] += 1
            if a.get("stroke", "none") != "none":
                ic["widths"][float(a.get("stroke-width", 1))] += 1
                ic["caps"][a.get("stroke-linecap", "butt")] += 1
                ic["joins"][a.get("stroke-linejoin", "miter")] += 1
                p = _to_path(el)
                if p is not None and len(p):
                    sub = [sp for sp in p.continuous_subpaths() if len(sp)]
                    ic["strokes"] += sub
                    ic["parts"] += [a.get("part")] * len(sub)
                    ic["levels"] += [a.get("level", "1")] * len(sub)
                    ic["masked"] += [bool(a.get("masked"))] * len(sub)
                    ic["swidths"] += [float(a.get("stroke-width", 1))] * len(sub)
        for c in el:
            walk(c, a)

    walk(root, {})
    real = Counter(w for sp, w in zip(ic["strokes"], ic["swidths"]) if sp.length() >= 0.1)
    ic["sw"] = (real or ic["widths"]).most_common(1)[0][0] if ic["widths"] else 0
    ic["dotw"] = [w for sp, w in zip(ic["strokes"], ic["swidths"]) if sp.length() < 0.1]
    ic["cap"] = ic["caps"].most_common(1)[0][0] if ic["caps"] else None
    ic["join"] = ic["joins"].most_common(1)[0][0] if ic["joins"] else None
    return ic


# ---------------------------------------------------------------- geometry

_kind = {}


def turn(seg):
    ang = [cmath.phase(seg.derivative(t)) for t in np.linspace(0.001, 0.999, 24) if abs(seg.derivative(t)) > 1e-9]
    return sum((math.degrees(b - a) + 180) % 360 - 180 for a, b in zip(ang, ang[1:]))


def kind(seg):
    """line / arc / curve. A Bezier that is really straight or really circular is named as such."""
    k = _kind.get(id(seg))
    if k:
        return k
    if isinstance(seg, Line):
        k = "line"
    elif isinstance(seg, Arc):
        k = "arc"
    else:
        ps = np.array([seg.point(t) for t in np.linspace(0, 1, 24)])
        ch = seg.end - seg.start
        if abs(ch) > 1e-9 and np.abs(((ps - seg.start) * ch.conjugate()).imag / abs(ch)).max() < 0.02:
            k = "line"
        else:
            x, y = ps.real, ps.imag
            (cx, cy, c), *_ = np.linalg.lstsq(np.c_[2 * x, 2 * y, np.ones_like(x)], x ** 2 + y ** 2, rcond=None)
            r = math.sqrt(max(c + cx ** 2 + cy ** 2, 0))
            err = np.abs(np.abs(ps - complex(cx, cy)) - r).max()
            k = "arc" if err < 0.03 and r < 100 else "curve"
    _kind[id(seg)] = k
    return k


def tangent(seg, end):
    d = seg.derivative(1 if end else 0)
    return d if abs(d) > 1e-9 else seg.derivative(0.999 if end else 0.001)


def join_angle(a, b):
    ta, tb = tangent(a, True), tangent(b, False)
    return abs(math.degrees(cmath.phase(tb / ta))) if abs(ta) and abs(tb) else 0


def sample(sp, step=0.04):
    out = []
    for s in sp:
        n = max(2, int(s.length() / step) + 1)
        out += [s.point(t) for t in np.linspace(0, 1, n)]
    return np.array(out)


def mirror2(ps):
    """True when the point set is mirror-symmetric about both axes of its own box."""
    for flip in (lambda z, c: -z.conjugate() + 2 * c.real, lambda z, c: z.conjugate() + 2j * c.imag):
        c = complex((ps.real.min() + ps.real.max()) / 2, (ps.imag.min() + ps.imag.max()) / 2)
        m = flip(ps, c)
        if np.abs(m[:, None] - ps[None, :]).min(axis=1).max() > 0.12:
            return False
    return True


def unit(z): return z/abs(z) if abs(z)>1e-9 else 0
def arrow_heads(strokes):
    """(tip, error deg, barb ratio) for every barb-tip-barb that sits on the end of a shaft"""
    res=[]
    for i,h in enumerate(strokes):
        segs=[s for s in h if s.length()>0.02]
        if len(segs)!=2 or any(kind(s)!="line" for s in segs): continue
        tip=segs[0].end; b1,b2=segs[0].start,segs[1].end
        if abs(math.degrees(abs(np.angle((b1-tip)/(b2-tip)))))>130: continue
        for j,sp in enumerate(strokes):
            if j==i or sp.length()<0.3: continue
            for end in ("start","end"):
                z=getattr(sp,end)
                if abs(z-tip)>0.12: continue
                T=0.0 if end=="start" else 1.0
                seg=sp[0] if end=="start" else sp[-1]
                # direction of travel into the tip: the chord of the shaft's last head-length, so on a curved
                # shaft the head follows the curve's last stretch, not the tangent at the tip (that points outward)
                L_=sp.length(); hl=min((abs(b1-tip)+abs(b2-tip))/2, L_*0.9)
                try:
                    pb=sp.point(sp.ilength(hl if end=="start" else L_-hl))
                except Exception:
                    pb=None
                if kind(seg)=="line" and seg.length()>=0.25*hl:
                    # a curved shaft that runs out into a short straight (about a third of a barb): the head sits on that straight
                    fwd=unit(seg.end-seg.start) if end=="end" else unit(seg.start-seg.end)
                elif pb is not None and abs(tip-pb)>1e-6:
                    fwd=unit(tip-pb)
                else:
                    t=seg.unit_tangent(0.0 if end=="start" else 1.0)
                    fwd = -t if end=="start" else t
                back = unit(unit(b1-tip)+unit(b2-tip))  # bisector of the barbs, from tip outward
                err=math.degrees(abs(np.angle(back/(-fwd))))
                res.append((tip,err,abs(b1-tip)/abs(b2-tip),i,j))
    return res

def curved_near(sp, z):
    """is the stroke curved where it passes closest to z (the nearest segment is not a straight line)"""
    best, bs = 1e9, None
    for sg in sp:
        if sg.length() < 0.02:
            continue
        for t_ in np.linspace(0, 1, 9):
            dd = abs(sg.point(t_) - z)
            if dd < best:
                best, bs = dd, sg
    return bs is not None and kind(bs) != "line"


def corner_radii(segs):
    """runs of non-straight pieces that turn ~90 degrees: their effective radius"""
    out, cur = [], []
    for s in list(segs) + [None]:
        if s is not None and kind(s) != "line":
            cur.append(s)
            continue
        if cur:
            t = abs(sum(turn(x) for x in cur))
            ch = abs(cur[-1].end - cur[0].start)
            if 60 < t < 120 and ch > 0.05:
                out.append(ch / (2 * math.sin(math.radians(t) / 2)))  # callers drop the big ones: those are shapes, not corners
        cur = []
    return out


def round_runs(segs, closed):
    """Every curved run of a stroke: (turn in degrees, radius, has a straight line on both sides, shorter of those lines)."""
    segs = list(segs)
    if closed:
        k = next((i for i, x in enumerate(segs) if kind(x) == "line"), None)
        if k is None:
            return [(360.0, None, False, 0.0)]
        segs = segs[k:] + segs[:k] + [segs[k]]
    out, cur, before = [], [], None
    for x in segs + [None]:
        if x is not None and kind(x) != "line":
            cur.append(x)
            continue
        if cur:
            t = abs(sum(turn(y) for y in cur))
            ch = abs(cur[-1].end - cur[0].start)
            r = ch / (2 * math.sin(math.radians(min(t, 180)) / 2)) if t > 1 else None
            flank = before is not None and x is not None
            out.append((t, r, flank, min(before.length(), x.length()) if flank else 0.0))
        cur = []
        before = x
    return out


def round_types(A, P):
    """Sort every curve by its role: shape (the curve is the form), general (the style's corner rounding),
    full (a pill end: radius is half the part), reduced (deliberately tighter than the style) and sharp corners."""
    gen = P.get("radii") or []
    T = dict(shape=0, general=[], full=0, reduced=[], other=[], sharp=A.get("sharp", 0), could=0)
    for t, r, flank, side in A.get("rounds", []):
        if not flank or r is None or r > 0.2 * A["grid"] and not 150 <= t <= 210:
            T["shape"] += 1
        elif 150 <= t <= 210:
            T["full"] += 1
        elif not gen:
            T["general"].append(r)
        elif min(abs(r - q) for q in gen) <= 0.3:
            T["general"].append(r)
        elif r < min(gen) - 0.3 and (not P.get("radii_reduced") or min(abs(r - q) for q in P["radii_reduced"]) <= 0.2):
            T["reduced"].append(r)
            T["could"] += side >= min(gen) + A["sw"] * 2 and t <= 100  # an acute corner (turn over 100) is a reason to reduce
        else:
            T["other"].append(r)
    return T


def f(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def sf(v):
    return ("+" if v > 0 else "") + f(v)


# ---------------------------------------------------------------- analysis

def analyse(ic):
    _ic_widths = list(ic.get("swidths", []))
    G, sw = ic["grid"], ic["sw"]
    A = dict(ic)
    A.update(marks=[], facts=[], ok=bool(ic["strokes"]) and sw > 0)
    if not A["ok"]:
        return A
    strokes = ic["strokes"]
    pts = [sample(sp) for sp in strokes]
    allp = np.concatenate(pts)
    h = sw / 2
    x0, x1, y0, y1 = allp.real.min() - h, allp.real.max() + h, allp.imag.min() - h, allp.imag.max() + h
    A["box"] = (x0, y0, x1, y1)
    A["w"], A["h"] = x1 - x0, y1 - y0
    A["size"] = max(A["w"], A["h"])
    A["margin"] = min(x0, y0, G - x1, ic["gridh"] - y1)
    c0 = complex(G / 2, ic["gridh"] / 2)

    # raster of the ink (round caps and joins)
    pad = 2
    W = int((G + 2 * pad) * S)
    def band(points, half):
        m = np.ones((W, W), bool)
        if len(points):
            m[np.clip(((points.imag + pad) * S).astype(int), 0, W - 1), np.clip(((points.real + pad) * S).astype(int), 0, W - 1)] = False
            return ndi.distance_transform_edt(m) <= half * S
        return ~m
    cat = lambda L: np.concatenate(L) if L else np.array([], complex)
    isdot = [sp.length() < 0.1 for sp in strokes]
    ink = band(cat([ps for ps, mk, dt in zip(pts, ic["masked"], isdot) if not mk and not dt]), h)
    for ps, dt, w_ in zip(pts, isdot, ic["swidths"]):
        if dt:
            ink |= band(ps, w_ / 2)
    cut_ink = band(cat([ps for ps, mk, dt in zip(pts, ic["masked"], isdot) if mk and not dt]), h)
    KB = np.zeros((W, W), bool)  # everything the cut removes: bands along mask strokes and clip boxes
    for kp, kw in ic["knock"]:
        KB |= band(sample(kp) if kp.length() > 0.05 else np.array([kp.start]), kw / 2)
    for rx0, ry0, rx1, ry1 in ic["krects"]:
        KB[max(int((ry0 + pad) * S), 0):max(int((ry1 + pad) * S), 0), max(int((rx0 + pad) * S), 0):max(int((rx1 + pad) * S), 0)] = True
    has_cut = bool(ic["knock"] or ic["krects"])
    A["has_cut"] = has_cut
    KD = ndi.distance_transform_edt(~KB) / S if has_cut else None  # distance from the removed area
    cut_ink &= ~KB
    A["krects"] = ic["krects"]
    A["nubs"] = []
    if has_cut:  # pieces left over after a cut that are too short to mean anything
        lab, n_ = ndi.label(cut_ink)
        for i_, sl in enumerate(ndi.find_objects(lab), 1):
            area = (lab[sl] == i_).sum() / S / S
            if area < 2.2 * sw * sw:
                cy_, cx_ = ndi.center_of_mass(lab[sl] == i_)
                A["nubs"].append(complex((sl[1].start + cx_) / S - pad, (sl[0].start + cy_) / S - pad))
    A["grazes"] = []
    if has_cut:  # a cut must sever a line across its whole width; shaving its side or biting a notch is a dirty cut
        kb = KB
        hit = lambda z: kb[min(max(int((z.imag + pad) * S), 0), W - 1), min(max(int((z.real + pad) * S), 0), W - 1)]
        for sp, mk, dt in zip(strokes, ic["masked"], isdot):
            if not mk or dt:
                continue
            L = sp.length()
            n_ = max(8, int(L / 0.08))
            state = []
            for k_ in range(n_ + 1):
                T = sp.ilength(L * k_ / n_) if 0 < k_ < n_ else float(k_ == n_)
                z = sp.point(T)
                tv = sp.derivative(min(max(T, 1e-4), 1 - 1e-4))
                nv = tv / abs(tv) * 1j * h * 0.85 if abs(tv) > 1e-9 else 0
                c3 = (hit(z + nv), hit(z), hit(z - nv))
                state.append((0 if not any(c3) else 2 if all(c3) else 1, z))
            run = []
            for k_, (st_, z) in enumerate(state + [(0, 0)]):
                if st_ == 1:
                    run.append(k_)
                    continue
                if run:
                    before = state[run[0] - 1][0] if run[0] > 0 else 0
                    after = st_ if k_ <= n_ else 0
                    length = len(run) * L / n_
                    if (before != 2 and after != 2 and length > 0.25) or length > 1.1 * sw:  # a long half-cut entry means the band shaves along the line
                        A["grazes"].append(state[run[len(run) // 2]][1])
                run = []
    ink = ink | cut_ink
    A["ink"], A["pad"] = ink, pad
    ys, xs = np.nonzero(ink)
    bx0, bx1, by0, by1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1

    # centers: bounds, trimmed bounds, dominant symmetric shape, ink
    A["c_box"] = complex((x0 + x1) / 2, (y0 + y1) / 2) - c0
    tr = []
    for ax in (0, 1):
        prof = ink.sum(axis=ax).astype(float)
        cum = np.cumsum(prof) / prof.sum()
        tr.append((np.searchsorted(cum, 0.05) + np.searchsorted(cum, 0.95) + 1) / 2 / S - pad)
        A.setdefault("trim_box", []).extend([np.searchsorted(cum, 0.05) / S - pad, (np.searchsorted(cum, 0.95) + 1) / S - pad])
    A["c_trim"] = complex(tr[0], tr[1]) - c0
    cy, cx = ndi.center_of_mass(ink)
    A["c_ink"] = complex((cx + .5) / S - pad, (cy + .5) / S - pad) - c0
    # quadrants: split the slot at its center into four, weigh the ink in each, look for symmetry, and find
    # the point that splits the weight evenly left/right and top/bottom (the weight median, not the mean).
    # Only parts that touch the outside space count: lines enclosed by other lines (a book's spine, clock hands,
    # text lines in a card) don't move the silhouette's balance. Small cut gaps are closed first, so the space
    # inside a cut frame still counts as inside.
    cr = max(0.6, sw / 2)
    sealed = ndi.binary_dilation(ink, iterations=max(1, int(round(cr * S))))
    lab_o, _ = ndi.label(~sealed)
    edge_l = set(np.unique(np.concatenate([lab_o[0], lab_o[-1], lab_o[:, 0], lab_o[:, -1]]))) - {0}
    outside = np.isin(lab_o, list(edge_l))
    near_out = ndi.binary_dilation(outside, iterations=max(1, int(round((cr + 0.15) * S))))
    oink = np.zeros_like(ink)
    A["inner_parts"] = []
    bands_ = []
    for ps, mk, dt, w_ in zip(pts, ic["masked"], isdot, ic["swidths"]):
        b_ = band(ps, (w_ / 2) if dt else h)
        if mk and not dt:
            b_ &= ~KB
        bands_.append(b_ & ink)
    cover = np.zeros(ink.shape, np.int16)
    for b_ in bands_:
        cover += b_
    for i_, b_ in enumerate(bands_):
        if not b_.any():
            continue
        own = b_ & (cover == 1)  # where the part is on its own: an end that runs into another line doesn't count
        if (own & near_out).sum() >= 1.5 * sw * S * 0.15 * S:  # touches outside along at least 1.5 stroke widths
            oink |= b_
        else:
            A["inner_parts"].append(i_)
    A["inner_names"] = list(dict.fromkeys((ic["parts"][i_] if i_ < len(ic["parts"]) and ic["parts"][i_] else f"line {i_ + 1}") for i_ in A["inner_parts"]))
    qink = oink if oink.sum() > 0.3 * ink.sum() else ink
    if qink is ink:
        A["inner_names"] = []
    A["qink"] = qink
    mid = int((G / 2 + pad) * S)
    q = [qink[:mid, :mid].sum(), qink[:mid, mid:].sum(), qink[mid:, :mid].sum(), qink[mid:, mid:].sum()]
    tot = float(sum(q)) or 1.0
    A["quads"] = [v / tot for v in q]  # top-left, top-right, bottom-left, bottom-right
    A["q_lr"] = (q[0] + q[2]) / max(q[1] + q[3], 1)
    A["q_tb"] = (q[0] + q[1]) / max(q[2] + q[3], 1)
    ys_, xs_ = np.nonzero(ink)
    by_, bx_ = (ys_.min() + ys_.max()) / 2, (xs_.min() + xs_.max()) / 2
    def mirror_iou(axis):
        m_ = np.zeros_like(ink)
        if axis == "x":
            xr = np.round(2 * bx_ - xs_).astype(int)
            ok = (xr >= 0) & (xr < W)
            m_[ys_[ok], xr[ok]] = True
        else:
            yr = np.round(2 * by_ - ys_).astype(int)
            ok = (yr >= 0) & (yr < W)
            m_[yr[ok], xs_[ok]] = True
        m_ = ndi.binary_dilation(m_, iterations=2)
        return (ink & m_).sum() / tot
    A["sym_x"], A["sym_y"] = mirror_iou("x"), mirror_iou("y")
    colw, roww = qink.sum(axis=0).cumsum() / tot, qink.sum(axis=1).cumsum() / tot
    A["c_quad"] = complex((np.searchsorted(colw, 0.5) + .5) / S - pad, (np.searchsorted(roww, 0.5) + .5) / S - pad) - c0
    def ratios_at(z):  # left/right and top/bottom weight if the icon were moved so that center z sits on the frame center
        cxp, cyp = int((G / 2 + pad + z.real) * S), int((G / 2 + pad + z.imag) * S)
        cs, rs = qink.sum(axis=0), qink.sum(axis=1)
        return cs[:cxp].sum() / max(cs[cxp:].sum(), 1), rs[:cyp].sum() / max(rs[cyp:].sum(), 1)
    A["_ratios_at"] = ratios_at
    def min_move(axis, lo, hi):  # the smallest move (0.25 steps) that puts this axis' weight ratio inside lo..hi
        for k_ in range(0, 25):
            for sg in ((1, -1) if k_ else (1,)):
                z = complex(sg * k_ * 0.25, 0) if axis == "x" else complex(0, sg * k_ * 0.25)
                r = ratios_at(z)[0 if axis == "x" else 1]
                if lo <= r <= hi:
                    return -z  # the move of the icon is the opposite of the split point's offset
        return None
    A["_min_move"] = min_move
    # rubber band: centroid of the convex hull stretched around the ink
    from scipy.spatial import ConvexHull
    hv = np.c_[xs, ys][ConvexHull(np.c_[xs, ys]).vertices].astype(float)
    hx, hy = hv[:, 0], hv[:, 1]
    cr = hx * np.roll(hy, -1) - np.roll(hx, -1) * hy
    A["c_hull"] = complex(((hx + np.roll(hx, -1)) * cr).sum() / (3 * cr.sum()) / S - pad + 0.5 / S, ((hy + np.roll(hy, -1)) * cr).sum() / (3 * cr.sum()) / S - pad + 0.5 / S) - c0
    A["hull_pts"] = [complex(x_ / S - pad, y_ / S - pad) for x_, y_ in hv]
    A["hull_fill"] = abs(sum((a.real * b.imag - b.real * a.imag) for a, b in zip(A["hull_pts"], A["hull_pts"][1:] + A["hull_pts"][:1]))) / 2 / (G * G)
    A["c_dom"] = None
    best = 0
    for sp, ps in zip(strokes, pts):
        w_, h_ = np.ptp(ps.real), np.ptp(ps.imag)
        if abs(sp.start - sp.end) < TOUCH and min(w_, h_) >= 0.75 * (A["size"] - sw) and w_ * h_ > best and mirror2(ps[::3]):
            best = w_ * h_
            A["c_dom"] = complex((ps.real.min() + ps.real.max()) / 2, (ps.imag.min() + ps.imag.max()) / 2) - c0
    prim = [ps for ps, lv in zip(pts, ic["levels"]) if lv == "1"]
    A["c_prim"] = None
    if prim and len(prim) < len(pts):
        pp = np.concatenate(prim)
        A["c_prim"] = complex((pp.real.min() + pp.real.max()) / 2, (pp.imag.min() + pp.imag.max()) / 2) - c0
        A["prim_box"] = (pp.real.min() - h, pp.imag.min() - h, pp.real.max() + h, pp.imag.max() + h)
    A["q_models"] = {}
    for k_, nm_ in (("c_box", "bounds"), ("c_trim", "trimmed"), ("c_hull", "rubber band"), ("c_prim", "primary shape"), ("c_dom", "symmetric shape"), ("c_quad", "even weight")):
        if A.get(k_) is not None:
            A["q_models"][nm_] = (A[k_], *ratios_at(A[k_]))
    cands = [A["c_box"], A["c_trim"], A["c_hull"]] + [z for z in (A["c_dom"], A["c_prim"]) if z is not None]
    A["c_best"] = min(cands, key=abs)

    # how each side meets its bound: number of separate contacts and their extent
    b = max(2, int(0.3 * S))
    A["contacts"] = {}
    for side, band, n in (("left", ink[by0:by1, bx0:bx0 + b].any(axis=1), by1 - by0), ("right", ink[by0:by1, bx1 - b:bx1].any(axis=1), by1 - by0),
                          ("top", ink[by0:by0 + b, bx0:bx1].any(axis=0), bx1 - bx0), ("bottom", ink[by1 - b:by1, bx0:bx1].any(axis=0), bx1 - bx0)):
        A["contacts"][side] = (ndi.label(band)[1], band.sum() / n)

    # pieces, joins, kinks
    counts = Counter()
    radii, kinks, dupes, sharp, corners, seam, dots, bends = [], 0, 0, 0, 0, 0, 0, 0
    anchors = []
    clean = []
    for sp in strokes:
        if sp.length() < 0.1:
            dots += 1
            A["marks"].append(("dot", sp.start))
            clean.append(None)
            continue
        closed = abs(sp.start - sp.end) < TOUCH
        segs = [s for s in sp if s.length() >= 0.02]
        dupes += len(sp) - len(segs)
        clean.append((segs, closed))
        anchors += [segs[0].start] + [s.end for s in segs]
        for s in segs:
            counts[kind(s)] += 1
        rr = corner_radii(segs)
        A.setdefault("rounds", []).extend(round_runs(segs, closed))
        radii += rr
        bends += len(rr)
        n = len(segs)
        ang = [join_angle(segs[i], segs[(i + 1) % n]) if (i < n - 1 or closed) else None for i in range(n)]
        for i, a in enumerate(ang):
            if a is None:
                continue
            if a < SMOOTH:
                seam += 1
                A["marks"].append(("seam", segs[i].end))
            else:
                corners += 1
                sharp += a > 30
                A["marks"].append(("corner", segs[i].end))
        for i, s in enumerate(segs):
            before = ang[i - 1] if (i > 0 or closed) else None
            after = ang[i]
            if n > 2 and s.length() < sw and before is not None and after is not None and before >= SMOOTH and after >= SMOOTH:
                kinks += 1
                A["marks"].append(("bad", s.point(.5)))
    radii = [r for r in radii if r <= 0.2 * G]
    levels_hv = []  # (axis, position, length) of straight horizontal/vertical pieces at least 1.5 long
    for sp in strokes:
        for sg in sp:
            if sg.length() >= 1.5 and kind(sg) == "line":
                dz = sg.end - sg.start
                if abs(dz.imag) < 0.01:
                    levels_hv.append(("y", round(sg.start.imag, 2)))
                elif abs(dz.real) < 0.01:
                    levels_hv.append(("x", round(sg.start.real, 2)))
    near = set()
    for ax in "xy":
        vals = sorted({v for a_, v in levels_hv if a_ == ax})
        near |= {(ax, a_, b_) for a_, b_ in zip(vals, vals[1:]) if 0.05 < b_ - a_ <= 0.6}
    A["near_levels"] = sorted(near)
    edges = []  # positions of straight horizontal and vertical pieces: the things that should sit on the grid
    for sp in strokes:
        for sg in sp:
            if sg.length() > 0.5 and kind(sg) == "line":
                dz = sg.end - sg.start
                if abs(dz.imag) < 0.01:
                    edges.append(sg.start.imag)
                elif abs(dz.real) < 0.01:
                    edges.append(sg.start.real)
    A["edges"] = edges
    A.update(counts=counts, radii=radii, kinks=kinks, dupes=dupes, sharp=sharp, corners=corners, seam=seam, dots=dots,
             anchors=anchors, n_strokes=len(strokes) - dots, features=corners + bends + dots,
             length=sum(sp.length() for sp in strokes))

    # named parts and the atoms each is made of ("line-arc-line", corners marked)
    partlist = {}
    for name, c in zip(ic["parts"], clean):
        if c is None:
            atoms = "dot"
        else:
            segs, closed = c
            if closed and all(kind(x) == "arc" for x in segs) and not any(join_angle(segs[i], segs[(i + 1) % len(segs)]) >= SMOOTH for i in range(len(segs))):
                atoms = "closed arc (circle/ellipse)"
            else:
                atoms, prev = "", None
                for i, x in enumerate(segs):
                    if i:
                        corner = join_angle(segs[i - 1], x) >= SMOOTH
                        if not corner and kind(x) == prev and (prev == "line" or turn(x) * turn(segs[i - 1]) > 0):
                            continue  # same atom carried on; an arc that flips direction is a new atom
                        atoms += " ∠ " if corner else "–"
                    atoms += kind(x)
                    prev = kind(x)
                if closed:
                    atoms += " (closed)"
        partlist.setdefault(name or "(unnamed)", []).append(atoms)
    A["partlist"] = partlist
    A["partlevel"] = {(n or "(unnamed)"): LEVEL_NAME.get(l, l) for n, l in zip(ic["parts"], ic["levels"])}
    A["levellen"] = Counter()
    for sp, l in zip(strokes, ic["levels"]):
        A["levellen"][l] += sp.length() if sp.length() >= 0.1 else 0

    # how strokes meet
    laps, gaps, overlaps, tees, crosses = [], [], [], 0, 0
    arc_gaps = set()
    cut_gaps = set()
    pts0 = pts
    if has_cut:  # what a cut removed can't touch anything: compare against the visible part of masked strokes only. A cut end is flat: no cap reaches past it
        kd = lambda ps: KD[np.clip(((ps.imag + pad) * S).astype(int), 0, W - 1), np.clip(((ps.real + pad) * S).astype(int), 0, W - 1)]
        pts = [ps[kd(ps) > sw / 2] if mk and len(ps) else ps for ps, mk in zip(pts, ic["masked"])]
        pts = [ps if len(ps) else np.array([complex(-99, -99)]) for ps in pts]
    met = set()
    for i, sp in enumerate(strokes):
        if clean[i] is None or clean[i][1]:
            continue
        for z in (sp.start, sp.end):
            for j in range(len(strokes)):
                if j == i or clean[j] is None:
                    continue
                d = np.abs(pts[j] - z).min()
                if d < TOUCH:
                    tees += 1
                    met.add(frozenset((i, j)))
                    A["marks"].append(("tee", z))
                elif d < sw and has_cut and ic["masked"][i] != ic["masked"][j]:
                    met.add(frozenset((i, j)))  # a cut line meeting the stroke that cuts it: connected by design
                elif d < sw and np.abs(pts[i][:, None] - pts[j][None, :]).min() < TOUCH and abs(pts[i][np.abs(pts[i][:, None] - pts[j][None, :]).min(axis=1).argmin()] - z) < 3 * sw:
                    met.add(frozenset((i, j)))  # the end sits next to a real junction of the same two strokes (a tangent stem, an acute join)
                elif d < sw:
                    laps.append(d)
                    met.add(frozenset((i, j)))
                    A["marks"].append(("lap", z))
    for i in range(len(strokes)):
        for j in range(i + 1, len(strokes)):
            if clean[i] is None or clean[j] is None:
                continue
            D = np.abs(pts[i][:, None] - pts[j][None, :])
            d = D.min()
            if has_cut and ic["masked"][i] != ic["masked"][j] and d < sw and np.abs(pts0[i][:, None] - pts0[j][None, :]).min() < TOUCH:
                continue  # a one-sided cut: the line stays connected to the stroke that cuts it on its other side
            if d < sw:  # connected or crossing here: they must still keep clear of each other everywhere else
                ci, cj = pts[i][D.min(axis=1) < sw * 0.9], pts[j][D.min(axis=0) < sw * 0.9]
                if len(ci) and len(cj):
                    fi = np.abs(pts[i][:, None] - ci[None, :]).min(axis=1) > 3 * sw
                    fj = np.abs(pts[j][:, None] - cj[None, :]).min(axis=1) > 3 * sw
                    if fi.any() and fj.any():
                        D2 = D[np.ix_(fi, fj)]
                        if D2.min() < sw + 0.9:
                            k2 = np.unravel_index(D2.argmin(), D2.shape)
                            gaps.append((D2.min() - sw, (pts[i][fi][k2[0]] + pts[j][fj][k2[1]]) / 2))
            if d < TOUCH:
                if frozenset((i, j)) not in met:
                    crosses += 1
                    k = np.unravel_index(D.argmin(), D.shape)
                    A["marks"].append(("cross", pts[i][k[0]]))
            elif d < sw:
                if frozenset((i, j)) not in met:
                    k = np.unravel_index(D.argmin(), D.shape)
                    overlaps.append(sw - d)
                    A["marks"].append(("bad", pts[i][k[0]]))
            else:
                k = np.unravel_index(D.argmin(), D.shape)
                gaps.append((d - sw, (pts[i][k[0]] + pts[j][k[1]]) / 2))
                if curved_near(strokes[i], pts[i][k[0]]) and curved_near(strokes[j], pts[j][k[1]]):
                    arc_gaps.add(len(gaps) - 1)  # two arcs facing each other only touch at one point: half the safe line is enough
                lvs_ = ic.get("levels", [])
                if i < len(lvs_) and j < len(lvs_) and (lvs_[i] == "badge") != (lvs_[j] == "badge"):
                    cut_gaps.add(len(gaps) - 1)  # a cut: one stroke width clear on every side of the second icon
    for i, sp in enumerate(strokes):  # a stroke must also keep clear of itself: a spiral, a hook, a folded outline
        if clean[i] is None or len(pts[i]) < 40:
            continue
        Pq = pts[i][::5]
        n_ = len(Pq)
        ia = np.abs(np.arange(n_)[:, None] - np.arange(n_)[None, :])
        if clean[i][1]:
            ia = np.minimum(ia, n_ - ia)
        Dq = np.abs(Pq[:, None] - Pq[None, :])
        Dq[ia * 0.2 <= 8 * sw] = 99
        if not clean[i][1]:  # an end that lands on its own stroke is a connection, like a T between two strokes
            for e_ in (0, n_ - 1):
                far = np.abs(np.arange(n_) - e_) * 0.2 > 3 * sw
                if far.any() and np.abs(Pq[far] - Pq[e_]).min() < sw:
                    near = np.abs(np.arange(n_) - e_) * 0.2 <= 3 * sw
                    hitk = np.abs(Pq - Pq[e_]) < 3 * sw
                    Dq[np.ix_(near, hitk)] = 99
                    Dq[np.ix_(hitk, near)] = 99
        if Dq.min() < sw + 0.9:
            k2 = np.unravel_index(Dq.argmin(), Dq.shape)
            if Dq.min() < sw:
                overlaps.append(sw - Dq.min())
                A["marks"].append(("bad", Pq[k2[0]]))
            else:
                gaps.append((Dq.min() - sw, (Pq[k2[0]] + Pq[k2[1]]) / 2))
    A["dot_hits"] = 0
    for i, sp in enumerate(strokes):  # dots obey the safe stroke like any other stroke, and may never sit on a line
        if clean[i] is not None:
            continue
        for j in range(len(strokes)):
            if j == i:
                continue
            d = np.abs(pts[j] - sp.start).min() if clean[j] is not None else abs(strokes[j].start - sp.start)
            reach = ic["swidths"][i] / 2 + (ic["swidths"][j] / 2 if clean[j] is None else sw / 2)
            if d < reach:
                A["dot_hits"] += 1
                A["marks"].append(("bad", sp.start))
            elif clean[j] is not None or j > i:
                gaps.append((d - reach, (sp.start + pts[j][np.abs(pts[j] - sp.start).argmin()]) / 2))
    A.update(laps=laps, gaps=gaps, overlaps=overlaps, tees=tees, crosses=crosses, gap=min(gaps)[0] if gaps else None, arc_gaps=arc_gaps, cut_gaps=cut_gaps, swidths=_ic_widths)

    # counters (enclosed holes) and whether the icon is a simple glyph
    bg, nb = ndi.label(~ink)
    border = set(np.unique(np.r_[bg[0], bg[-1], bg[:, 0], bg[:, -1]]))
    A["counters"] = sorted(min(sl[0].stop - sl[0].start, sl[1].stop - sl[1].start) / S
                           for i, sl in enumerate(ndi.find_objects(bg), 1)
                           if i not in border and sl is not None and min(sl[0].stop - sl[0].start, sl[1].stop - sl[1].start) >= 4)
    A["curved"] = sum(x.length() for sp in strokes for x in sp if x.length() > .02 and kind(x) != "line") / max(A["length"], 1e-9)
    A["simple"] = not A["counters"] and A["n_strokes"] <= 3 and A["length"] < 2.2 * G
    return A


# ---------------------------------------------------------------- findings

def uncut_crossings(strokes, levels, sw, masked_cut=False):
    """Where the second icon runs into a primary stroke that was never cut for it. Allowed: a primary line that ends on
    the second icon (inject, a slash's connected side) and a ring badge laid over the primary's corner."""
    if masked_cut or "badge" not in levels:
        return []
    pts = lambda sp: np.array([x.point(t) for x in sp if x.length() > 1e-6 for t in np.linspace(0, 1, max(2, int(x.length() / 0.1) + 1))])
    prim = [sp for sp, lv in zip(strokes, levels) if lv != "badge" and sp.length() >= 0.1]
    badge = [sp for sp, lv in zip(strokes, levels) if lv == "badge" and sp.length() >= 0.1]
    if not prim or not badge:
        return []
    boxes = [sp.bbox() for sp in prim]
    corners = [complex(x, y) for x in (min(b[0] for b in boxes), max(b[1] for b in boxes))
               for y in (min(b[2] for b in boxes), max(b[3] for b in boxes))]
    hits = []
    for bd in badge:
        x0, x1, y0, y1 = bd.bbox()
        ring = abs(bd.start - bd.end) < 0.05 and len(bd) >= 2 and all(kind(x) != "line" for x in bd)
        if ring and any(x0 <= c.real <= x1 and y0 <= c.imag <= y1 for c in corners):
            continue
        b = pts(bd)
        for sp in prim:
            p = pts(sp)
            near = p[np.abs(p[:, None] - b[None, :]).min(axis=1) < 0.12]
            if abs(sp.start - sp.end) >= 0.05:
                near = near[(np.abs(near - sp.start) > sw) & (np.abs(near - sp.end) > sw)]
            for z in near:  # one hit per place
                if all(abs(z - h) > 2 * sw for h in hits):
                    hits.append(complex(z))
    return hits


def keylines(live, square=None, land=None):
    """Outer sizes of the four key shapes. Circles fill the live area; squares and rectangles sit inside it."""
    sq = square or round(live * 0.9 * 2) / 2
    lw, lh = land or (live, round(live * 0.8 * 2) / 2)
    return dict(circle=round(live, 1), square=round(sq, 1), landscape=[round(lw, 1), round(lh, 1)], portrait=[round(lh, 1), round(lw, 1)])


def starter(grid=24, stroke=1.5, name="starter"):
    """A neutral starting style from two numbers. Every value is a guess to be revised, not a standard."""
    g = grid
    return dict(name=name, source="starter values scaled from grid and stroke; revise as the style settles", grid=g, stroke=stroke,
                cap="round", join="round", margin_min=round(g / 12, 1), margin_abs=round(g / 16, 1), min_gap=round(stroke, 1),
                min_counter=round(stroke, 1), snap=0.5, safe_stroke=2, dot_scale=1.3, keylines=keylines(g - 2 * round(g / 16, 1)), size=dict(min=round(g * 0.67, 1), max=round(g * 0.87, 1), simple_min=round(g * 0.5, 1)),
                radii=[], center=dict(tolerance=round(g / 48, 2)), detail=dict(strokes=[1, 7], features=[0, 18], length=[g * 0.5, g * 4.5]), rules=[])


def with_stroke(P, sw):
    """the same style at another stroke: stroke-based numbers (gaps, openings) follow the stroke; sizes stay"""
    P = dict(P)
    k = sw / float(P.get("stroke") or sw)
    P["stroke"] = sw
    for key in ("min_gap", "min_counter"):
        if key in P:
            P[key] = round(float(P[key]) * k, 3)
    return P


DEFAULT = starter()


def findings(A, P, drawn=False):
    F = []
    add = lambda lvl, code, text: F.append((lvl, code, text))
    if not A["ok"]:
        add("error", "no-strokes", "no stroked shapes: the icon is outlined/filled, so its construction can't be read. Draw with strokes." if A["filled"] else "no stroked shapes found")
        return F
    G, sw = A["grid"], A["sw"]
    if A["grid"] != P["grid"] or A["gridh"] != P["grid"]:
        add("error", "grid", f"viewBox {f(A['grid'])}x{f(A['gridh'])}, style is {P['grid']}")
    bad = sorted({w for sp, w in zip(A["strokes"], A["swidths"]) if sp.length() >= 0.1 and abs(w - P["stroke"]) > 1e-6})
    # sharp angles: where two pieces of one line meet at an acute angle, the corner looks like a spike at 16px;
    # round it 0.5-1px so the shape reads soft (a soap shape)
    sharp = []
    for sp in A["strokes"]:
        for sub in sp.continuous_subpaths():
            segs = [x for x in sub if x.length() > 0.02]
            if small_figure(sub, A["grid"]):
                continue  # a small closed figure (a star, a sparkle): rounding blurs it at 1x, the round join is enough
            pairs = list(zip(segs, segs[1:])) + ([(segs[-1], segs[0])] if len(segs) > 2 and abs(sub.start - sub.end) < 0.02 else [])
            for s1, s2 in pairs:
                if abs(s1.end - s2.start) > 0.02 or s1.length() < 0.3 or s2.length() < 0.3:
                    continue
                t1, t2 = s1.unit_tangent(1.0), s2.unit_tangent(0.0)
                inner = 180 - math.degrees(abs(np.angle(t2 / t1)))
                if inner < 80:
                    sharp.append((s1.end, inner))
    if sharp and drawn:
        add("warn", "sharp", f"{len(sharp)} sharp angle(s) ({', '.join(f(round(a_)) + '°' for _, a_ in sharp[:4])}): round them 0.5-1px so the corner reads soft, not as a spike")
    placed = 'data-inner="placed"' in A.get("raw", "")
    if drawn:
        # the eye at 1x: a 16px icon at a normal viewing distance puts one px near 1.5-2 arcminutes, around the
        # resolution limit, and a non-retina screen renders anything under a px as grey. Tiny parts vanish.
        tiny = []
        for nm, sp in zip(A.get("parts", []), A["strokes"]):
            if sp.length() < 0.1:
                continue
            x0_, x1_, y0_, y1_ = sp.bbox()
            if max(x1_ - x0_, y1_ - y0_, max(len(sub) and sub.length() for sub in sp.continuous_subpaths()) * 0.85) < 2 * sw - 0.05:
                tiny.append(nm or "a part")  # a joined part (clock hands as an L) counts by its run length too
        if tiny:
            add("warn", "tiny", "too small to read at 1x: " + ", ".join(dict.fromkeys(tiny)) + f" (under {f(2 * sw)}, twice the stroke). Make it bigger or drop it")
        ic_frame = None
        best = 0
        for i_, sp in enumerate(A["strokes"]):
            if sp.length() < 0.1 or abs(sp.start - sp.end) > 0.05:
                continue
            x0_, x1_, y0_, y1_ = sp.bbox()
            if (x1_ - x0_) * (y1_ - y0_) > best:
                best, ic_frame = (x1_ - x0_) * (y1_ - y0_), (i_, (x0_, x1_, y0_, y1_))
        # round forming shapes (a ring, a clock face, a pin's head): the content centres on the circle's centre,
        # unless it pivots there (clock hands start at the centre)
        if ic_frame and best > 0.25 * A["grid"] ** 2:
            frs = A["strokes"][ic_frame[0]]
            arcs_ = [sg for sg in frs if kind(sg) != "line" and hasattr(sg, "radius")]
            if arcs_ and not any(kind(sg) == "line" and sg.length() > 3 for sg in frs):
                big = max(arcs_, key=lambda a: a.radius.real)
                cc = big.center
                rr_ = big.radius.real
                cont = []
                joined = False
                for i_, sp in enumerate(A["strokes"]):
                    if i_ == ic_frame[0]:
                        continue
                    pts_ = [sp.point(t_) for t_ in np.linspace(0, 1, 24)] if sp.length() > 0.1 else [sp.start]
                    if any(abs(z - cc) < rr_ - sw for z in pts_) and any(abs(abs(z - cc) - rr_) < sw * 0.6 for z in pts_):
                        joined = True  # content standing on the ring (shoulders) is anchored to it
                    if all(abs(z - cc) < rr_ - sw * 0.6 for z in pts_):
                        w_ = (A["swidths"][i_] if i_ < len(A["swidths"]) else sw) / 2
                        cont.append((pts_, w_))
                if cont:
                    allp = [z for ps, _ in cont for z in ps]
                    pivot = any(abs(z - cc) < 0.35 for z in allp)
                    gx0 = min(z.real - w for ps, w in cont for z in ps); gx1 = max(z.real + w for ps, w in cont for z in ps)
                    gy0 = min(z.imag - w for ps, w in cont for z in ps); gy1 = max(z.imag + w for ps, w in cont for z in ps)
                    gc = complex((gx0 + gx1) / 2, (gy0 + gy1) / 2)
                    if not pivot and not joined and not placed and abs(gc - cc) > 0.35:
                        add("warn", "inner", f"the content inside the round shape is off its centre by {f(round(gc.real - cc.real, 2))},{f(round(gc.imag - cc.imag, 2))} (the circle that forms the shape, centre {f(round(cc.real, 2))},{f(round(cc.imag, 2))}): centre it on that circle")
        boxy = False
        if ic_frame:  # only box-like frames (a card, a page, a tile) have a middle to centre in; a pin's head has its own centre
            hs = sum(sg.length() for sg in A["strokes"][ic_frame[0]] if kind(sg) == "line" and abs((sg.end - sg.start).imag) < 0.05)
            vs = sum(sg.length() for sg in A["strokes"][ic_frame[0]] if kind(sg) == "line" and abs((sg.end - sg.start).real) < 0.05)
            boxy = hs > 3 and vs > 3
        if ic_frame and boxy and best > 0.35 * A["grid"] ** 2:
            fi, (fx0, fx1, fy0, fy1) = ic_frame
            inside = []
            rules_y, rules_x = [], []
            for i_, sp in enumerate(A["strokes"]):  # a full rule (header, spine) splits the frame: the content's frame is the part it sits in
                if i_ != fi and sp.length() > 0.8 * (fx1 - fx0) and abs(sp.start.imag - sp.end.imag) < 0.05:
                    rules_y.append(sp.start.imag)
                if i_ != fi and sp.length() > 0.8 * (fy1 - fy0) and abs(sp.start.real - sp.end.real) < 0.05:
                    rules_x.append(sp.start.real)
            for i_, sp in enumerate(A["strokes"]):
                if i_ == fi:
                    continue
                pts_ = [sp.point(t_) for t_ in np.linspace(0, 1, 24)] if sp.length() > 0.1 else [sp.start]
                if all(fx0 - 0.05 <= z.real <= fx1 + 0.05 and fy0 - 0.05 <= z.imag <= fy1 + 0.05 for z in pts_) and any(fx0 + 0.3 < z.real < fx1 - 0.3 and fy0 + 0.3 < z.imag < fy1 - 0.3 for z in pts_):
                    fr = A["strokes"][fi]
                    dmin = min(min(abs(z - fr.point(t_)) for t_ in np.linspace(0, 1, 80)) for z in pts_)
                    xs_ = [z.real for z in pts_]; ys_ = [z.imag for z in pts_]
                    rule = dmin <= sw * 1.2 and ((max(xs_) - min(xs_)) > 0.8 * (fx1 - fx0) and (max(ys_) - min(ys_)) < 0.5 or (max(ys_) - min(ys_)) > 0.8 * (fy1 - fy0) and (max(xs_) - min(xs_)) < 0.5)
                    if not rule:  # content inside the frame, floating or joined to it (shoulders on a card); a full rule is structure
                        w_ = (A["swidths"][i_] if i_ < len(A["swidths"]) else sw) / 2
                        inside += [(z.real - w_, z.imag - w_) for z in pts_] + [(z.real + w_, z.imag + w_) for z in pts_]
            if inside:
                ix0, iy0 = min(x for x, _ in inside), min(y for _, y in inside)
                for ry in rules_y:
                    if min(y for _, y in inside) > ry:
                        fy0 = max(fy0, ry)
                    elif max(y for _, y in inside) < ry:
                        fy1 = min(fy1, ry)
                for rx in rules_x:
                    if min(x for x, _ in inside) > rx:
                        fx0 = max(fx0, rx)
                    elif max(x for x, _ in inside) < rx:
                        fx1 = min(fx1, rx)
                ix1, iy1 = max(x for x, _ in inside), max(y for _, y in inside)
                pl, pr, pt, pb = ix0 - fx0, fx1 - ix1, iy0 - fy0, fy1 - iy1
                offs = []
                # content that stands on an edge (shoulders on a card's bottom) is anchored on that axis: only the free axis is checked
                anchored_y = min(pt, pb) < 0.2
                anchored_x = min(pl, pr) < 0.2
                if anchored_x:
                    pl = pr
                if anchored_y:
                    pt = pb
                if abs(pl - pr) > 0.5:
                    offs.append(f"left {f(round(pl, 2))} / right {f(round(pr, 2))}")
                if abs(pt - pb) > 0.5:
                    offs.append(f"top {f(round(pt, 2))} / bottom {f(round(pb, 2))}")
                if offs and not placed:
                    add("warn", "inner", "the content inside the frame is off its middle (" + "; ".join(offs) + "). Centre it, or place it on a clear grid position on purpose")
    if drawn and A.get("partlevel"):
        lv_ = [A["partlevel"].get(nm) for nm in A.get("parts", [])]
        prim = [sp for sp, l in zip(A["strokes"], lv_) if l != "second icon" and sp.length() > 0.1]
        rings = [sp for sp, l in zip(A["strokes"], lv_) if l == "second icon" and sp.length() > 0.1 and abs(sp.start - sp.end) < 0.05 and len(sp) >= 2 and all(kind(x) != "line" for x in sp)]
        hl_ = sum(sg.length() for sp in prim for sg in sp if kind(sg) == "line" and abs((sg.end - sg.start).imag) < 0.05)
        vl_ = sum(sg.length() for sp in prim for sg in sp if kind(sg) == "line" and abs((sg.end - sg.start).real) < 0.05)
        if prim and rings and hl_ > 3 and vl_ > 3:  # a ring on a rectangle's corner (a card, a page, a tile)
            bx = [sp.bbox() for sp in prim]
            px0, px1 = min(b[0] for b in bx), max(b[1] for b in bx)
            py0, py1 = min(b[2] for b in bx), max(b[3] for b in bx)
            badge_ = [sp for sp, l in zip(A["strokes"], lv_) if l == "second icon" and sp.length() > 0.1]
            for rg in rings:
                x0_, x1_, y0_, y1_ = rg.bbox()
                if not (0.85 <= (x1_ - x0_) / max(y1_ - y0_, 0.01) <= 1.18):
                    continue  # not round: an eye's lens, a pill
                # a ring badge holds the rest of the badge; a circle with badge parts outside it (a bust's head over its shoulders) is not one
                if any(sp is not rg and not (sp.bbox()[0] >= x0_ - 0.1 and sp.bbox()[1] <= x1_ + 0.1 and sp.bbox()[2] >= y0_ - 0.1 and sp.bbox()[3] <= y1_ + 0.1) for sp in badge_):
                    continue
                c_ = complex((x0_ + x1_) / 2, (y0_ + y1_) / 2)
                corner = min((complex(px, py) for px in (px0, px1) for py in (py0, py1)), key=lambda k: abs(k - c_))
                dx_, dy_ = abs(c_.real - corner.real), abs(c_.imag - corner.imag)
                if abs(dx_ - dy_) > 0.25:
                    add("warn", "ring", f"the ring badge's centre is off the corner's diagonal ({f(round(dx_, 2))} in one way, {f(round(dy_, 2))} the other): put it on the corner or offset it equally both ways")
    if drawn and A.get("partlevel"):
        # a second icon drawn as a small closed figure (a sparkle, a play triangle, a star) closes up at 1x:
        # it needs about a third of the frame across, rings excepted (their round inside stays open)
        for sp, l_, nm_ in zip(A["strokes"], [A["partlevel"].get(n) for n in A.get("parts", [])], A.get("parts", [])):
            if l_ != "second icon" or sp.length() < 0.1 or abs(sp.start - sp.end) > 0.05 or len(sp) < 3:
                continue
            x0_, x1_, y0_, y1_ = sp.bbox()
            w_, h_ = x1_ - x0_, y1_ - y0_
            rads_ = {round(x.radius.real, 2) for x in sp if hasattr(x, "radius")}
            if all(hasattr(x, "radius") for x in sp) and len(rads_) == 1 and abs(w_ - 2 * next(iter(rads_))) < 0.15:
                continue  # a ring
            zz_ = np.array([sp.point(t_) for t_ in np.linspace(0, 1, 400)])
            area_ = abs(np.sum(zz_.real * np.roll(zz_.imag, -1) - np.roll(zz_.real, -1) * zz_.imag)) / 2
            if max(w_, h_) < 0.28 * A["grid"] or area_ < 0.047 * A["grid"] ** 2:  # a thin sparkle can be wide and still enclose almost nothing
                add("warn", "badge-size", f"the second icon '{nm_}' is {f(round(max(w_, h_), 2))} across and encloses {f(round(area_, 1))}px²: a closed figure this small closes up at 1x. Make it about {f(round(0.36 * A['grid'], 1))}-{f(round(0.42 * A['grid'], 1))} across (at least {f(round(0.047 * A['grid'] ** 2))}px² inside), out in the corner, and cut the main shape around it")
    SM = P.get("set_memory") or {}
    if drawn and SM:
        # set memory: the set's settled sizes; a part that repeats across the set keeps its size, every arrow head its barb
        offs = []
        canon = SM.get("parts", {})
        for nm, sp in zip(A.get("parts", []), A["strokes"]):
            k = norm_part(nm)
            if k in canon and canon[k]["size"] and canon[k]["icons"] >= 3:
                sz = part_size(sp)
                if sz and abs(sz - canon[k]["size"]) / canon[k]["size"] > 0.2:
                    offs.append(f"{nm} {f(sz)} (set {f(canon[k]['size'])})")
        if offs:
            add("note", "set", "off the set's sizes: " + "; ".join(offs[:4]) + ". Same part, same size across the set, unless the idea needs otherwise")
        bb = SM.get("arrow_barb")
        if bb:
            heads = arrow_heads(A["strokes"])
            odd = []
            for tip, err, ratio, i, j in heads:
                segs = [x for x in A["strokes"][i] if x.length() > 0.02]
                L = sum(x.length() for x in segs) / len(segs)
                if L <= 5 and abs(L - bb) / bb > 0.15:
                    odd.append(f(round(L, 2)))
            if odd:
                add("warn", "set", f"arrow head barbs {', '.join(odd)} differ from the set's {f(bb)}: arrow heads are a repeated element, keep one size")
    want_dot = round(P["stroke"] * P.get("dot_scale", 1.3), 1)
    if any(abs(w - want_dot) > 0.06 for w in A["dotw"]):
        add("note", "dot-size", f"dot drawn {', '.join(f(w) for w in sorted(set(A['dotw'])))} wide; this style draws dots at {f(want_dot)} ({f(P.get('dot_scale', 1.3))}x the stroke) because a dot at stroke width looks smaller than the lines")
    if len(A["dotw"]) > 2:
        add("note", "dots", f"{len(A['dotw'])} dots: use a dot only where it is a real clue to the meaning, not as decoration")
    if bad:
        add("error", "stroke", f"stroke width {', '.join(f(w) for w in bad)}, style is {P['stroke']}")
    if A["cap"] != P["cap"]:
        add("error", "cap", f"stroke-linecap {A['cap']}, style is {P['cap']}")
    if len(A["joins"]) > 1 or A["join"] != P["join"]:
        add("warn" if A["sharp"] else "info", "join", f"stroke-linejoin {'/'.join(A['joins'])}, style is {P['join']}" + (f" (shows on {A['sharp']} sharp corners)" if A["sharp"] else " (no sharp corners, invisible)"))
    if A["transforms"]:
        add("warn", "transform", "transform attributes: bake positions into coordinates")
    if A["filled"]:
        add("note", "fill", f"{A['filled']} filled shape(s) next to strokes")
    if A["margin"] < -0.01:
        add("error", "clip", f"ink leaves the viewBox by {f(-A['margin'])}px")
    elif A["margin"] < P.get("margin_abs", P["margin_min"]) - 0.05:
        add("warn", "margin", f"reaches the edge: {f(A['margin'])}px left, style keeps {f(P['margin_min'])}")
    elif A["margin"] < P["margin_min"] - 0.05:
        add("note", "margin", f"overshoots the usual {f(P['margin_min'])}px margin ({f(A['margin'])}px left): fine for a pointed or round extreme, not for a flat edge")
    if A["kinks"]:
        add("warn", "kink", f"{A['kinks']} kink(s): a piece shorter than the stroke between two corners makes a notch")
    if A["overlaps"]:
        add("warn", "overlap", f"strokes overlap along their sides by {f(max(A['overlaps']))}px without meeting: blob at real size")
    safe = (P.get("safe_stroke", 2) - 1) / 2 * sw
    ag = A.get("arc_gaps", set())
    dense = [(g, k_ in ag) for k_, (g, _) in enumerate(A["gaps"]) if g < (safe / 2 if k_ in ag else safe) - 0.02]
    if dense:
        g0, arc0 = min(dense)
        add("error", "density", f"a stroke enters another stroke's safe stroke ({f(P.get('safe_stroke', 2))}x width): only {f(max(g0, 0))}px clear, needs {f(safe / 2 if arc0 else safe)}{' (two arcs: half the safe line)' if arc0 else ''}. Strokes may only come this close where they connect (T, X) or cross")
    # the exact safe-line gate (scripts/safeline.py): one definition, no blind zones. Every place two bits of
    # ink come closer than the safe line without being one join of at least MIN_ANGLE is an error.
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import safeline as _sl
        if not A.get("has_cut"):
            br = [b_ for b_ in _sl.breaches(A["strokes"], A["swidths"], sw) if b_[0] < b_[1] - 0.02]
            if br:
                for c_, need_, z_ in br:
                    A["marks"].append(("bad", z_))
                add("error", "safeline", f"safe line broken in {len(br)} place(s), worst {f(max(br[0][0], -sw))}px clear at {f(br[0][2].real)},{f(br[0][2].imag)} (needs {f(br[0][1])}). Ink may only come this close inside one join of at least {_sl.MIN_ANGLE} degrees, or within {f(_sl.TIP * sw)} of a join or tip")
    except Exception as e_:
        add("warn", "safeline", f"exact safe-line check could not run: {e_}")
    lv = A["levellen"]
    if drawn and lv.get("1"):
        d2, bd = lv.get("2", 0) + lv.get("3", 0), lv.get("badge", 0)
        if d2 > 0.5 * lv["1"]:
            add("note", "details", f"inner details are {f(round(d2 / lv['1'] * 100))}% of the main shape's line length; approved icons keep them near 40% or less, so the detail doesn't compete")
        if bd > 0.6 * lv["1"]:
            add("note", "details", f"the second icon is {f(round(bd / lv['1'] * 100))}% of the main shape's line length; approved badges sit near 40-50%")
    if lv.get("1") and (lv.get("2", 0) > lv["1"] or lv.get("3", 0) > max(lv.get("2", 0), 0.01) * 1.5 and lv.get("3", 0) > lv["1"] * 0.5):
        add("note", "levels", f"lower levels outweigh the primary shape (line length: primary {f(lv['1'])}, secondary {f(lv.get('2', 0))}, tertiary {f(lv.get('3', 0))})")
    cg = A.get("cut_gaps", set())
    tight = [g for k_, (g, _) in enumerate(A["gaps"]) if g < (A["sw"] if k_ in cg else P["min_gap"] / 2 if k_ in ag else P["min_gap"]) - 0.05]
    if tight:
        add("warn", "gap", f"tight gap {f(max(min(tight), 0))}px between strokes, style keeps {f(P['min_gap'])}")
        for g, z in A["gaps"]:
            if g < P["min_gap"] - 0.05:
                A["marks"].append(("bad", z))
    if A["counters"] and A["counters"][0] < P.get("min_counter", sw):
        add("warn", "counter", f"enclosed opening only {f(A['counters'][0])}px: closes up at real size")
    if A.get("nubs"):
        add("warn", "nub", f"{len(A['nubs'])} leftover piece(s) after the cut, shorter than two stroke widths: remove them (add a black stroke to the mask)")
        A["marks"] += [("bad", z) for z in A["nubs"]]
    if A.get("grazes"):
        add("warn", "partial-cut", f"{len(A['grazes'])} dirty cut(s): the cut shaves the side of a line or bites a notch out of it instead of severing it. Cut the line all the way across, remove it there entirely, or move the second icon")
        A["marks"] += [("bad", z) for z in A["grazes"]]
    uncut = uncut_crossings(A["strokes"], A["levels"], sw, A.get("has_cut"))
    if uncut:
        A["marks"] += [("bad", z) for z in uncut]
        add("error", "uncut", f"the second icon runs into the primary in {len(uncut)} place(s), first at {f(uncut[0].real)},{f(uncut[0].imag)}: cut the primary around it (icon.py clip)")
    badge_ends = [(sp.start, sp.end) for sp, lv in zip(A["strokes"], A["levels"]) if lv == "badge"]
    cutw = [kw for kp, kw in A["knock"] if kw > sw and any(abs(kp.start - a_) < 0.05 and abs(kp.end - b_) < 0.05 for a_, b_ in badge_ends)]  # cuts centered on the second icon
    if cutw and max(cutw) < 3 * sw - 0.05:
        add("note", "cut", f"cut band {f(max(cutw))} wide: a cut should leave one full stroke width clear on each side, so knock out 3x the stroke ({f(3 * sw)})")
    main = [(kp, kw) for kp, kw in A["knock"] if kw > sw and any(abs(kp.start - a_) < 0.05 and abs(kp.end - b_) < 0.05 for a_, b_ in badge_ends)]
    if main:  # extra cut shapes may tidy up, but only the second icon's band may shape the cut edge
        mp = np.concatenate([sample(kp) if kp.length() > 0.05 else np.array([kp.start]) for kp, kw in main])
        mr = max(kw for kp, kw in main) / 2
        ends = [z for sp, mk in zip(A["strokes"], A["masked"]) if mk for z in (sp.start, sp.end)]
        loose = []
        for kp, kw in A["knock"]:
            if (kp, kw) in main or kp.length() < 0.05:
                continue
            for z in (kp.start, kp.end):
                if np.abs(mp - z).min() > mr - 0.1 and not any(abs(z - e) < 0.3 for e in ends) and 0 < z.real < A["grid"] and 0 < z.imag < A["grid"]:
                    loose.append(z)
        if loose:
            add("warn", "cut-shape", f"the cut is made of several shapes: {len(loose)} extra cut stroke(s) start outside the second icon's band, so their ends shape the cut edge too. Start them inside the band (butt cap), so the edge is one shape")
            A["marks"] += [("bad", z) for z in loose]
    if A["dot_hits"]:
        add("warn", "dot", f"{A['dot_hits']} dot(s) sit on or overlap a line: a dot must stand clear of every stroke, otherwise it is a blob that adds nothing")
    if A["laps"]:
        if drawn:
            add("warn", "lap", f"{len(A['laps'])} end(s) touch another stroke without being connected to it: the end stops inside the other stroke's ink but misses its centerline. Land it exactly on the line, or pull it clear by the safe stroke")
        else:
            add("info", "lap", f"{len(A['laps'])} overlap join(s): an end stops inside another stroke's ink. Allowed in references: it keeps the bigger shape's corner rounding intact")
    if A["dupes"]:
        add("info", "dupes", f"{A['dupes']} zero-length segment(s) (duplicate points)")

    # soft, style-dependent
    sz = P["size"]
    lo = sz["simple_min"] if A["simple"] else sz["min"]
    if A["size"] < lo - 0.3:
        add("note", "size", f"small: longest side {f(A['size'])}, {'simple glyphs' if A['simple'] else 'icons'} in this style start at {f(lo)}")
    elif A["size"] > sz["max"] + 0.3:
        add("note", "size", f"large: longest side {f(A['size'])}, style tops out at {f(sz['max'])}")
    tol = P["center"]["tolerance"]
    c = A["c_best"]
    if "badge" in A["levels"]:
        add("info", "combined", "combined icon: the primary keeps its standalone position, so centering is not judged here")
    elif abs(c) > tol:
        t = A["c_trim"]
        add("note", "center", f"off-center by every model (bounds {sf(A['c_box'].real)},{sf(A['c_box'].imag)}; trimmed {sf(t.real)},{sf(t.imag)}). Try moving {sf(-round(t.real * 4) / 4)},{sf(-round(t.imag * 4) / 4)}, then look")
    qlr, qtb = P.get("quad_lr", [0.75, 1.25]), P.get("quad_tb", [0.7, 1.3])
    if A.get("q_models"):
        A["q_pick"] = quad_pick(A, qlr, qtb)
        lr0, tb0 = A["_ratios_at"](0j)
        inn = lambda lr, tb: (A["sym_x"] >= 0.92 or qlr[0] <= lr <= qlr[1]) and (A["sym_y"] >= 0.92 or qtb[0] <= tb <= qtb[1])
        cap = P.get("quad_move_max", 1.0)
        mx = 0j if A["sym_x"] >= 0.92 else A["_min_move"]("x", *qlr)
        my = 0j if A["sym_y"] >= 0.92 else A["_min_move"]("y", *qtb)
        A["q_move"] = (mx, my)
        clipm = lambda m_, ax_: (0j if m_ is None else m_) if m_ is not None and abs(m_) <= cap + 1e-6 else (complex(math.copysign(cap, -A["c_quad"].real), 0) if ax_ == "x" else complex(0, math.copysign(cap, -A["c_quad"].imag)))
        A["c_quad"] = -(clipm(mx, "x") + clipm(my, "y"))  # the switcher's Quadrants: the least move into the band, at most the cap
        msgs = []
        for ax_, mv_, r0, rng in (("left/right", mx, lr0, qlr), ("top/bottom", my, tb0, qtb)):
            if mv_ is None or abs(mv_) > cap + 1e-6:
                msgs.append(f"{ax_} {r0:.2f} can't reach {rng[0]}–{rng[1]} by a move of {f(cap)}px or less: the parts carry the imbalance, so rebalance them (smaller heavy part, bigger light part, or a different idea)")
            elif abs(mv_) >= 0.25:
                msgs.append(f"{ax_} {r0:.2f}: move {sf((mv_.real or mv_.imag))}px {('right' if mv_.real > 0 else 'left') if ax_[0] == 'l' else ('down' if mv_.imag > 0 else 'up')} brings it into {rng[0]}–{rng[1]}")
        # quadrant weights are kept for the x-ray inspector only: the designer found them useless for deciding balance,
        # so they raise no finding and auto balance never moves by them
    amin = P.get("arrow_min", round(2 * sw + 0.2, 2))
    short_heads = []
    for tip, err, rt, i_, j_ in arrow_heads(A["strokes"]):
        segs = [x for x in A["strokes"][i_] if x.length() > 0.02]
        L_ = sum(x.length() for x in segs) / max(len(segs), 1)
        if L_ <= 5 and L_ < amin - 0.05:
            short_heads.append(L_)
            A["marks"].append(("bad", tip))
    if short_heads:
        add("error", "arrow-min", f"arrow head barbs {', '.join(f(round(x, 2)) for x in short_heads)} are under the minimum {f(amin)} (twice the stroke plus 0.2): the head carries the meaning and must read first")
    bad_heads = [(tip, err, rt) for tip, err, rt, i_, j_ in arrow_heads(A["strokes"]) if 3 < err < 150 or not 0.85 < rt < 1.18]
    if bad_heads:
        add("warn", "arrow", f"{len(bad_heads)} arrow head(s) don't follow the shaft: " + "; ".join(f"{err:.0f}° off the direction, barbs {rt:.2f}:1" for _, err, rt in bad_heads) + ". Build the head from the shaft's tangent at the tip: both barbs the same length, the same angle either side")
        A["marks"] += [("bad", tip) for tip, _, _ in bad_heads]
    T = round_types(A, P)
    A["round_types"] = T
    q4 = lambda rs: ", ".join(f"r{f(k)} x{v}" for k, v in sorted(Counter(round(r * 4) / 4 for r in rs).items()))
    bits = ([f"general {q4(T['general'])}"] if T["general"] else []) + ([f"full x{T['full']}"] if T["full"] else []) + ([f"reduced {q4(T['reduced'])}"] if T["reduced"] else []) + ([f"sharp x{T['sharp']}"] if T["sharp"] else []) + ([f"shape curves x{T['shape']}"] if T["shape"] else [])
    if bits:
        add("info", "rounding", " · ".join(bits))
    if T["other"]:
        add("warn", "radius", f"corner radius {q4(T['other'])} is off the set's rounding: corners use r{', r'.join(f(r) for r in P['radii'])}" + (f", or the reduced r{', r'.join(f(r) for r in P['radii_reduced'])} on small parts" if P.get("radii_reduced") else "") + ". One rounding style across the set")
    if T["could"]:
        add("warn", "rounding", f"{T['could']} reduced corner(s) sit between sides long enough for the general rounding. Reduce only for a reason: an acute angle, a small part, a sense-forming sharp corner")
    d = P["detail"]
    if A["n_strokes"] > d["strokes"][1] or A["features"] > d["features"][1] or A["length"] > d["length"][1] * 1.05:
        add("note", "detail", f"more detailed than the set: {A['n_strokes']} strokes, {A['features']} corners/bends, {f(A['length'])}px of line (set max {d['strokes'][1]}, {d['features'][1]}, {f(d['length'][1])})")
    if A["near_levels"]:
        add("note", "align", "almost-aligned lines: " + "; ".join(f"{ax}={f(a_)} and {ax}={f(b_)}" for ax, a_, b_ in A["near_levels"][:4]) + ". Put them on the same level, or clearly apart")
    if drawn and P.get("snap"):
        off = sorted({round(v, 2) for v in A["edges"] if abs(v / P["snap"] - round(v / P["snap"])) > 0.02})
        if off:
            add("note", "snap", f"straight horizontal/vertical lines off the {P['snap']} grid at {', '.join(f(v) for v in off[:8])}")
    return F


def report(A, F, P):
    o = [f"icon {A['name']}  grid {f(A['grid'])}  stroke {f(A['sw'])} {A['cap']}/{A['join']}  [{P['name']}]"]
    if A["ok"]:
        x0, y0, x1, y1 = A["box"]
        c = A["counts"]
        o.append(f"  bounds {f(x0)},{f(y0)} -> {f(x1)},{f(y1)}  outer {f(A['w'])}x{f(A['h'])}  margin {f(A['margin'])}")
        o.append(f"  build  {A['n_strokes']} strokes: {c['line']} lines, {c['arc']} arcs, {c['curve']} free curves; {A['seam']} seamless joins, {A['corners']} corners" + (f"; {A['dots']} dot(s)" if A["dots"] else ""))
        o.append(f"  meets  {A['tees']} ends landing on other strokes, {A['crosses']} crossings, {len(A['laps'])} overlap joins" + (f"; smallest gap {f(A['gap'])}" if A["gap"] is not None else ""))
        if A["radii"]:
            o.append("  radii  " + ", ".join(f"r{f(k)} x{v}" for k, v in sorted(Counter(round(r * 4) / 4 for r in A["radii"]).items())))
        o.append("  sides  " + "  ".join(f"{s} {n} contact{'s' if n != 1 else ''} ({round(e * 100)}%)" for s, (n, e) in A["contacts"].items()))
        cs = [("bounds", A["c_box"]), ("trimmed", A["c_trim"]), ("rubber band", A["c_hull"])] + ([("primary shape", A["c_prim"])] if A["c_prim"] is not None else []) + ([("symmetric shape", A["c_dom"])] if A["c_dom"] is not None else []) + [("ink", A["c_ink"])]
        o.append("  center " + "  ".join(f"{n} {sf(z.real)},{sf(z.imag)}" for n, z in cs))
        if A["desc"]:
            o.append(f"  idea   {A['desc']}")
        for name, atoms in A["partlist"].items():
            o.append(f"  part   [{A['partlevel'].get(name, 'primary')}] {name}: {'; '.join(atoms)}")
        o.append(f"  detail {A['features']} corners/bends, {f(A['length'])}px of line, {len(A['counters'])} counters" + ("  (simple glyph)" if A["simple"] else ""))
    for lvl, code, text in F:
        o.append(f"  {lvl.upper():5} {code}: {text}")
    if not any(l in ("error", "warn", "note") for l, _, _ in F):
        o.append("  OK    consistent with the style")
    return "\n".join(o)


def families(As):
    """icons sharing a base stroke (same outline, maybe moved). Plain containers (circle, square) don't count."""
    bases, out = [], {}
    for i, A in enumerate(As):
        if not A["ok"]:
            continue
        for sp in A["strokes"]:
            if sp.length() < 0.6 * A["grid"]:
                continue
            ps = sample(sp, 0.08)
            if min(np.ptp(ps.real), np.ptp(ps.imag)) < 0.25 * A["grid"]:
                continue  # a straight line is not a base shape
            if abs(sp.start - sp.end) < TOUCH and mirror2(ps[::2]):
                continue
            bases.append((i, complex(ps.real.min(), ps.imag.min()), complex(np.ptp(ps.real), np.ptp(ps.imag)), ps))
    for a in range(len(bases)):
        for b in range(a + 1, len(bases)):
            i, m1, s1, p1 = bases[a]
            j, m2, s2, p2 = bases[b]
            if i == j or abs(s1 - s2) > 0.15:
                continue
            q1, q2 = p1 - m1, p2 - m2
            if max(np.abs(q1[:, None] - q2[None, :]).min(axis=1).max(), np.abs(q2[:, None] - q1[None, :]).min(axis=1).max()) < 0.15:
                out.setdefault(i, []).append((j, m2 - m1))
                out.setdefault(j, []).append((i, m1 - m2))
    return out


def family_notes(As, Fs, P=None):
    fam = families(As)
    for i, links in fam.items():
        for j, off in links:
            if abs(off) < 0.05:
                Fs[i].append(("ok", "family", f"same base as {As[j]['name']}, same position"))
            else:
                Fs[i].append(("info", "family", f"same base as {As[j]['name']}, moved {sf(off.real)},{sf(off.imag)}. Keep the base still unless the move compensates the modifier (e.g. an arrow)"))
        Fs[i][:] = [x for x in Fs[i] if x[1] != "center"]
    size_notes(As, Fs, P)
    return fam


def size_notes(As, Fs, P=None):
    """Size by rubber band: the hull stretched around the ink says how much of the slot an icon takes.
    An icon far under the set's median looks like an anomaly. Simple glyphs (few points) are left alone: they are small on purpose."""
    full = [A["hull_fill"] for A in As if A["ok"] and not A["simple"]]
    if len(full) < 4:
        return
    med = stat.median(full)
    for A, F in zip(As, Fs):
        if not A["ok"] or A["simple"]:
            continue
        r = A["hull_fill"] / med
        full_len = P and "median" in P.get("size", {}) and A["size"] >= P["size"]["median"] - 0.75  # already as long as the style's icons: slim, not small
        if r < 0.72 and not full_len:
            F.append(("note", "small", f"small by rubber band: its hull takes {A['hull_fill'] * 100:.0f}% of the slot, the set's median is {med * 100:.0f}%. Scale about x{min(1.25, (1 / r) ** 0.5):.2f} or open the shape up, unless a keyline already stops it"))
        elif r > 1.3:
            F.append(("note", "large", f"large by rubber band: its hull takes {A['hull_fill'] * 100:.0f}% of the slot, the set's median is {med * 100:.0f}%. It will look heavier than its neighbours"))


# ---------------------------------------------------------------- profile

def make_profile(As, name, old=None):
    As = [A for A in As if A["ok"]]
    pct = lambda v, q: float(np.percentile(v, q))
    grid = Counter(A["grid"] for A in As).most_common(1)[0][0]
    sw = Counter(A["sw"] for A in As).most_common(1)[0][0]
    gaps = [A["gap"] for A in As if A["gap"] is not None]
    rad = Counter(round(r * 4) / 4 for A in As for r in A["radii"])
    simple = [A["size"] for A in As if A["simple"]]
    full = [A["size"] for A in As if not A["simple"]] or simple
    anchors = [v for A in As for v in A["edges"]]
    on = lambda s: sum(abs(v / s - round(v / s)) < 0.02 for v in anchors) / max(len(anchors), 1)
    P = dict(
        name=name, icons=len(As), grid=grid, stroke=sw,
        cap=Counter(A["cap"] for A in As).most_common(1)[0][0], join=Counter(A["join"] for A in As).most_common(1)[0][0],
        margin_min=round(pct([A["margin"] for A in As], 10), 1), margin_abs=math.floor(min(A["margin"] for A in As) * 10) / 10,
        min_gap=math.floor(min(gaps) * 10) / 10 if gaps else round(sw, 1),
        min_counter=round(min([A["counters"][0] for A in As if A["counters"]] or [sw]), 1),
        snap=0.5 if on(0.5) > 0.5 else (0.25 if on(0.25) > 0.5 else None), edges_on_half_grid=round(on(0.5), 2),
        size=dict(median=round(stat.median(A["size"] for A in As), 1), min=round(min(full), 1), max=round(max(full), 1), simple_min=round(min(simple or full), 1)),
        radii=[k for k, v in rad.most_common() if v >= 3][:6],
        quad_lr=[round(float(np.exp(np.percentile(np.log([A["q_lr"] for A in As]), 10))) - 0.05, 2), round(float(np.exp(np.percentile(np.log([A["q_lr"] for A in As]), 90))) + 0.1, 2)],
        quad_tb=[round(float(np.exp(np.percentile(np.log([A["q_tb"] for A in As]), 10))) - 0.05, 2), round(float(np.exp(np.percentile(np.log([A["q_tb"] for A in As]), 90))) + 0.05, 2)],
        quad_move_max=1.0,
        center=dict(tolerance=round(min(max(max(abs(A["c_best"]) for A in As) + 0.05, 0.25), 0.1 * grid / 2), 2),
                    box_centered=sum(abs(A["c_box"]) <= 0.25 for A in As), trimmed_centered=sum(abs(A["c_trim"]) <= 0.25 for A in As)),
        detail=dict(strokes=[min(A["n_strokes"] for A in As), max(A["n_strokes"] for A in As)],
                    features=[min(A["features"] for A in As), max(A["features"] for A in As)],
                    length=[round(min(A["length"] for A in As), 1), round(max(A["length"] for A in As), 1)]),
        rules=(old or {}).get("rules", []))
    P["safe_stroke"] = (old or {}).get("safe_stroke", 2)
    P["dot_scale"] = (old or {}).get("dot_scale", 1.3)
    near1 = lambda A: max(A["w"], A["h"]) / min(A["w"], A["h"]) < 1.12
    rnd = [A["size"] for A in As if near1(A) and A["c_dom"] is not None and A["curved"] > 0.8]
    sq = [A["size"] for A in As if near1(A) and not (A["c_dom"] is not None and A["curved"] > 0.8) and not A["simple"]]
    wide = [(A["w"], A["h"]) for A in As if A["w"] > 1.12 * A["h"] and not A["simple"]]
    live = max(rnd) if rnd else P["size"]["max"]
    P["keylines"] = keylines(live, stat.median(sq) if sq else None, (stat.median(w for w, _ in wide), stat.median(h for _, h in wide)) if wide else None)
    return P


# ---------------------------------------------------------------- visuals

SAFE = 2  # safe stroke multiplier drawn in the x-ray; set from the profile
COL = dict(line="#2f6bff", arc="#14a06b", curve="#f08a00")
DOT = dict(error="#e5484d", warn="#f08a00", note="#8e4ec6", info="#9aa3b2", ok="#14a06b")


def card(A, F, Z=13, K=None):
    G = A["grid"]
    N = G * Z
    P = lambda z: f"{z.real * Z:.1f},{z.imag * Z:.1f}"
    o = [f'<svg viewBox="-4 -4 {N + 8} {N + 8}" width="{N + 8}">']
    step = 4 if G % 4 == 0 else 1
    for i in range(int(G) + 1):
        col = "#e6ebf2" if i % step else "#d3dbe7"
        o.append(f'<path d="M{i * Z},0V{N}M0,{i * Z}H{N}" stroke="{col}"/>')
    if K:
        c = G / 2 * Z
        ks = 'fill="none" stroke="#9fd3c0" stroke-dasharray="2 3"'
        o.append(f'<circle cx="{c}" cy="{c}" r="{K["circle"] / 2 * Z}" {ks}/>')
        kr = K.get("radius", 0) * Z  # keylines are rounded rectangles, like the shapes drawn on them
        for w_, h_ in ((K["square"], K["square"]), K["landscape"], K["portrait"]):
            o.append(f'<rect x="{c - w_ / 2 * Z}" y="{c - h_ / 2 * Z}" width="{w_ * Z}" height="{h_ * Z}" rx="{kr}" {ks}/>')
        gl = 'stroke="#e3ece8" fill="none"'  # construction lines: diagonals, the two steep and two shallow diagonals, quarter lines
        N_ = G * Z
        o.append(f'<path d="M0,0L{N_},{N_}M{N_},0L0,{N_}M{N_ / 6},0L{N_ * 5 / 6},{N_}M{N_ * 5 / 6},0L{N_ / 6},{N_}M0,{N_ / 6}L{N_},{N_ * 5 / 6}M0,{N_ * 5 / 6}L{N_},{N_ / 6}M{N_ / 3},0L{N_ * 2 / 3},{N_}M{N_ * 2 / 3},0L{N_ / 3},{N_}M0,{N_ / 3}L{N_},{N_ * 2 / 3}M0,{N_ * 2 / 3}L{N_},{N_ / 3}" {gl}/>')
        for rr_ in K.get("rings", []):
            o.append(f'<circle cx="{c}" cy="{c}" r="{rr_ / 2 * Z}" {ks}/>')
    if A["ok"]:
        x0, y0, x1, y1 = A["box"]
        o.append(f'<rect x="{x0 * Z:.1f}" y="{y0 * Z:.1f}" width="{(x1 - x0) * Z:.1f}" height="{(y1 - y0) * Z:.1f}" fill="none" stroke="#c7b8f5" stroke-dasharray="4 3"/>')
        d = lambda s: "M" + " L".join(P(s.point(t)) for t in np.linspace(0, 1, max(2, int(s.length() * 6))))
        A["_dotr"] = {}
        for sp, w_ in zip(A["strokes"], A["swidths"]):  # dots (zero-length strokes) at their true size, with their safe stroke
            if sp.length() < 0.1:
                c_ = P(sp.start).split(",")
                A["_dotr"][P(sp.start)] = w_ * Z / 2
                o.append(f'<circle cx="{c_[0]}" cy="{c_[1]}" r="{w_ * Z / 2 + A["sw"] * Z * (SAFE - 1) / 2}" fill="#fde9c8"/><circle cx="{c_[0]}" cy="{c_[1]}" r="{w_ * Z / 2}" fill="#dfe3ea"/>')
        for want in (True, False):
            segs = [s for sp, mk in zip(A["strokes"], A["masked"]) if mk == want for s in sp if s.length() >= 0.02]
            for s in segs:
                o.append(f'<path d="{d(s)}" fill="none" stroke="#fde9c8" stroke-width="{A["sw"] * Z * SAFE}" stroke-linecap="round" stroke-linejoin="round"/>')
            for s in segs:
                o.append(f'<path d="{d(s)}" fill="none" stroke="#dfe3ea" stroke-width="{A["sw"] * Z}" stroke-linecap="round" stroke-linejoin="round"/>')
            for s in segs:
                o.append(f'<path d="{d(s)}" fill="none" stroke="{COL[kind(s)]}" stroke-width="2.2" stroke-linecap="round"/>')
            if want:  # the real cut: the band knocked out of the masked strokes
                for kp, kw in A["knock"]:
                    for s in kp:
                        o.append(f'<path d="{d(s)}" fill="none" stroke="#fff" stroke-width="{kw * Z}" stroke-linecap="round" stroke-linejoin="round"/>')
                for rx0, ry0, rx1, ry1 in A.get("krects", []):
                    o.append(f'<rect x="{rx0 * Z}" y="{ry0 * Z}" width="{(rx1 - rx0) * Z}" height="{(ry1 - ry0) * Z}" fill="#fff"/>')
        for k, z in A["marks"]:
            x, y = z.real * Z, z.imag * Z
            o.append({
                "seam": f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.2" fill="#fff" stroke="#556"/>',
                "corner": f'<rect x="{x - 2.6:.1f}" y="{y - 2.6:.1f}" width="5.2" height="5.2" fill="#223"/>',
                "tee": f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.2" fill="#8e4ec6" stroke="#fff" stroke-width="1.4"/>',
                "lap": f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.2" fill="#fff" stroke="#8e4ec6" stroke-width="2"/>',
                "cross": f'<path d="M{x - 4:.1f},{y - 4:.1f}l8,8m0,-8l-8,8" stroke="#8e4ec6" stroke-width="2.2"/>',
                "dot": f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{A.get("_dotr", {}).get(P(z), A["sw"] * Z / 2) - 1.1:.1f}" fill="none" stroke="{COL["line"]}" stroke-width="2.2"/>',
                "bad": f'<circle cx="{x:.1f}" cy="{y:.1f}" r="9" fill="none" stroke="#e5484d" stroke-width="2.2"/>'}[k])
        c = G / 2 * Z
        o.append(f'<path d="M{c - 7},{c}H{c + 7}M{c},{c - 7}V{c + 7}" stroke="#9aa3b2" stroke-width="1.4"/>')
        b = complex(G / 2, G / 2) + A["c_best"]
        off = any(code == "center" for _, code, _ in F)
        o.append(f'<circle cx="{b.real * Z:.1f}" cy="{b.imag * Z:.1f}" r="6" fill="none" stroke="{"#8e4ec6" if off else "#111"}" stroke-width="1.8"/>')
    o.append("</svg>")
    if A["ok"]:
        F = [("info", "", f"outer {f(A['w'])}×{f(A['h'])} · sides L{A['contacts']['left'][0]} R{A['contacts']['right'][0]} T{A['contacts']['top'][0]} B{A['contacts']['bottom'][0]}")] + F
    if not any(l in ("error", "warn", "note") for l, _, _ in F):
        F = F + [("ok", "", "consistent with the style")]
    li = "".join(f'<li><i style="background:{DOT[l]}"></i>{html.escape(t)}</li>' for l, _, t in F)
    real = "".join(f'<span class="real {c}">{re.sub(r"(<svg[^>]*?)\s(?:width|height)=\"[^\"]*\"", r"\1", re.sub(r"(<svg[^>]*?)\s(?:width|height)=\"[^\"]*\"", r"\1", A["raw"])).replace("<svg", f"<svg width=\"{k * A['grid']:g}\" height=\"{k * A['grid']:g}\"", 1)}</span>' for c in ("", "dark") for k in (1, 2))
    A["_svg"] = "".join(o)
    cpane = centers_pane(A, Z) if A["ok"] else ""
    idea = f'<p class="idea">{html.escape(A["desc"])}</p>' if A.get("desc") else ""
    why = "".join(f'<p class="why"><b>{k}</b> {html.escape(v)}</p>' for k, v in (("Vibe", A.get("vibe")), ("Size", A.get("why_size")), ("Center", A.get("why_center"))) if v)
    parts = ""
    if A["ok"] and any(k != "(unnamed)" for k in A["partlist"]):
        parts = '<dl class="parts">' + "".join(f"<dt>{html.escape(k)}</dt><dd><em>{A['partlevel'].get(k, 'primary')}</em> · {html.escape('; '.join(v))}</dd>" for k, v in A["partlist"].items()) + "</dl>"
    return f'<div class="card" id="{html.escape(A["name"])}"><div class="name">{html.escape(A["name"])}<span class="reals">{real}</span></div>{idea}<div class="tabs"><button data-t="x" aria-pressed="true">X-ray</button><button data-t="c" aria-pressed="false">Centers</button></div><div class="pane" data-p="x">{"".join(o)}</div><div class="pane" data-p="c" hidden>{cpane}</div>{why}{parts}<ul>{li}</ul></div>'


CENTER_MODELS = (
    ("c_box", "Bounds", "#8e4ec6", "center of the outer box"),
    ("c_trim", "Trimmed bounds", "#2f6bff", "box ignoring the outermost 5% of ink per side: tips count less than edges"),
    ("c_hull", "Rubber band", "#f08a00", "centroid of the hull stretched around the ink"),
    ("c_prim", "Primary shape", "#14a06b", "box of the primary-level parts only"),
    ("c_dom", "Symmetric shape", "#e5484d", "center of the largest closed, fully symmetric part"),
    ("c_quad", "Quadrants", "#0d74ce", "the least move (at most 1px) that brings left/right and top/bottom ink weight into the accepted range"),
    ("c_ink", "Ink", "#60646c", "center of mass of the strokes"),
)


def quad_pick(A, qlr, qtb):
    """Which centering model the quadrants ask for: the least move that brings left/right and top/bottom weight
    into the accepted range, axes that are mirror-symmetric are already fine. Bounds wins ties. None if nothing reaches it."""
    best = None
    for nm, (z, lr, tb) in A["q_models"].items():
        ok_x = A["sym_x"] >= 0.92 or qlr[0] <= lr <= qlr[1]
        ok_y = A["sym_y"] >= 0.92 or qtb[0] <= tb <= qtb[1]
        miss = (not ok_x) + (not ok_y)
        dev = abs(math.log(max(lr, 1e-3))) * (not A["sym_x"] >= 0.92) + abs(math.log(max(tb, 1e-3))) * (not A["sym_y"] >= 0.92)
        key = (miss, round(abs(z) * 4) / 4 + (0 if nm == "bounds" else 0.01), dev)
        if best is None or key < best[0]:
            best = (key, nm, z, lr, tb)
    return best[1:] if best[0][0] == 0 else (None, 0j, *A["_ratios_at"](0j))


def centers_pane(A, Z):
    """Every optical-center model drawn on the icon, with its offset from the frame center."""
    G = A["grid"]
    N = G * Z
    P = lambda z: f"{z.real * Z:.1f},{z.imag * Z:.1f}"
    o = [f'<svg viewBox="-4 -4 {N + 8} {N + 8}" width="{N + 8}">']
    step = 4 if G % 4 == 0 else 1
    for i in range(int(G) + 1):
        o.append(f'<path d="M{i * Z},0V{N}M0,{i * Z}H{N}" stroke="{"#e6ebf2" if i % step else "#d3dbe7"}"/>')
    d = lambda sg: "M" + " L".join(P(sg.point(t)) for t in np.linspace(0, 1, max(2, int(sg.length() * 6))))
    o.append(f'<g class="mv" data-z="{Z}">')
    for sp, w_ in zip(A["strokes"], A["swidths"]):
        if sp.length() < 0.1:
            c_ = P(sp.start).split(",")
            o.append(f'<circle cx="{c_[0]}" cy="{c_[1]}" r="{w_ * Z / 2}" fill="#cfd4dc"/>')
        for sg in sp:
            if sg.length() >= 0.02:
                o.append(f'<path d="{d(sg)}" fill="none" stroke="#cfd4dc" stroke-width="{A["sw"] * Z}" stroke-linecap="round" stroke-linejoin="round"/>')
    box = lambda b, col: f'<rect x="{b[0] * Z:.1f}" y="{b[1] * Z:.1f}" width="{(b[2] - b[0]) * Z:.1f}" height="{(b[3] - b[1]) * Z:.1f}" fill="none" stroke="{col}" stroke-dasharray="4 3"/>'
    o.append(box(A["box"], "#8e4ec6"))
    tb = A["trim_box"]
    o.append(box((tb[0], tb[2], tb[1], tb[3]), "#2f6bff"))
    o.append(f'<polygon points="{" ".join(P(z) for z in A["hull_pts"])}" fill="none" stroke="#f08a00" stroke-dasharray="2 3"/>')
    if A.get("prim_box"):
        o.append(box(A["prim_box"], "#14a06b"))
    c = G / 2 * Z
    rows = [f'<button class="cm" data-k="" data-dx="0" data-dy="0" aria-pressed="true"><i style="background:#fff;border:1.5px solid #1c2024"></i><span>As drawn</span><em>0, 0</em></button>']
    vals = [(k, n, col, tip, A.get(k)) for k, n, col, tip in CENTER_MODELS if A.get(k) is not None]
    bestk = min((v for v in vals if v[0] != "c_ink"), key=lambda v: abs(v[4]))[0]
    for k, n, col, tip, z in vals:
        q = complex(G / 2, G / 2) + z
        o.append(f'<circle cx="{q.real * Z:.1f}" cy="{q.imag * Z:.1f}" r="4.5" fill="{col}" stroke="#fff" stroke-width="1.5"/>')
        rows.append(f'<button class="cm" data-k="{n}" data-dx="{-z.real:.2f}" data-dy="{-z.imag:.2f}" aria-pressed="false" title="{html.escape(tip)}"><i style="background:{col}"></i><span>{n}</span><em>{sf(-z.real)}, {sf(-z.imag)}</em></button>')
    if A.get("quads"):  # quadrant weights: split lines through the frame center and each quarter's share of the ink
        o.append(f'<path d="M{c},0V{N}M0,{c}H{N}" stroke="#0d74ce" stroke-dasharray="3 3" stroke-width="1"/>')
        for k_, (qx, qy) in enumerate(((0.25, 0.25), (0.75, 0.25), (0.25, 0.75), (0.75, 0.75))):
            o.append(f'<text x="{qx * N:.0f}" y="{qy * N + 4:.0f}" text-anchor="middle" font-size="13" font-weight="600" fill="#0d74ce" opacity=".85">{A["quads"][k_] * 100:.0f}%</text>')
    o.append(f'</g><path d="M{c - 10},{c}H{c + 10}M{c},{c - 10}V{c + 10}" stroke="#1c2024" stroke-width="1.2"/></svg>')
    qline = ""
    if A.get("quads"):
        okr = lambda r: 0.8 <= r <= 1.25
        sx = " · mirror-symmetric left/right" if A["sym_x"] >= 0.92 else ""
        sy = " · mirror-symmetric top/bottom" if A["sym_y"] >= 0.92 else ""
        mv = A.get("q_move")
        if mv is None:
            pick = ""
        elif any(m_ is None or abs(m_) > 1.0 + 1e-6 for m_ in mv):
            pick = " · <b>a move of 1px can't fix it: rebalance the parts</b>"
        elif abs(mv[0] + mv[1]) < 0.25:
            pick = " · <b>in range</b>"
        else:
            pick = f" · <b>move {sf((mv[0] + mv[1]).real)}, {sf((mv[0] + mv[1]).imag)}</b> to bring it in"
        qline = f'<p class="why"><b>Quadrants</b> left/right {A["q_lr"]:.2f} · top/bottom {A["q_tb"]:.2f} · target 1, accepted ~0.75–1.25{sx}{sy}{pick}{(" · counts outer lines only, skips: " + ", ".join(A["inner_names"])) if A.get("inner_names") else ""}</p>'
    return "".join(o) + qline + f'<div class="cms">{"".join(rows)}</div><p class="idea">Pick a model: the icon moves so that model\'s center lands on +. The number is the move in px. Your pick is kept and shown on the tile.</p>'


CSS = """body{margin:0;font:13px/1.45 -apple-system,BlinkMacSystemFont,Inter,system-ui,sans-serif;color:#1c2024;background:#fafbfc;padding:24px}
h1{font-size:17px;font-weight:600;margin:0 0 12px}h1 span{font-weight:400;color:#60646c;font-size:13px;margin-left:8px}
.sum{display:grid;gap:6px;background:#fff;border:1px solid #e6e8eb;border-radius:12px;padding:12px 16px;margin-bottom:14px}
.sum b{display:inline-block;width:96px;font-weight:500;color:#60646c}
.chip{display:inline-block;background:#f1f3f5;border-radius:6px;padding:1px 7px;margin:0 4px 2px 0}
.legend{display:flex;flex-wrap:wrap;gap:4px 14px;margin-bottom:16px;color:#60646c;font-size:12px}.legend span{display:inline-flex;align-items:center;gap:5px}
.sw{width:14px;height:3px;border-radius:2px;display:inline-block}.d{width:8px;height:8px;border-radius:50%;display:inline-block}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(232px,1fr));gap:14px}
.card{background:#fff;border:1px solid #e6e8eb;border-radius:12px;padding:12px}.name{font-weight:600;margin-bottom:8px;display:flex;align-items:center;justify-content:space-between;min-height:44px}
.reals{display:flex;align-items:center}.real{display:inline-flex;align-items:center;justify-content:center;padding:6px;color:#1c2024}.real.dark{background:#1c2024;color:#eceef0}.real.dark:last-child{border-radius:0 8px 8px 0}.real svg{display:block;width:auto;max-width:none}
.idea{margin:0 0 8px;color:#60646c;font-size:12px}.why{margin:8px 0 0;font-size:12px}.why b{font-weight:600;margin-right:4px}.parts{margin:10px 0 0;font-size:12px;display:grid;grid-template-columns:auto 1fr;gap:1px 8px}.parts dt{font-weight:500}.parts dd{margin:0;color:#60646c}
svg{display:block;max-width:100%;height:auto}ul{list-style:none;padding:0;margin:10px 0 0;font-size:12px}
li{display:flex;gap:7px;align-items:baseline;padding:1px 0}li i{flex:none;width:7px;height:7px;border-radius:50%;transform:translateY(-1px)}"""

LEGEND = ('<div class="legend">' + "".join(f'<span><i class="sw" style="background:{c}"></i>{k}</span>' for k, c in (("line", COL["line"]), ("arc", COL["arc"]), ("free curve", COL["curve"])))
          + '<span><i class="d" style="border:2px solid #2f6bff;box-sizing:border-box;width:11px;height:11px"></i>dot (true size)</span><span>○ seamless join</span><span>■ corner</span><span><i class="d" style="background:#8e4ec6"></i>T-junction</span><span><i class="d" style="border:2px solid #8e4ec6;box-sizing:border-box"></i>overlap join</span><span style="color:#8e4ec6">✕ crossing</span><span><i class="d" style="border:2px solid #e5484d;box-sizing:border-box"></i>problem</span><span>◯ best-fit center · + frame center</span><span><i class="sw" style="background:#dfe3ea;height:6px"></i>ink</span><span><i class="sw" style="background:#fde9c8;height:8px"></i>safe stroke</span><span style="color:#8e4ec6">┅ outer bounds</span><span style="color:#3aa78a">┅ keylines: circle, square, portrait, landscape</span>'
          + "".join(f'<span><i class="d" style="background:{DOT[k]}"></i>{t}</span>' for k, t in (("error", "breaks the style"), ("warn", "likely problem"), ("note", "judgement call"), ("info", "info"))) + "</div>")


PAGE_CSS = """*{box-sizing:border-box}body{margin:0;font:13px/1.45 -apple-system,BlinkMacSystemFont,Inter,system-ui,sans-serif;color:#1c2024;background:#fafbfc}
header{position:sticky;top:0;z-index:2;display:flex;flex-wrap:wrap;align-items:center;gap:10px 14px;padding:12px 20px;background:rgba(250,251,252,.92);backdrop-filter:blur(8px);border-bottom:1px solid #e6e8eb}
h1{font-size:15px;font-weight:600;margin:0;margin-right:auto}h1 span{font-weight:400;color:#60646c;margin-left:8px}
.seg{display:inline-flex;border:1px solid #d9dce1;border-radius:8px;overflow:hidden;background:#fff}
.seg button,.tog{font:inherit;border:0;background:#fff;padding:5px 11px;cursor:pointer;color:#1c2024}
.seg button+button{border-left:1px solid #d9dce1}.seg button[aria-pressed=true]{background:#1c2024;color:#fff}
.tog{border:1px solid #d9dce1;border-radius:8px;display:inline-flex;align-items:center;gap:7px}.tog i{width:26px;height:15px;border-radius:8px;background:#c9cdd3;position:relative;transition:background .15s}
.tog i::after{content:"";position:absolute;left:2px;top:2px;width:11px;height:11px;border-radius:50%;background:#fff;transition:left .15s}
.tog[aria-pressed=true] i{background:#2f6bff}.tog[aria-pressed=true] i::after{left:13px}
.legend{display:none;flex-wrap:wrap;gap:4px 14px;padding:10px 20px 0;color:#60646c;font-size:12px}.legend span{display:inline-flex;align-items:center;gap:5px}body.x .legend{display:flex}
.sw{width:14px;height:3px;border-radius:2px;display:inline-block}.d{width:8px;height:8px;border-radius:50%;display:inline-block}
main{display:grid;grid-template-columns:repeat(auto-fill,minmax(var(--tile,104px),1fr));gap:10px;padding:16px 20px 40px}body.x main{--tile:180px}body.dark main{background:#16181b}
main.v{display:flex;flex-wrap:wrap;gap:12px}main.v .tile{width:var(--tile,104px)}.grp{display:flex;gap:4px;padding:4px;border-radius:16px;background:#eef0f3}body.dark .grp{background:#24272c}
.tile{position:relative;aspect-ratio:1;border:1px solid #e6e8eb;border-radius:12px;background:#fff;cursor:pointer;padding:0;display:grid;place-items:center;color:#1c2024}
.tile:hover{border-color:#b9bec6}.tile:focus-visible{outline:2px solid #2f6bff;outline-offset:2px}.tile.sel{border-color:#2f6bff;box-shadow:0 0 0 1px #2f6bff}
body.dark .tile{background:#1c2024;border-color:#2c3036;color:#eceef0}
.clean svg{display:block;width:calc(var(--g)*var(--k,2)*1px);height:auto}.tile .xr{display:none;width:100%;padding:8px}.tile .xr svg{display:block;width:100%;height:auto}
body.x .tile .clean{display:none}body.x .tile .xr{display:block}body.x.dark .tile{background:#fff;color:#1c2024}
.flag{position:absolute;top:8px;right:8px;width:7px;height:7px;border-radius:50%;display:none}body.x .flag{display:block}
aside{position:fixed;z-index:3;right:0;top:0;bottom:0;width:min(380px,100vw);background:#fff;border-left:1px solid #e6e8eb;box-shadow:-8px 0 24px rgba(0,0,0,.06);padding:16px;overflow:auto;transform:translateX(100%);transition:transform .18s}
aside.open{transform:none}aside .close{position:absolute;top:12px;right:12px;border:0;background:#f1f3f5;border-radius:8px;width:28px;height:28px;cursor:pointer;font:inherit}
@media(max-width:640px){aside{top:auto;left:0;width:100%;max-height:78vh;border-left:0;border-top:1px solid #e6e8eb;border-radius:16px 16px 0 0;transform:translateY(100%)}}
.card{padding:0}.name{font-weight:600;font-size:15px;margin:0 36px 10px 0;display:flex;align-items:center;justify-content:space-between;min-height:44px}
.reals{display:flex;align-items:center}.real{display:inline-flex;align-items:center;justify-content:center;padding:6px;color:#1c2024}.real.dark{background:#1c2024;color:#eceef0}.real.dark:last-child{border-radius:0 8px 8px 0}.real svg{display:block;width:auto;max-width:none}
.tabs{display:inline-flex;border:1px solid #d9dce1;border-radius:8px;overflow:hidden;margin:0 0 8px}.tabs button{font:inherit;border:0;background:#fff;padding:4px 12px;cursor:pointer}.tabs button+button{border-left:1px solid #d9dce1}.tabs button[aria-pressed=true]{background:#1c2024;color:#fff}
.cms{display:grid;gap:4px;margin:8px 0}.cm{display:grid;grid-template-columns:14px 1fr auto;align-items:center;gap:8px;font:inherit;text-align:left;background:#fff;border:1px solid #d9dce1;border-radius:8px;padding:6px 10px;cursor:pointer;color:inherit}.cm i{width:10px;height:10px;border-radius:50%}.cm em{font-style:normal;color:#60646c;font-variant-numeric:tabular-nums}.cm[aria-pressed=true]{border-color:#1c2024;box-shadow:inset 0 0 0 1px #1c2024}.mv{transition:transform .18s}.tile svg,.real svg{transition:transform .18s}.tile.pick::after{content:"";position:absolute;left:6px;top:6px;width:6px;height:6px;border-radius:50%;background:#2f6bff}#pk{display:none}#pk.on{display:inline-flex}#pkl{display:none;margin:0 24px 12px;padding:10px 12px;background:#fff;border:1px solid #e6e8eb;border-radius:10px;font:12px/1.5 ui-monospace,Menlo,monospace;white-space:pre-wrap;user-select:all}#pkl.on{display:block}
.ctab{border-collapse:collapse;margin:8px 0;font-size:12px;width:100%}.ctab th{text-align:left;font-weight:500;color:#60646c;padding:2px 8px 2px 0}.ctab td{padding:2px 8px 2px 0;vertical-align:top}.ctab td:nth-child(2){white-space:nowrap;font-variant-numeric:tabular-nums}.ctab td:nth-child(3){color:#60646c}.ctab i{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px}.ctab b{font-weight:600;color:#14a06b;margin-left:4px}
.idea{margin:0 0 10px;color:#60646c}.why{margin:8px 0 0}.why b{font-weight:600;margin-right:4px}
.parts{margin:12px 0 0;display:grid;grid-template-columns:auto 1fr;gap:2px 10px}.parts dt{font-weight:500}.parts dd{margin:0;color:#60646c}
aside svg{max-width:100%;height:auto}aside ul{list-style:none;padding:0;margin:12px 0 0}aside li{display:flex;gap:7px;align-items:baseline;padding:1px 0}aside li i{flex:none;width:7px;height:7px;border-radius:50%;transform:translateY(-1px)}
details{margin:0 20px;padding-top:10px;color:#60646c}details summary{cursor:pointer}.sum{display:grid;gap:6px;padding:8px 0}.sum b{display:inline-block;width:86px;font-weight:500}
.chip{display:inline-block;background:#f1f3f5;border-radius:6px;padding:1px 7px;margin:0 4px 2px 0;color:#1c2024}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}"""

PAGE_JS = """const B=document.body,A=document.querySelector('aside'),box=A.querySelector('.body');
const st=(k,v)=>{try{localStorage.setItem('xray-'+k,v)}catch(e){}},gt=k=>{try{return localStorage.getItem('xray-'+k)}catch(e){return null}};
function xr(on){B.classList.toggle('x',on);document.getElementById('xt').setAttribute('aria-pressed',on);st('x',on?1:0)}
function dk(on){B.classList.toggle('dark',on);document.getElementById('dt').setAttribute('aria-pressed',on);st('d',on?1:0)}
function size(k){document.querySelector('main').style.setProperty('--k',k);document.querySelectorAll('#sz button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.k==k));st('k',k)}
function show(t){document.querySelectorAll('.tile.sel').forEach(e=>e.classList.remove('sel'));if(!t){A.classList.remove('open');return}
 t.classList.add('sel');box.innerHTML=document.getElementById('d-'+t.dataset.n).innerHTML;A.classList.add('open');
 const tb=box.querySelector('.tabs button[data-t="'+(gt('tab')||'x')+'"]');if(tb)tb.click()}
document.getElementById('xt').onclick=e=>xr(!B.classList.contains('x'));document.getElementById('dt').onclick=e=>dk(!B.classList.contains('dark'));
document.querySelectorAll('#sz button').forEach(b=>b.onclick=()=>size(b.dataset.k));
document.querySelectorAll('.tile').forEach(t=>t.onclick=()=>show(t.classList.contains('sel')?null:t));
box.addEventListener('click',e=>{const b=e.target.closest('.tabs button');if(!b)return;box.querySelectorAll('.tabs button').forEach(x=>x.setAttribute('aria-pressed',x===b));box.querySelectorAll('.pane').forEach(p=>p.hidden=p.dataset.p!==b.dataset.t);st('tab',b.dataset.t)});
A.querySelector('.close').onclick=()=>show(null);document.addEventListener('keydown',e=>{if(e.key==='Escape')show(null)});
let PK={};try{PK=JSON.parse(gt('pick-'+document.title+'-'+document.querySelectorAll('.tile').length)||'{}')}catch(e){}
const pkKey='pick-'+document.title+'-'+document.querySelectorAll('.tile').length;
function mv(t){const p=PK[t.title],g=parseFloat(t.style.getPropertyValue('--g'))||16,tr=p?'translate('+(p.dx/g*100)+'%,'+(p.dy/g*100)+'%)':'';
 t.querySelectorAll('.clean svg').forEach(s=>s.style.transform=tr);t.classList.toggle('pick',!!p);
 if(t.classList.contains('sel')){box.querySelectorAll('.real svg').forEach(s=>s.style.transform=tr);const m=box.querySelector('.mv');if(m)m.setAttribute('transform',p?'translate('+p.dx*m.dataset.z+','+p.dy*m.dataset.z+')':'');
  box.querySelectorAll('.cm').forEach(b=>b.setAttribute('aria-pressed',b.dataset.k===(p?p.k:'')))}}
function pkUI(){const ks=Object.keys(PK),b=document.getElementById('pk'),l=document.getElementById('pkl');b.classList.toggle('on',ks.length>0);b.textContent='Picks '+ks.length;
 l.textContent=ks.map(k=>k+': '+PK[k].k+' '+(PK[k].dx>0?'+':'')+PK[k].dx+','+(PK[k].dy>0?'+':'')+PK[k].dy).join('\\n');if(!ks.length)l.classList.remove('on')}
box.addEventListener('click',e=>{const b=e.target.closest('.cm');if(!b)return;const t=document.querySelector('.tile.sel');if(!t)return;
 if(b.dataset.k)PK[t.title]={k:b.dataset.k,dx:+b.dataset.dx,dy:+b.dataset.dy};else delete PK[t.title];st(pkKey,JSON.stringify(PK));mv(t);pkUI()});
document.getElementById('pk').onclick=()=>{const l=document.getElementById('pkl');l.classList.toggle('on');try{navigator.clipboard.writeText(l.textContent).catch(()=>{})}catch(e){}};
const show0=show;show=function(t){show0(t);if(t)mv(t)};document.querySelectorAll('.tile').forEach(mv);pkUI();
xr(gt('x')==='1');dk(gt('d')==='1');size(gt('k')||2);"""


def xray_page(As, Fs, P, out):
    """Review page: bare icon tiles; a toggle switches every tile to its x-ray; clicking a tile opens its notes."""
    global SAFE
    SAFE = P.get("safe_stroke", 2)
    chip = lambda t: f'<span class="chip">{html.escape(str(t))}</span>'
    rank = lambda F: sum({"error": 100, "warn": 10, "note": 1}.get(l, 0) for l, _, _ in F)
    strip = lambda raw: re.sub(r'<desc>.*?</desc>', '', re.sub(r'(<svg[^>]*?)\s(?:width|height)="[^"]*"', r'\1', re.sub(r'(<svg[^>]*?)\s(?:width|height)="[^"]*"', r'\1', raw)), flags=re.S)
    tiles, details, groups = [], [], {}
    for i, (A, F) in enumerate(zip(As, Fs)):  # input order, never by severity: comments pinned to a tile must stay on it
        groups.setdefault(A["name"].split("--")[0], []).append(i)
        A["raw"] = re.sub(r'(\bid="|url\(#)', lambda m_: m_.group(1) + f"i{i}-", A["raw"])
        det = card(A, F, K=P.get("keylines"))
        worst = next((l for l in ("error", "warn", "note") if any(x[0] == l for x in F)), "ok")
        nm = html.escape(A["name"])
        tiles.append(f'<button class="tile" data-n="{i}" title="{nm}" aria-label="{nm}" style="--g:{A["grid"]:g}"><span class="clean">{strip(A["raw"])}</span><span class="xr">{A.get("_svg", "")}</span><i class="flag" style="background:{DOT[worst]}"></i></button>')
        details.append(f'<template id="d-{i}">{det}</template>')
    n_bad = sum(rank(F) >= 10 for F in Fs)
    summ = (f'<div class="sum"><div><b>Style</b>{chip(P["name"])}{chip(f(P["grid"]) + "px grid")}{chip("stroke " + f(P["stroke"]))}{chip(P["cap"] + " caps")}{chip(P["join"] + " joins")}</div>'
            f'<div><b>Size</b>{chip("icons " + f(P["size"]["min"]) + "–" + f(P["size"]["max"]))}{chip("simple glyphs from " + f(P["size"]["simple_min"]))}{chip("edge margin ≥ " + f(P["margin_min"]))}{chip("gap ≥ " + f(P["min_gap"]))}</div>'
            + (f'<div><b>Keylines</b>{chip("circle " + f(P["keylines"]["circle"]))}{chip("square " + f(P["keylines"]["square"]))}{chip("landscape " + "×".join(f(v) for v in P["keylines"]["landscape"]))}{chip("portrait " + "×".join(f(v) for v in P["keylines"]["portrait"]))}</div>' if P.get("keylines") else "")
            + (f'<div><b>Radii</b>{"".join(chip("r" + f(r)) for r in P["radii"])}</div>' if P["radii"] else "")
            + "".join(f'<div><b>{"Rules" if i == 0 else ""}</b>{html.escape(r)}</div>' for i, r in enumerate(P.get("rules", []))) + "</div>")
    meta = "Icon x-ray: a review page for a set of stroke icons. It opens as a plain grid of icon tiles; a toggle switches every tile to an x-ray that draws the icon's lines, arcs, joins, centers, bounds and keylines over a pixel grid. Clicking a tile opens a side panel with the idea behind the icon, its named parts, how it was sized and centered, and the findings against the style. Also called an icon audit or construction sheet."
    page = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Icon x-ray</title><meta name="claude:search" content="{meta}"><meta name="viewport" content="width=device-width,initial-scale=1"><style>{PAGE_CSS}</style></head><body>'
            f'<header><h1>Icons<span>{len(groups)}{" · " + str(len(As)) + " variants" if len(As) > len(groups) else ""} · {n_bad} with problems</span></h1>'
            '<span class="seg" id="sz"><button data-k="1">1×</button><button data-k="2">2×</button><button data-k="4">4×</button></span>'
            '<button class="tog" id="pk" title="Your center picks: tap to show and copy"></button><button class="tog" id="dt" aria-pressed="false"><i></i>Dark</button><button class="tog" id="xt" aria-pressed="false"><i></i>X-ray</button></header>'
            f'<div id="pkl"></div>{LEGEND}<details><summary>Style: {html.escape(P["name"])}</summary>{summ}</details><main class="{"v" if any(len(g) > 1 for g in groups.values()) else ""}">'
            + "".join(f'<div class="grp" title="{html.escape(k)}">{"".join(tiles[i] for i in g)}</div>' if len(g) > 1 else tiles[g[0]] for k, g in groups.items())
            + f'</main>{"".join(details)}'
            f'<aside aria-label="Icon details"><button class="close" aria-label="Close">✕</button><div class="body"></div></aside><script>{PAGE_JS}</script></body></html>')
    open(out, "w").write(page)


def render_sheet(As, out, Z=20):
    from PIL import Image
    rows = []
    for A in As:
        if not A["ok"]:
            continue
        G, pad, ink = int(A["grid"]), A["pad"], A["ink"].astype(float)
        core = ink[pad * S:(pad + G) * S, pad * S:(pad + G) * S]
        big = np.asarray(Image.fromarray((core * 255).astype(np.uint8)).resize((G * Z, G * Z), Image.LANCZOS)) / 255.0
        img = np.full((G * Z, G * Z, 3), 255.0)
        for i in range(G + 1):
            c = (214, 226, 242) if i % 4 else (170, 196, 232)
            k = min(i * Z, G * Z - 1)
            img[k, :] = c
            img[:, k] = c
        img = img * (1 - big[..., None]) + 24 * big[..., None]
        row = [img]
        for bg, fg in ((255, 24), (24, 235)):
            tile = np.full((G * Z, G * 4 + 24, 3), float(bg))
            y = 12
            for k in (1, 2, 3):
                small = np.asarray(Image.fromarray((core * 255).astype(np.uint8)).resize((G * k, G * k), Image.BOX)) / 255.0
                tile[y:y + G * k, 12:12 + G * k] = bg * (1 - small[..., None]) + fg * small[..., None]
                y += G * k + 12
            row.append(tile)
        rows.append(np.concatenate(row, axis=1))
    wmax = max(r.shape[1] for r in rows)
    rows = [np.pad(r, ((0, 8), (0, wmax - r.shape[1]), (0, 0)), constant_values=255) for r in rows]
    Image.fromarray(np.concatenate(rows).astype(np.uint8)).save(out)


def xray_png(As, Fs, out, Z=18, cols=6):
    """The same x-ray as an image, so the model can look at it: construction overlay + real-size tiles."""
    from PIL import Image, ImageDraw
    hexc = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
    tiles = []
    for A, F in zip(As, Fs):
        if not A["ok"]:
            continue
        G, pad = int(A["grid"]), A["pad"]
        N = G * Z
        core = A["ink"][pad * S:(pad + G) * S, pad * S:(pad + G) * S].astype(np.uint8) * 255
        im = Image.new("RGB", (N, N + 22), "white")
        d = ImageDraw.Draw(im)
        for i in range(G + 1):
            c = (226, 232, 241) if i % 4 else (200, 211, 228)
            k = min(i * Z, N - 1)
            d.line([(k, 0), (k, N)], fill=c)
            d.line([(0, k), (N, k)], fill=c)
        inkbig = Image.fromarray(core).resize((N, N), Image.BILINEAR)
        im.paste((226, 229, 234), (0, 0), inkbig)
        x0, y0, x1, y1 = A["box"]
        d.rectangle([x0 * Z, y0 * Z, x1 * Z, y1 * Z], outline=(190, 170, 240))
        for want in (True, False):
            for sp, mk in zip(A["strokes"], A["masked"]):
                for sg in sp:
                    if mk != want or sg.length() < 0.02:
                        continue
                    pp = [(z.real * Z, z.imag * Z) for z in (sg.point(t) for t in np.linspace(0, 1, max(2, int(sg.length() * 5))))]
                    d.line(pp, fill=hexc(COL[kind(sg)]), width=3)
            if want:
                for kp, kw in A["knock"]:
                    for z in sample(kp, 0.1):
                        r_ = kw * Z / 2
                        d.ellipse([z.real * Z - r_, z.imag * Z - r_, z.real * Z + r_, z.imag * Z + r_], fill="white")
                for rx0, ry0, rx1, ry1 in A.get("krects", []):
                    d.rectangle([rx0 * Z, ry0 * Z, rx1 * Z, ry1 * Z], fill="white")
        for k, z in A["marks"]:
            x, y = z.real * Z, z.imag * Z
            if k == "seam":
                d.ellipse([x - 3, y - 3, x + 3, y + 3], fill="white", outline=(70, 80, 100))
            elif k == "corner":
                d.rectangle([x - 3, y - 3, x + 3, y + 3], fill=(30, 35, 50))
            elif k == "tee":
                d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(142, 78, 198))
            elif k == "lap":
                d.ellipse([x - 5, y - 5, x + 5, y + 5], fill="white", outline=(142, 78, 198), width=2)
            elif k == "cross":
                d.line([x - 5, y - 5, x + 5, y + 5], fill=(142, 78, 198), width=2)
                d.line([x + 5, y - 5, x - 5, y + 5], fill=(142, 78, 198), width=2)
            elif k == "bad":
                d.ellipse([x - 11, y - 11, x + 11, y + 11], outline=(229, 72, 77), width=3)
        c = N / 2
        d.line([c - 8, c, c + 8, c], fill=(120, 130, 150), width=2)
        d.line([c, c - 8, c, c + 8], fill=(120, 130, 150), width=2)
        b = complex(G / 2, G / 2) + A["c_best"]
        d.ellipse([b.real * Z - 7, b.imag * Z - 7, b.real * Z + 7, b.imag * Z + 7], outline=(17, 17, 17), width=2)
        worst = next((l for l in LEVELS if any(x[0] == l for x in F)), "ok")
        worst = worst if worst in ("error", "warn", "note") else "ok"
        d.ellipse([4, N + 6, 14, N + 16], fill=hexc(DOT[worst]))
        d.text((20, N + 5), A["name"] + ("  " + ", ".join(x[1] for x in F if x[0] in ("error", "warn", "note")))[:40], fill=(30, 30, 30))
        side = Image.new("RGB", (G * 3 + 16, N + 22), "white")
        y = 8
        for k in (1, 2, 3):
            small = Image.fromarray(core).resize((G * k, G * k), Image.BOX)
            side.paste((24, 24, 24), (8, y), small)
            y += G * k + 8
        tile = Image.new("RGB", (N + side.width + 10, N + 32), "white")
        tile.paste(im, (0, 0))
        tile.paste(side, (N, 0))
        tiles.append(tile)
    if not tiles:
        return
    cols = min(cols, len(tiles))
    w, h = tiles[0].size
    sheet = Image.new("RGB", (cols * w, -(-len(tiles) // cols) * h), "white")
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % cols) * w, (i // cols) * h))
    sheet.save(out)


def slots(A, P, size=None):
    """For each corner: what a second icon placed there would cut out of this icon."""
    G, sw = A["grid"], A["sw"]
    b = size or round(G * 0.31 * 2) / 2
    m = P["margin_min"] + sw / 2
    clear = P["min_gap"] + sw
    out = []
    for name, cx, cy in (("top-right", G - m - b / 2, m + b / 2), ("bottom-right", G - m - b / 2, G - m - b / 2), ("bottom-left", m + b / 2, G - m - b / 2), ("top-left", m + b / 2, m + b / 2)):
        cut, runs, lines = Counter(), 0, 0
        for sp, lv in zip(A["strokes"], A["levels"]):
            ps = sample(sp, 0.05)
            inside = (np.abs(ps.real - cx) < b / 2 + clear) & (np.abs(ps.imag - cy) < b / 2 + clear)
            if inside.any():
                lines += 1
                cut[lv] += inside.sum() * 0.05
                runs += int((np.diff(inside.astype(int)) == 1).sum() + inside[0])
        score = cut.get("1", 0) * 3 + cut.get("2", 0) + cut.get("3", 0) * 0.5 + lines * 2 + runs
        out.append((score, name, (cx, cy), b, cut, lines, runs))
    return sorted(out)


# ---------------------------------------------------------------- cli

def _fmt(v):
    return f"{round(v, 3):g}"


def _emit(path, closed):
    out, prev, start = [], None, None
    pt = lambda z: f"{_fmt(z.real)} {_fmt(z.imag)}"
    for sg in path:
        if prev is None or abs(sg.start - prev) > 1e-6:
            if start is not None and closed and abs(prev - start) < 1e-6:
                out.append("Z")
            out.append("M" + pt(sg.start))
            start = sg.start
        n = type(sg).__name__
        if n == "Line" and closed and start is not None and abs(sg.end - start) < 1e-6 and len(out) > 1:
            pass  # the closing line: Z draws it
        elif n == "Line":
            out.append("L" + pt(sg.end))
        elif n == "CubicBezier":
            out.append(f"C{pt(sg.control1)} {pt(sg.control2)} {pt(sg.end)}")
        elif n == "QuadraticBezier":
            out.append(f"Q{pt(sg.control)} {pt(sg.end)}")
        else:
            out.append(f"A{_fmt(sg.radius.real)} {_fmt(sg.radius.imag)} {_fmt(sg.rotation)} {int(sg.large_arc)} {int(sg.sweep)} {pt(sg.end)}")
        prev = sg.end
    if start is not None and closed and abs(prev - start) < 1e-6:
        out.append("Z")
    return "".join(out)


def small_figure(sub, grid):
    """a closed concave figure under about 70% of the frame (a star, a sparkle, a play triangle): its corners stay sharp,
    because rounding them smooths the figure into a blob at real size; the round join already softens them"""
    if len(sub) < 3 or abs(sub.start - sub.end) > 0.05:
        return False
    x0, x1, y0, y1 = sub.bbox()
    if max(x1 - x0, y1 - y0) >= 0.7 * grid:
        return False
    # only figures with concave corners (a star, a sparkle) keep sharp points; a convex one (a play triangle)
    # is softened like any shape: the designer preferred the rounded triangle
    z = np.array([sub.point(t) for t in np.linspace(0, 1, 240, endpoint=False)])
    d1 = np.roll(z, -1) - z
    ok = np.abs(d1) > 1e-6
    ang = np.angle(np.roll(d1, -1)[ok] / d1[ok])
    big = np.abs(ang) > 1e-3
    return bool((ang[big] > 0).any() and (ang[big] < 0).any())


def _join_tiny_gaps(d, tol=1e-3):
    """svgpathtools writes a new 'M' wherever two pieces miss each other by float noise (7.228 vs 7.22799...).
    A 'Z' after such an 'M' closes only the last piece and draws a stray line across the shape, so drop every
    'M' that starts where the previous piece ended."""
    chunks = re.split(r"\s*(?=M\s)", d.strip())
    if len(chunks) < 2:
        return d
    res = chunks[0]
    for ch in chunks[1:]:
        prev = re.findall(r"-?\d*\.?\d+(?:e-?\d+)?", res)
        m = re.match(r"M\s*(-?\d*\.?\d+(?:e-?\d+)?)[,\s]+(-?\d*\.?\d+(?:e-?\d+)?)\s*(.*)$", ch, flags=re.S)
        if m and len(prev) >= 2 and abs(float(prev[-2]) - float(m.group(1))) < tol and abs(float(prev[-1]) - float(m.group(2))) < tol:
            res += " " + m.group(3)
        else:
            res += " " + ch
    return res


def soften_svg(path, r=0.75, limit=80):
    """Round every acute angle (inner angle under `limit` degrees) between two pieces of one line: crop both
    pieces by r and bridge them with a quadratic curve whose control point is the old corner."""
    from svgpathtools import QuadraticBezier, Path as SPath
    t = open(path).read()
    count = [0]
    vb_ = re.search(r'viewBox="[\d.\s-]+?([\d.]+)\s+[\d.]+"', t)
    grid_ = float(vb_.group(1)) if vb_ else 16.0
    def fix_d(d):
        sp = parse_path(d)
        if sp.length() < 0.1:  # a dot (zero-length line): nothing to soften
            return d
        out = []
        for sub in sp.continuous_subpaths():
            segs = [x for x in sub if x.length() > 0.02]
            if not segs:
                continue
            closed = len(segs) >= 2 and abs(sub.start - sub.end) < 0.02  # a lens of two arcs is closed too
            if small_figure(sub, grid_):
                out.append(SPath(*segs))
                continue
            x0_, x1_, y0_, y1_ = sub.bbox()
            r_here = max(r, 1.0) if closed and max(x1_ - x0_, y1_ - y0_) < 0.45 * grid_ else r  # small convex figures: rounder (designer: more rounding for the play triangle)
            n = len(segs)
            cut_end = [0.0] * n
            cut_start = [0.0] * n
            corners = {}
            for i in range(n if closed else n - 1):
                s1, s2 = segs[i], segs[(i + 1) % n]
                if abs(s1.end - s2.start) > 0.02:
                    continue
                inner = 180 - math.degrees(abs(np.angle(s2.unit_tangent(0.0) / s1.unit_tangent(1.0))))
                if inner >= limit:
                    continue
                # crop so the corner's radius is r: the tangent length is r / tan(inner / 2)
                rr = min(r_here / math.tan(math.radians(max(inner, 5)) / 2), s1.length() * 0.45, s2.length() * 0.45)
                if rr < 0.15:
                    continue
                cut_end[i] = rr
                cut_start[(i + 1) % n] = rr
                corners[i] = s1.end
            if not corners:
                out.append(SPath(*segs))
                continue
            count[0] += len(corners)
            cropped = []
            for i, x in enumerate(segs):
                L = x.length()
                a = x.ilength(cut_start[i]) if cut_start[i] else 0.0
                b = x.ilength(L - cut_end[i]) if cut_end[i] else 1.0
                cropped.append(x.cropped(a, b) if (a > 0 or b < 1) else x)
            pieces = []
            for i, x in enumerate(cropped):
                pieces.append(x)
                if i in corners:
                    nxt = cropped[(i + 1) % n]
                    pieces.append(QuadraticBezier(x.end, corners[i], nxt.start))
            out.append(SPath(*pieces))
        ds = []
        for p_ in out:
            d_ = _join_tiny_gaps(p_.d())
            if abs(p_.start - p_.end) < 0.02 and len(p_) > 2:
                d_ += "Z"
            ds.append(d_)
        return " ".join(ds)
    def rep(m):
        el = m.group(0)
        if 'd="' not in el:
            return el
        return re.sub(r'\sd="([^"]*)"', lambda mm: ' d="' + fix_d(mm.group(1)) + '"', el, count=1)
    t2 = re.sub(r"<path\b[^>]*/>", rep, t)
    if count[0]:
        open(path, "w").write(t2)
    return count[0]


def norm_part(n):
    """a part name reduced to its kind: 'arrow head 2' -> 'arrow head', 'back shoulders' -> 'shoulders'"""
    n = re.sub(r"\(.*?\)", "", (n or "").lower())
    n = re.sub(r"\b(back|front|left|right|top|bottom|small|big|inner|outer|\d+)\b", " ", n)
    return " ".join(n.split())


def part_size(sp):
    """one number that says how big a part is: its longest bounding side (a dot counts 0)"""
    if sp.length() < 0.1:
        return 0.0
    x0, x1, y0, y1 = sp.bbox()
    return round(max(x1 - x0, y1 - y0), 2)


def set_memory(As, ics):
    """What the set has settled on, so every new icon repeats it: caps, joins, stroke and dot width, corner radii,
    arc kinds, arrow head barbs, and the size of every part that repeats across icons."""
    caps, joins, widths, dots = Counter(), Counter(), Counter(), Counter()
    radii, barbs, arcs = Counter(), [], Counter()
    parts = {}
    for A, ic in zip(As, ics):
        caps.update(ic["caps"]); joins.update(ic["joins"])
        for sp, w in zip(ic["strokes"], ic["swidths"]):
            (dots if sp.length() < 0.1 else widths)[round(w, 2)] += 1
        for r in A.get("radii", []):
            radii[round(r * 4) / 4] += 1
        for tip, err, ratio, i, j in arrow_heads(ic["strokes"]):
            segs = [x for x in ic["strokes"][i] if x.length() > 0.02]
            L_ = round(sum(x.length() for x in segs) / len(segs), 2)
            if L_ <= 5:  # longer "barbs" are cube edges and roof lines, not arrow heads
                barbs.append(L_)
        for sp in ic["strokes"]:
            for sg in sp:
                if kind(sg) != "line" and sg.length() > 0.5:
                    t_ = abs(turn(sg))
                    arcs["full circle" if t_ > 300 else "half" if 170 < t_ <= 190 else "2/5 (144)" if 130 < t_ <= 155 else "1/3 (120)" if 110 < t_ <= 130 else "quarter" if 80 < t_ <= 100 else "other"] += 1
        for nm, sp in zip(ic["parts"], ic["strokes"]):
            k = norm_part(nm)
            if k:
                parts.setdefault(k, []).append((A["name"], part_size(sp)))
    rep = {k: v for k, v in parts.items() if len({n.split("--")[0] for n, _ in v}) >= 2}
    canon = {}
    for k, v in rep.items():
        sizes = sorted(sz for _, sz in v)
        med = sizes[len(sizes) // 2]
        canon[k] = dict(size=med, icons=len(v), outliers=[(n, sz) for n, sz in v if med and abs(sz - med) / med > 0.2])
    return dict(caps=dict(caps.most_common()), joins=dict(joins.most_common()), stroke=dict(widths.most_common()), dot=dict(dots.most_common()),
                radii=dict(sorted(radii.items())), arcs=dict(arcs.most_common()),
                arrow_barb=(sorted(barbs)[len(barbs) // 2] if barbs else None), arrow_barbs=sorted(set(barbs)),
                parts={k: dict(size=v["size"], icons=v["icons"]) for k, v in sorted(canon.items())},
                outliers={k: v["outliers"] for k, v in sorted(canon.items()) if v["outliers"]})


def safe_move(path, dx, dy, margin=0.4):
    """move_svg, clamped so the ink keeps the margin inside the frame. Returns the move made."""
    ic_ = load(path)
    hs = ic_.get("sw", 1.2) / 2 if isinstance(ic_.get("sw"), (int, float)) else 0.6
    bx = [sp.bbox() for sp in ic_["strokes"] if len(sp)]
    if bx:
        G_ = ic_["grid"]
        x0, x1 = min(b[0] for b in bx) - hs, max(b[1] for b in bx) + hs
        y0, y1 = min(b[2] for b in bx) - hs, max(b[3] for b in bx) + hs
        dx = max(min(dx, G_ - margin - x1), margin - x0) if x1 - x0 < G_ - 2 * margin else dx
        dy = max(min(dy, G_ - margin - y1), margin - y0) if y1 - y0 < G_ - 2 * margin else dy
        dx, dy = round(dx * 4) / 4, round(dy * 4) / 4
    if dx or dy:
        move_svg(path, dx, dy)
    return dx, dy


def move_svg(path, dx, dy):
    """Move every shape of the icon (masks included) by dx,dy by rewriting coordinates: no transform is left behind."""
    raw = open(path).read()
    mv = lambda m_: f'{m_.group(1)}{_emit(parse_path(m_.group(2)).translated(complex(dx, dy)), "z" in m_.group(2).lower())}"'
    raw = re.sub(r'(\sd=")([^"]+)"', mv, raw)
    for keys, dv in ((("cx", "x1", "x2"), dx), (("cy", "y1", "y2"), dy)):
        for k in keys:
            raw = re.sub(rf'(\s{k}=")(-?[\d.]+)"', lambda m_: f'{m_.group(1)}{_fmt(float(m_.group(2)) + dv)}"', raw)

    def rect(m_):
        t = m_.group(0)
        if 'width="16" height="16"' in t and "x=" not in t:  # the mask's full-frame white rect stays
            return t
        t = re.sub(r'(\sx=")(-?[\d.]+)"', lambda q: f'{q.group(1)}{_fmt(float(q.group(2)) + dx)}"', t)
        return re.sub(r'(\sy=")(-?[\d.]+)"', lambda q: f'{q.group(1)}{_fmt(float(q.group(2)) + dy)}"', t)
    raw = re.sub(r'<rect\b[^>]*>', rect, raw)
    raw = re.sub(r'data-home="([^"]+)"', lambda m_: 'data-home="' + ",".join(_fmt(float(v) + (dx if k % 2 == 0 else dy)) for k, v in enumerate(m_.group(1).split(","))) + '"', raw)
    open(path, "w").write(raw)


def widen_svg(path, clear=None):
    """Open an existing cut to the cut rule: every line end of the main shape that stops closer to the second icon
    than `clear` (default one stroke width) is trimmed back along its own line until it keeps that clear space."""
    raw = open(path).read()
    root = ET.fromstring(raw)
    sw = float(root.get("stroke-width", 1.5))
    clear = sw if clear is None else clear
    els = re.findall(r'<(?:path|circle|rect|line|ellipse)\b[^>]*/>', raw)
    badge = [e for e in els if 'data-level="badge"' in e]
    if not badge:
        return 0
    bz = np.concatenate([sample(_to_path(ET.fromstring(e))) for e in badge if _to_path(ET.fromstring(e)) is not None])
    def bw(e):
        m_ = re.search(r'stroke-width="([\d.]+)"', e)
        return float(m_.group(1)) if m_ else sw
    bhalf = max(bw(e) for e in badge) / 2
    need = clear + sw / 2 + bhalf  # centreline distance an end must keep from the badge's centreline
    n_fix = 0
    for e in els:
        if e in badge or not e.startswith("<path"):
            continue
        pth = _to_path(ET.fromstring(e))
        if pth is None or pth.length() < 0.05:
            continue
        subs = []
        changed = False
        for sp in pth.continuous_subpaths():
            L = sp.length()
            closed = abs(sp.start - sp.end) < 1e-6
            if closed or L < 0.1:
                subs.append((sp, closed))
                continue
            t0, t1 = 0.0, L
            for _ in range(60):
                z = sp.point(sp.ilength(t0)) if t0 > 0 else sp.start
                d = np.abs(bz - z).min()
                if d >= need - 0.01 or t1 - t0 < 0.3:
                    break
                t0 += max(0.02, need - d)
                changed = True
            for _ in range(60):
                z = sp.point(sp.ilength(t1)) if t1 < L else sp.end
                d = np.abs(bz - z).min()
                if d >= need - 0.01 or t1 - t0 < 0.3:
                    break
                t1 -= max(0.02, need - d)
                changed = True
            if t1 - t0 < 2 * sw:  # what is left would be a stub: drop it
                changed = True
                continue
            if t0 > 0 or t1 < L:
                sp = sp.cropped(sp.ilength(t0) if t0 > 0 else 0, sp.ilength(t1) if t1 < L else 1)
            subs.append((sp, False))
        if changed:
            n_fix += 1
            d_new = "".join(_emit(sp_, cl_) for sp_, cl_ in subs)
            ne = re.sub(r'\sd="[^"]*"', f' d="{d_new}"', e) if ' d="' in e else e
            raw = raw.replace(e, ne) if d_new else raw.replace(e, "")
    open(path, "w").write(raw)
    return n_fix


def clip_svg(path, clear=None, box=None, sw=None, cutter=None, safe=None, strokes_only=False):
    """Complex cut-off: end the primary's lines before the second icon instead of knocking a shape out of them.
    Every element that is not data-level="badge" is trimmed where it enters the box around the badge
    (badge bounds + half stroke + clear + the round cap), pieces shorter than two strokes are dropped, the mask goes."""
    raw = open(path).read()
    root = ET.fromstring(raw)
    sw = sw or float(root.get("stroke-width", 1.5))
    if clear is None:
        clear = sw  # a cut leaves the safe line plus half a stroke: one stroke width of clear space on every side
    els = re.findall(r'<(?:path|circle|rect|line|ellipse)\b[^>]*/>', raw)
    mask_txt = "".join(re.findall(r'<mask\b.*?</mask>', raw, flags=re.S))
    els = [e for e in els if e not in mask_txt]
    def to_path(e):
        el = ET.fromstring(e)
        return _to_path(el)
    if "data-home=" not in raw:  # the primary's box before any cut: balance centres this, not the trimmed lines
        hb = [to_path(e).bbox() for e in els if 'data-level="badge"' not in e and to_path(e) is not None and to_path(e).length() > 0.05]
        if hb:
            raw = raw.replace("<svg ", '<svg data-home="' + ",".join(_fmt(v) for v in (min(b[0] for b in hb), min(b[2] for b in hb), max(b[1] for b in hb), max(b[3] for b in hb))) + '" ', 1)
    if cutter:  # cut against named parts instead of the badge (a front bust cutting the one behind it)
        names = [n.strip() for n in cutter.split(",")]
        badge = [e for e in els if any(f'data-part="{n}"' in e for n in names)]
    else:
        badge = [e for e in els if 'data-level="badge"' in e]
    if box is None:
        if not badge:
            raise SystemExit(f"{path}: no data-level=\"badge\" element and no --box")
        zs = np.concatenate([sample(to_path(e)) if to_path(e).length() > 0.05 else np.array([to_path(e)[0].start]) for e in badge])
        # method 2: the second icon's rubber band (convex hull of its centerlines), grown by its half stroke
        # plus the safe line; the primary's strokes are point-cut where they enter it, so their caps stay clear
        g = sw / 2 + (safe if safe is not None else clear) + sw / 2
        box = (zs.real.min() - g, zs.imag.min() - g, zs.real.max() + g, zs.imag.max() + g)
        from scipy.spatial import ConvexHull
        from matplotlib.path import Path as MPath
        hp = np.c_[zs.real, zs.imag]
        try:
            hv = hp[ConvexHull(hp).vertices] if len(hp) > 3 else hp
        except Exception:  # a straight cutter (one line): its hull is the segment itself
            k0, k1 = np.argmin(hp[:, 0] + hp[:, 1]), np.argmax(hp[:, 0] + hp[:, 1])
            hv = hp[[k0, k1]]
        hull = MPath(hv)
        edges = [(complex(*hv[k]), complex(*hv[(k + 1) % len(hv)])) for k in range(len(hv))]
        def segd(z, a, b):
            ab = b - a
            t = 0 if abs(ab) < 1e-9 else min(1, max(0, ((z - a) * ab.conjugate()).real / abs(ab) ** 2))
            return abs(z - (a + ab * t))
        if strokes_only:  # method 1: point cut against the cutter's own strokes plus the safe line (a person behind a person)
            inside = lambda z: np.abs(zs - z).min() < g
        else:
            inside = lambda z: hull.contains_point((z.real, z.imag)) or min(segd(z, a, b) for a, b in edges) < g
    else:
        inside = lambda z: box[0] < z.real < box[2] and box[1] < z.imag < box[3]
    for e in els:
        if e in badge:
            continue
        pth = to_path(e)
        if pth is None or pth.length() < 0.05:
            if pth is not None and len(pth) and inside(pth[0].start):
                raw = raw.replace(e, "")
            continue
        out, touched = [], False
        for sp in pth.continuous_subpaths():
            L = sp.length()
            n = max(16, int(L / 0.02))
            Ts = [sp.ilength(L * k / n) if 0 < k < n else float(k == n) for k in range(n + 1)]
            keep = [not inside(sp.point(T)) for T in Ts]
            if all(keep):
                out.append(_emit(sp, abs(sp.start - sp.end) < 1e-6 and "z" in e.lower() or e.startswith("<circle") or e.startswith("<rect")))
                continue
            touched = True
            runs, cur = [], None
            for k, kp in enumerate(keep + [False]):
                if kp and cur is None:
                    cur = k
                elif not kp and cur is not None:
                    runs.append((cur, k - 1))
                    cur = None
            closed = abs(sp.start - sp.end) < 1e-6
            pieces = []
            for a, b in runs:
                if b > a:
                    pieces.append(sp.cropped(Ts[a], Ts[b]))
            if closed and len(pieces) > 1 and keep[0] and keep[-1]:  # the run that wraps around the start is one piece
                pieces = [Path(*(list(pieces[-1]) + list(pieces[0])))] + pieces[1:-1]
            for pc in pieces:
                if pc.length() >= 2 * sw:
                    out.append(_emit(pc, False))
        if not touched:
            continue
        if not out:
            raw = raw.replace(e, "")
            continue
        attrs = "".join(f' {k}="{v}"' for k, v in re.findall(r'\s([\w:-]+)="([^"]*)"', e) if k not in ("d", "cx", "cy", "r", "rx", "ry", "x", "y", "width", "height", "x1", "y1", "x2", "y2"))
        raw = raw.replace(e, f'<path{attrs} d="{"".join(out)}"/>')
    raw = re.sub(r'\s*<mask\b.*?</mask>', '', raw, flags=re.S)
    raw = re.sub(r'<g mask="url\(#[^)]*\)">(.*?)</g>', r'\1', raw, flags=re.S)
    open(path, "w").write(raw)
    return box


BY = {"bounds": "c_box", "trimmed": "c_trim", "rubber": "c_hull", "primary": "c_prim", "symmetric": "c_dom", "quadrants": "c_quad", "ink": "c_ink"}


def expand(paths):
    out = []
    for p in paths:
        out += sorted(glob.glob(os.path.join(p, "*.svg"))) if os.path.isdir(p) else [p]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("profile", "check", "review", "xray", "studio", "feedback", "render", "slot", "balance", "clip", "soften", "set", "make", "widen"))
    ap.add_argument("--clear", type=float, default=None, help="clip: clear space kept between the trimmed line ends and the second icon (default: half the stroke width, the designer's cut rule)")
    ap.add_argument("--box", help="clip: x0,y0,x1,y1 instead of the box around the badge")
    ap.add_argument("--cutter", help="clip: data-part names (comma separated) that cut, instead of the badge")
    ap.add_argument("--strokes", action="store_true", help="clip: cut against the cutter's strokes (method 1), not its rubber band (method 2)")
    ap.add_argument("--r", type=float, default=0.75, help="soften: corner radius for sharp angles (0.5-1)")
    ap.add_argument("--force", action="store_true", help="xray: write the page even when the safe zone is broken (for your own eyes only, never publish)")
    ap.add_argument("--by", choices=tuple(BY) + ("auto",), help="balance: center model to put on the frame center; auto = each icon's own model (its data-center)")
    ap.add_argument("--move", help="balance: move by dx,dy instead of a model")
    ap.add_argument("--picks", help="balance: text copied from the review page's Picks (name: Model dx,dy per line)")
    ap.add_argument("--step", type=float, default=0.25, help="balance: round the move to this step (0 = exact)")
    ap.add_argument("svgs", nargs="*")
    ap.add_argument("--grid", type=float, help="profile without references: grid size")
    ap.add_argument("--stroke", type=float, help="stroke width: overrides the style's stroke (stroke is variable per set); for profile without references, the starting stroke")
    ap.add_argument("--before", help="studio: folder with the old versions of reworked icons (same file names)")
    ap.add_argument("--title", help="studio/review: page title")
    ap.add_argument("--session", help="studio: id that ties votes to this run (default: from the title)")
    ap.add_argument("--style", help="style profile json")
    ap.add_argument("--name", help="profile name (profile)")
    ap.add_argument("--drawn", action="store_true", help="icons are newly drawn: also check coordinate snapping")
    ap.add_argument("--cols", type=int, default=6, help="xray image: icons per row")
    ap.add_argument("--more", action="store_true", help="make: allow a round past the limit of 3 (only when the user asked for more rounds)")
    ap.add_argument("-q", "--quiet", action="store_true", help="print only icons with ERROR/WARN/NOTE, and only those lines")
    ap.add_argument("-o", "--out")
    o = ap.parse_args()
    if o.cmd == "feedback":
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import studio as _st
        for pth in o.svgs:
            print(_st.feedback_summary(pth))
        return 0
    files = expand(o.svgs)
    if o.cmd == "widen":
        for pth in files:
            print(f"{os.path.basename(pth)}: {widen_svg(pth, o.clear)} line(s) trimmed back to the cut rule")
        return 0
    if o.cmd == "clip":
        for pth in files:
            bx = clip_svg(pth, o.clear, tuple(float(v) for v in o.box.split(",")) if o.box else None, cutter=o.cutter, strokes_only=o.strokes)
            print(f"{os.path.basename(pth)}: lines trimmed at box {', '.join(f(v) for v in bx)}")
        return 0
    if o.cmd == "make":
        # one call per drawing round: soften, balance by each icon's own model, check, render a sheet.
        # Prints only what needs work, so a round costs one tool call instead of four.
        import contextlib, io
        # round limit: each icon name gets 3 make rounds within 30 minutes. A 4th round is refused, because past
        # three rounds the drawing rarely improves and the time is better spent reporting what is still weak.
        log_p = os.path.join(tempfile.gettempdir(), "icon_make_rounds.json")
        try:
            log_ = json.load(open(log_p))
        except Exception:
            log_ = {}
        now_ = time.time()
        # rounds are counted per icon file (name and folder), so separate runs and agents don't share a count
        names_ = [os.path.abspath(p_) for p_ in files]
        for n_ in names_:
            log_[n_] = [t_ for t_ in log_.get(n_, []) if now_ - t_ < 1800]
        over_ = [n_ for n_ in names_ if len(log_[n_]) >= 3]
        if over_ and not o.more:
            print(f"STOP: round limit reached (3 make rounds in 30 min) for {', '.join(over_)}. Don't draw another round: "
                  "report these as they are, with what is still weak. Only the user can ask for more rounds (then pass --more).")
            return 3
        for n_ in names_:
            log_[n_].append(now_)
        json.dump(log_, open(log_p, "w"))
        for pth in files:
            soften_svg(pth, o.r)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            sys.argv = [sys.argv[0], "balance", *files, "--by", "auto"] + (["--style", o.style] if o.style else [])
            main()
        moved = [ln for ln in buf.getvalue().splitlines() if re.search(r"-?\d", ln.split(":")[-1]) and "kept" not in ln and " 0,0" not in ln]
        P = dict(DEFAULT)
        if o.style:
            P.update(json.load(open(o.style)))
        if o.stroke:
            P = with_stroke(P, o.stroke)
        P["safe_stroke"] = max(float(P.get("safe_stroke", 2)), 2.0)
        As_ = [analyse(load(p_)) for p_ in files]
        Fs_ = [findings(A_, P, True) for A_ in As_]
        if len(As_) > 1:
            family_notes(As_, Fs_, P)
        out_ = o.out or "/tmp/make.png"
        render_sheet(As_, out_)
        bad_n = 0
        for A_, F_ in zip(As_, Fs_):
            bad = [x for x in F_ if x[0] in ("error", "warn")]
            bad_n += bool(bad)
            if bad:
                print(A_["name"] + "\n" + "\n".join(f"  {l.upper():5} {c}: {t}" for l, c, t in bad))
        if moved:
            print("balanced: " + "; ".join(moved))
        print(f"{len(As_)} icons, {bad_n} need work. Sheet: {out_} (Read it and look)")
        return 1 if bad_n else 0
    As = [analyse(load(p)) for p in files]
    if o.cmd == "set":
        # set memory: what the set has settled on, written into the style so every new icon repeats it
        ics = [load(p_) for p_ in files]
        As_ = [analyse(ic) for ic in ics]
        M = set_memory(As_, ics)
        if o.style:
            P0 = json.load(open(o.style))
            P0["set_memory"] = {k: v for k, v in M.items() if k != "outliers"}
            json.dump(P0, open(o.style, "w"), indent=2, ensure_ascii=False)
        print(f"caps {M['caps']}  joins {M['joins']}  stroke {M['stroke']}  dots {M['dot']}")
        print(f"radii {M['radii']}")
        print(f"arcs {M['arcs']}")
        print(f"arrow barb {M['arrow_barb']} (seen {M['arrow_barbs']})")
        print("repeated parts: " + ", ".join(f"{k} {v['size']} (x{v['icons']})" for k, v in M["parts"].items()))
        for k, v in M["outliers"].items():
            print(f"OFF THE SET  {k} (set size {M['parts'][k]['size']}): " + ", ".join(f"{n} {sz}" for n, sz in v))
        return 0
    if o.cmd == "soften":
        for pth in files:
            n_ = soften_svg(pth, o.r)
            print(f"{os.path.basename(pth)}: {n_} sharp angle(s) rounded r{f(o.r)}" if n_ else f"{os.path.basename(pth)}: no sharp angles")
        return 0
    if o.cmd == "balance":
        picks = {}
        if o.picks:
            for ln in open(o.picks).read().splitlines():
                m_ = re.match(r"\s*(\S+):.*?(-?\+?[\d.]+),\s*(-?\+?[\d.]+)\s*$", ln)
                if m_:
                    picks[m_.group(1)] = (float(m_.group(2)), float(m_.group(3)))
        rnd = (lambda v: round(v / o.step) * o.step) if o.step else (lambda v: v)
        for pth, A in zip(files, As):
            if o.picks:
                if A["name"] not in picks:
                    continue
                dx, dy = picks[A["name"]]
            elif o.move:
                dx, dy = (float(v) for v in o.move.split(","))
            elif o.by == "auto":
                Pb = dict(DEFAULT)
                if o.style:
                    Pb.update(json.load(open(o.style)))
                dc = (re.search(r'data-center="([^"]*)"', open(pth).read()) or [None, ""])[1].lower()
                if any(str(a_).split(":")[0].strip() == A["name"] for a_ in Pb.get("approved", [])):
                    print(f"{A['name']}: approved, kept")
                    continue
                if re.search(r"hangs|stays|unchanged|stands alone|not recenter|badge", dc):  # combined icons: the primary alone is centred, the second icon is ignored
                    ic_ = load(pth)
                    prim = [sp for sp, l in zip(ic_["strokes"], ic_["levels"]) if l != "badge" and sp.length() > 0.1]
                    hm_ = re.search(r'data-home="([^"]+)"', open(pth).read())
                    if hm_:  # cut by clip: centre the primary as it stood before the cut
                        x0h, y0h, x1h, y1h = (float(v) for v in hm_.group(1).split(","))
                        prim = [Path(Line(complex(x0h, y0h), complex(x1h, y1h)))]
                    if prim:
                        bx = [sp.bbox() for sp in prim]
                        G_ = ic_["grid"]
                        mx_ = G_ / 2 - (min(b[0] for b in bx) + max(b[1] for b in bx)) / 2
                        my_ = G_ / 2 - (min(b[2] for b in bx) + max(b[3] for b in bx)) / 2
                        if not hm_ and max(abs(mx_), abs(my_)) > 1.0:  # a cut primary looks off-centre by its missing part
                            print(f"{A['name']}: combined, kept: the main shape looks cut (it would move {sf(rnd(mx_))},{sf(rnd(my_))}). Cut it with clip, which records its whole box, or centre it by hand")
                            continue
                        mv_ = safe_move(pth, rnd(mx_), rnd(my_)) if abs(mx_) > 0.01 or abs(my_) > 0.01 else (0, 0)
                        print(f"{A['name']}: combined, main shape centred alone {sf(mv_[0])},{sf(mv_[1])}")
                    continue
                if re.search(r"as if whole|circle'?s? cent|ring'?s? cent", dc):  # an open ring: centre the circle it belongs to
                    ic_ = load(pth)
                    arcs_ = [sg for sp in ic_["strokes"] for sg in sp if kind(sg) == "arc"]
                    if arcs_:
                        big = max(arcs_, key=lambda sg: sg.radius.real)
                        G_ = ic_["grid"]
                        mx_, my_ = rnd(G_ / 2 - big.center.real), rnd(G_ / 2 - big.center.imag)
                        if mx_ or my_:
                            safe_move(pth, mx_, my_)
                        print(f"{A['name']}: open ring centred on its circle {sf(mx_)},{sf(my_)}")
                        continue
                model = next((k_ for k_ in ("rubber", "trimmed", "primary", "symmetric", "quadrant", "ink", "forming") if k_ in dc), "bounds")
                model = {"quadrant": "quadrants"}.get(model, model)
                if model == "forming" and not any(abs(sp_.start - sp_.end) < 0.05 for sp_ in load(pth)["strokes"] if sp_.length() > 0.1):
                    model = "bounds"  # nothing closed to form the centre
                # the forming shape: when most of the icon is one closed shape (a card, a ring, a page) and the other
                # parts are too light to add real weight, that shape alone sets the centre
                ic_ = load(pth)
                closed = [(sp.length(), sp) for sp in ic_["strokes"] if sp.length() > 0.1 and abs(sp.start - sp.end) < 0.05]
                total = sum(sp.length() for sp in ic_["strokes"])
                if model in ("bounds", "forming") and closed:
                    Lf, fsp = max(closed, key=lambda c: c[0])
                    fx0_, fx1_, fy0_, fy1_ = fsp.bbox()
                    others = [sp for sp in ic_["strokes"] if sp is not fsp and sp.length() > 0]
                    stick = max([0.0] + [max(fx0_ - b[0], b[1] - fx1_, fy0_ - b[2], b[3] - fy1_, 0) for b in (sp.bbox() for sp in others)])
                    if model == "forming" or (Lf >= 0.6 * total and stick <= 1.0):  # parts that stick out more than 1px add real weight
                        x0_, x1_, y0_, y1_ = fsp.bbox()
                        G_ = ic_["grid"]
                        z = complex((x0_ + x1_) / 2 - G_ / 2, (y0_ + y1_) / 2 - G_ / 2)
                        model = "forming"
                    else:
                        z = A.get(BY.get(model, BY["bounds"]))
                else:
                    z = A.get(BY.get(model, BY["bounds"]))
                made = (0.0, 0.0)
                if z is not None and abs(z) > 1e-9:
                    made = safe_move(pth, -z.real, -z.imag)
                A2 = analyse(load(pth))
                findings(A2, Pb, drawn=True)
                note, q = "", 0j
                tot = made[0] + q.real, made[1] + q.imag  # the move actually made (rounded to 0.25, clamped to the frame)
                print(f"{A['name']}: {model}, moved {sf(tot[0])},{sf(tot[1])}{note}")
                continue
            else:
                z = A.get(BY[o.by or "bounds"])
                if z is None:
                    print(f"{A['name']}: no {o.by} center, skipped")
                    continue
                dx, dy = -z.real, -z.imag
            dx, dy = rnd(dx), rnd(dy)
            if abs(dx) < 1e-9 and abs(dy) < 1e-9:
                print(f"{A['name']}: already balanced")
                continue
            safe_move(pth, dx, dy)
            print(f"{A['name']}: moved {sf(dx)},{sf(dy)}")
        return 0
    if o.cmd == "profile":
        old = json.load(open(o.out)) if o.out and os.path.exists(o.out) else None
        name = o.name or (old or {}).get("name") or "style"
        if As:
            P = make_profile(As, name, old)
        else:
            P = starter(o.grid or 24, o.stroke or 1.5, name)
            P["rules"] = (old or {}).get("rules", [])
        txt = json.dumps(P, indent=2, ensure_ascii=False)
        open(o.out, "w").write(txt + "\n") if o.out else None
        print(txt)
        return 0
    P = dict(DEFAULT)
    if o.style:
        P.update(json.load(open(o.style)))
    if o.stroke:  # stroke is variable per set: the same grid can be drawn at 1.4 or 1.6
        P = with_stroke(P, o.stroke)
    # locked: the safe zone (a band twice the stroke width) is a hard rule; no style profile can lower it
    P["safe_stroke"] = max(float(P.get("safe_stroke", 2)), 2.0)
    if not As:
        ap.error("no svg files given")
    if o.cmd == "slot":
        for A in As:
            print(f"{A['name']}: where a second icon cuts least (best first)")
            for score, name, (cx, cy), b, cut, lines, runs in slots(A, P):
                print(f"  {name:13} center {f(cx)},{f(cy)} size {f(b)}  cuts {lines} line(s) in {runs} place(s): primary {f(cut.get('1', 0))}, secondary {f(cut.get('2', 0))}, tertiary {f(cut.get('3', 0))}")
        return 0
    if o.cmd == "render":
        render_sheet(As, o.out or "icons.png")
        print("wrote", o.out or "icons.png")
        return 0
    Fs = [findings(A, P, o.drawn) for A in As]
    if len(As) > 1:
        family_notes(As, Fs, P)
    SAFE_CODES = ("density", "safeline", "overlap", "lap", "dot-hit", "clip", "arrow-min")
    blocked = [A["name"] for A, F in zip(As, Fs) if any(l == "error" and c in SAFE_CODES or (c in ("overlap", "lap") and l in ("error", "warn")) for l, c, _ in F)]
    if o.cmd in ("xray", "studio") and blocked and not o.force:
        # the safe zone is a hard gate: a page with a broken safe zone is never handed to the designer
        print("BLOCKED: the safe zone around a stroke is broken in " + ", ".join(blocked) + ". Fix them (or pass --force to look at the page yourself; never publish it).")
        return 2
    if o.cmd in ("review", "studio"):
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import studio as _st
    if o.cmd == "review":
        print(_st.review_table(As, Fs, "md"))
        if o.out:
            _st.review_page(As, Fs, P, o.out, o.title or "Icon review")
            print(f"wrote {o.out}")
        return 1 if any(l == "error" for F in Fs for l, _, _ in F) else 0
    if o.cmd == "studio":
        befores = {}
        if o.before:
            for A in As:
                op = os.path.join(o.before, A["name"] + ".svg")
                if os.path.exists(op) and open(op).read().strip() != A["raw"].strip():
                    Ao = analyse(load(op))
                    befores[A["name"]] = (Ao, findings(Ao, P, False))
        out_ = o.out or "studio.html"
        ses, n, n_re = _st.studio(As, Fs, P, out_, card, LEGEND, befores, o.title or "Icon studio", o.session)
        print(f"wrote {out_}: {n} icons ({n_re} with the old version beside them), session '{ses}'. "
              "Publish it as an artifact with a database so votes come back (collection 'studio'), or open it locally and ask for Export feedback.")
        return 0
    if o.cmd == "xray":
        base = os.path.splitext(o.out or "xray.html")[0]
        xray_page(As, Fs, P, base + ".html")
        xray_png(As, Fs, base + ".png", cols=o.cols)
        print(f"wrote {base}.html (for the user) and {base}.png (open it and look)")
    if o.quiet:
        for A, F in zip(As, Fs):
            bad = [x for x in F if x[0] in ("error", "warn", "note")]
            if bad:
                print(A["name"] + "\n" + "\n".join(f"  {l.upper():5} {c}: {t}" for l, c, t in bad))
        print(f"{len(As)} icons, {sum(any(x[0] in ('error', 'warn') for x in F) for F in Fs)} with errors or warnings")
    else:
        print("\n\n".join(report(A, F, P) for A, F in zip(As, Fs)))
    return 1 if any(l in ("error", "warn") for F in Fs for l, _, _ in F) else 0


def _log_call():
    """time every call, so a batch run can be measured step by step (/tmp/icon_calls.log: start, seconds, cwd, args)"""
    import atexit
    t0 = time.time()
    def done():
        try:
            with open(os.path.join(tempfile.gettempdir(), "icon_calls.log"), "a") as fh:
                fh.write(f"{time.strftime('%H:%M:%S', time.localtime(t0))}\t{time.time() - t0:.2f}\t{os.getcwd()}\t{' '.join(sys.argv[1:])[:300]}\n")
        except Exception:
            pass
    atexit.register(done)


if __name__ == "__main__":
    _log_call()
    sys.exit(main())
