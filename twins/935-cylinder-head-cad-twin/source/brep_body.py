"""Whole-body B-rep of the bare head, built on the v2 body without a Boolean (#695).

T2 fused prism bands with OCCT and stopped on a 10 mm slab: 13 solids, invalid.
This builder never asks OCCT to unite anything. It starts from the v2 body, a
closed, consistently wound triangle solid that the independent scorecard has
already measured, and regroups its triangles into B-rep faces:

- cap: connected horizontal triangles at one height with one normal sign, one
  planar face (Geom_Plane) with every boundary loop of the group;
- strip: the wall triangles of one band between two sections, when they form an
  annulus between one bottom ring and one top ring with no vertex inside. Each
  strip becomes two faces, each a degree (1, 1) B-spline surface ruled between
  its bottom and top polylines (a loft through two section wires). The rulings
  follow v2's own cross edges; where v2 fans several triangles from one vertex
  the fan is replaced by rulings spread across it, so that the map between the
  two rings stays strictly increasing. Inside a strip the face is a bilinear
  patch where v2 has a fan of triangles: that is the only place the B-rep's
  geometry may leave v2's;
- triangle: a wall triangle in a group that is not such an annulus (where the
  union cut walls in mid-band) becomes one planar face.

Edges are the polylines where two groups meet, cut at every vertex where the
pair of groups changes and at the two rulings that split each strip. Each edge
is one degree-1 B-spline curve parametrized by chord length; its pcurve on each
face reproduces it exactly (a straight line on a strip's bottom row, a
piecewise-linear map through the ruling map on its top row, a projection on a
plane). Topology comes from the v2 body, so the shell closes where v2 closes,
and v2's enclosed voids become inner shells.

Nothing here certifies the result: BRepCheck, the volume, the STEP round trip
and the independent scorecard (score_twin.py) do, against the acceptance fixed
beforehand in params/brep-acceptance.json.

Usage (one process per stage, so each starts from the shape alone):
  brep_body.py build V2.npz OUT_DIR [--bands V2_BAND_DIR] [--stats-only]
      writes OUT_DIR/brep-body.bin (OCCT binary), brep-body-face-kinds.npy,
      brep-body-face-v2-area.npy and brep-body-build.json
  brep_body.py check OUT_DIR
      BRepCheck_Analyzer on the whole solid, volume, free edges; adds "check"
  brep_body.py tess OUT_DIR [--deflection MM] [--angular RAD]
      writes brep-body-tess.stl and brep-body-tess-faces.npy; adds "tessellation"
  brep_body.py export OUT_DIR TAGS.npy
      writes OUT_DIR/brep-body.step (names and colours by evidence class), reads
      it back as text and as a shape and checks both; writes brep-body-export.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from twin_common import sha256_file, write_json  # noqa: E402

ZTOL = 1e-9        # mm: v2's section levels are exact to 1.2e-11 mm (measured), so this is equality
MIN_LEVEL_VERTICES = 20   # a height holding at least this many vertices is a section level
TOL = 1e-5         # mm: B-rep tolerance of vertices, edges and faces
SEG_EPS = 1e-9     # mm: floor of a segment length, so chord parameters strictly increase
KNOT_EPS = 1e-9    # normalized parameters closer than this are one knot
VOLUME_EPS = 1e-6  # relative error asked of the adaptive volume integration
MAP_GAP_MM = 1e-6  # breakpoints of a ruling map closer than this along either loop are dropped
DEFLECTION_MM = 0.005
ANGULAR_RAD = 0.1
COLOURS = {"observed": (0.72, 0.72, 0.74), "inferred_closure": (0.95, 0.55, 0.15)}   # hypotheses.json


# ---------------------------------------------------------------- mesh topology

def half_edges(f):
    """Half-edge i belongs to triangle i // 3 and runs f[t, k] -> f[t, k + 1]."""

    return f.reshape(-1), f[:, [1, 2, 0]].reshape(-1)


def twin_half_edges(a, b, nv):
    """Opposite half-edge of every half-edge; refuses a mesh that is not a closed 2-manifold."""

    key = np.minimum(a, b) * nv + np.maximum(a, b)
    order = np.argsort(key, kind="stable")
    k = key[order]
    if len(k) % 2 or not np.array_equal(k[0::2], k[1::2]) or not np.all(k[2::2] > k[1:-1:2]):
        raise ValueError("every edge must be shared by exactly two triangles")
    tw = np.empty_like(order)
    tw[order[0::2]] = order[1::2]
    tw[order[1::2]] = order[0::2]
    if np.any(a[tw] != b) or np.any(b[tw] != a):
        raise ValueError("inconsistent winding: an edge is used twice in one direction")
    return tw


def section_levels(v, f, band_dir=None):
    """Heights of v2's sections, and every cap height.

    With `band_dir` (loft_stack.py's private band files) the sections are the
    two ends of every band, as loft_stack.py built them: 411 heights for the
    reference body. The union behind v2 merged coplanar wall triangles across
    sections and its edge refinement left vertices at other heights (39,239
    distinct heights, 1,550 of them with 20 vertices or more), so the heights
    are not read off the body. Without `band_dir` (synthetic solids) a height
    holding MIN_LEVEL_VERTICES vertices or more is a section.
    """

    z = v[:, 2]
    zt = z[f]
    horiz = np.ptp(zt, axis=1) < ZTOL
    if band_dir is not None:
        ends = []
        for p in sorted(Path(band_dir).glob("band-*.npz")):
            bz = np.load(p)["v"][:, 2]
            ends += [bz.min(), bz.max()]
        levels = np.sort(np.concatenate((ends, zt[horiz, 0])))
        return levels[np.concatenate(([True], np.diff(levels) > ZTOL))]
    zs = np.sort(z)
    brk = np.flatnonzero(np.diff(zs) > ZTOL)
    starts = np.concatenate(([0], brk + 1))
    cnt = np.diff(np.concatenate((starts, [len(zs)])))
    levels = np.concatenate((zs[starts][cnt >= MIN_LEVEL_VERTICES], zt[horiz, 0]))
    levels = np.sort(levels)
    return levels[np.concatenate(([True], np.diff(levels) > ZTOL))]


def slice_walls(v, f, levels):
    """Cut every triangle that crosses a section level, exactly, at that level.

    A crossing point is placed on its edge by linear interpolation and shared
    by the edge's two triangles; each piece is coplanar with its triangle, so
    the surface does not move. Pieces are fanned from their first point, in the
    triangle's own winding. Returns new (v, f) and the number of triangles cut.
    """

    z = v[:, 2]
    zt = z[f]
    lo = np.searchsorted(levels, zt.min(axis=1) + ZTOL, side="left")
    hi = np.searchsorted(levels, zt.max(axis=1) - ZTOL, side="right")
    cut = np.flatnonzero(hi > lo)
    new_v, at = [], {}
    nv = len(v)

    def crossing(p, q, k):
        key = (min(p, q), max(p, q), k)
        i = at.get(key)
        if i is None:
            lv = levels[k]
            s = (lv - z[p]) / (z[q] - z[p])
            pt = v[p] + s * (v[q] - v[p])
            pt[2] = lv
            i = nv + len(new_v)
            new_v.append(pt)
            at[key] = i
        return i

    pieces = []
    for t in cut:
        tri = f[t]
        ring = []                                   # (vertex, height) around the triangle
        for e in range(3):
            p, q = int(tri[e]), int(tri[(e + 1) % 3])
            ring.append((p, z[p]))
            zp, zq = z[p], z[q]
            k0 = np.searchsorted(levels, min(zp, zq) + ZTOL, side="left")
            k1 = np.searchsorted(levels, max(zp, zq) - ZTOL, side="right")
            ks = range(k0, k1) if zq > zp else range(k1 - 1, k0 - 1, -1)
            ring += [(crossing(p, q, k), levels[k]) for k in ks]
        bounds = [zt[t].min()] + list(levels[lo[t]:hi[t]]) + [zt[t].max()]
        for z0, z1 in zip(bounds[:-1], bounds[1:]):
            poly = [i for i, zz in ring if z0 - ZTOL <= zz <= z1 + ZTOL]
            for k in range(1, len(poly) - 1):
                pieces.append((poly[0], poly[k], poly[k + 1]))
    keep = np.ones(len(f), dtype=bool)
    keep[cut] = False
    v2 = np.vstack([v] + ([np.array(new_v)] if new_v else []))
    f2 = np.vstack([f[keep]] + ([np.array(pieces, dtype=np.int64)] if pieces else []))
    return v2, f2, int(len(cut))


def group_triangles(v, f, levels):
    """Caps and wall groups by connected components.

    Caps: horizontal triangles at one height with one normal sign. Walls: other
    triangles joined across every edge that does not lie on a section level, so
    a wall group sits between two consecutive levels once the walls are sliced.
    """

    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    a, b = half_edges(f)
    tw = twin_half_edges(a, b, len(v))
    z = v[:, 2]
    zt = z[f]
    horiz = np.ptp(zt, axis=1) < ZTOL
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    up = n[:, 2] > 0
    t = np.arange(len(a)) // 3
    u = tw // 3
    k = np.clip(np.searchsorted(levels, z[a]), 0, len(levels) - 1)
    on_level = (np.abs(levels[k] - z[a]) < ZTOL) | (np.abs(levels[np.maximum(k - 1, 0)] - z[a]) < ZTOL)
    he_on_level = on_level & (np.abs(z[a] - z[b]) < ZTOL)
    cap_link = horiz[t] & horiz[u] & (up[t] == up[u]) & (np.abs(zt[t, 0] - zt[u, 0]) < ZTOL)
    wall_link = ~horiz[t] & ~horiz[u] & ~he_on_level
    link = cap_link | wall_link
    g = coo_matrix((np.ones(int(link.sum())), (t[link], u[link])), shape=(len(f), len(f)))
    _, comp = connected_components(g, directed=False)
    return comp, horiz, up, tw, n


# ---------------------------------------------------------------- strips

def boundary_loops(hes, a, tw, label, lbl):
    """Vertex loops of a region's boundary half-edges, following the triangle fan.

    `hes` are the region's boundary half-edges (their twin lies outside the
    region, whose triangles carry `label == lbl`). At a vertex where the region
    touches itself, the exit is the boundary half-edge reached by turning
    through the region's own triangles, so two loops that share a vertex stay
    two loops. Returns None if the walk does not close.
    """

    bset = {int(h) for h in hes}
    loops, seen = [], set()
    for h0 in bset:
        if h0 in seen:
            continue
        loop, h = [], h0
        while h not in seen:
            seen.add(h)
            loop.append(int(a[h]))
            hn = (h // 3) * 3 + (h % 3 + 1) % 3          # next half-edge of the triangle: starts where h ends
            for _ in range(100000):
                if hn in bset:
                    break
                o = int(tw[hn])                         # cross into the neighbour, still around the same vertex
                if label[o // 3] != lbl:
                    return None
                hn = (o // 3) * 3 + (o % 3 + 1) % 3
            else:
                return None
            h = hn
        if h != h0:
            return None
        loops.append(loop)
    return loops


def arc_params(pts):
    """Cumulative chord length of an open polyline, every segment at least SEG_EPS."""

    seg = np.maximum(np.linalg.norm(np.diff(pts, axis=0), axis=1), SEG_EPS)
    return np.concatenate(([0.0], np.cumsum(seg)))


def signed_area_xy(p):
    x, y = p[:, 0], p[:, 1]
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def strip_of(tris, gid, f, v, a, b, tw, comp):
    """Annulus structure of one wall group, or None (with the reason) if it is not one.

    The group must be bounded by exactly two loops, one on each of two levels,
    with every vertex between them and the topology of an annulus. Vertices
    inside the strip are allowed (v2's union and refinement left some); the
    ruled face passes through its two loops only.
    """

    z = v[:, 2]
    hes = (tris[:, None] * 3 + np.arange(3)).ravel()
    bnd = hes[comp[tw[hes] // 3] != gid]
    loops = boundary_loops(bnd, a, tw, comp, gid)
    if loops is None or len(loops) != 2:
        return None, "not two boundary loops"
    lz = []
    for lp in loops:
        zz = z[lp]
        if np.ptp(zz) > ZTOL:
            return None, "a boundary loop is not on one level"
        lz.append(float(zz[0]))
    if abs(lz[0] - lz[1]) < ZTOL:
        return None, "both loops on one level"
    bot, top = (loops[0], loops[1]) if lz[0] < lz[1] else (loops[1], loops[0])
    lo, hi = min(lz), max(lz)
    zs = z[f[tris]]
    if zs.min() < lo - ZTOL or zs.max() > hi + ZTOL:
        return None, "vertex beyond the two loops"
    if len(set(bot)) != len(bot) or len(set(top)) != len(top) or len(bot) < 3 or len(top) < 3:
        return None, "a loop touches itself"
    nv = len(np.unique(f[tris]))
    ekeys = np.unique(np.minimum(a[hes], b[hes]) * len(v) + np.maximum(a[hes], b[hes]))
    if nv - len(ekeys) + len(tris) != 0:
        return None, "not an annulus"
    sb, st_ = signed_area_xy(v[bot]), signed_area_xy(v[top])
    if abs(sb) < 1e-6 or abs(st_) < 1e-6:
        return None, "loop without area in plan"
    if (sb > 0) != (st_ > 0):
        top = top[::-1]
    return {"bottom": list(bot), "top": list(top), "z": (lo, hi)}, None


def lis_strict(y):
    """Indices of a longest strictly increasing subsequence of y."""

    import bisect

    tails, tails_i, prev = [], [], [-1] * len(y)
    for i, val in enumerate(y):
        k = bisect.bisect_left(tails, val)
        if k == len(tails):
            tails.append(val)
            tails_i.append(i)
        else:
            tails[k] = val
            tails_i[k] = i
        prev[i] = tails_i[k - 1] if k else -1
    out, i = [], tails_i[-1] if tails_i else -1
    while i >= 0:
        out.append(i)
        i = prev[i]
    return out[::-1]


def ruling_map(bp, tp):
    """Correspondence between two closed loops of a strip, as breakpoints of a monotone map.

    bp, tp: loop points, same rotational sense. Each vertex of one loop is paired
    with its closest point on the other (shapely); the pairs form a monotone map
    after a longest increasing subsequence. The top loop starts at its vertex 0
    and the bottom loop at the vertex nearest to that vertex's closest point.
    Returns (bottom start index, x breakpoints, y breakpoints, La, Lb) in arc
    length from the two starts; the map includes (0, 0) and (La, Lb).
    """

    from shapely import line_locate_point, points
    from shapely.geometry import LineString

    n, m = len(bp), len(tp)
    loop_b = LineString(np.vstack((bp, bp[:1]))[:, :2])
    xb0 = arc_params(np.vstack((bp, bp[:1])))
    s0 = float(line_locate_point(loop_b, points(tp[:1, :2]))[0])
    i0 = int(np.argmin(np.minimum(np.abs(xb0[:n] - s0), xb0[-1] - np.abs(xb0[:n] - s0))))
    bp = np.roll(bp, -i0, axis=0)
    bc, tc = np.vstack((bp, bp[:1])), np.vstack((tp, tp[:1]))
    xb, yt = arc_params(bc), arc_params(tc)
    La, Lb = xb[-1], yt[-1]
    lb, lt = LineString(bc[:, :2]), LineString(tc[:, :2])
    # shapely measures along the 2D loops; rescale to the chord parameters (equal up to SEG_EPS)
    sx = np.asarray(line_locate_point(lb, points(tp[1:, :2])), dtype=float) * La / max(lb.length, 1e-30)
    sy = np.asarray(line_locate_point(lt, points(bp[1:, :2])), dtype=float) * Lb / max(lt.length, 1e-30)
    cx = np.concatenate((xb[1:n], sx))
    cy = np.concatenate((sy, yt[1:m]))
    ok = (cx > 1e-9) & (cx < La - 1e-9) & (cy > 1e-9) & (cy < Lb - 1e-9)
    cx, cy = cx[ok], cy[ok]
    o = np.lexsort((-cy, cx))
    cx, cy = cx[o], cy[o]
    keep = lis_strict(list(cy))
    return i0, *separate(np.concatenate(([0.0], cx[keep], [La])), np.concatenate(([0.0], cy[keep], [Lb]))), La, Lb


def separate(x, y):
    """Drop breakpoints closer than MAP_GAP_MM to the one kept before them (the last one is kept)."""

    kx, ky = [x[0]], [y[0]]
    for xi, yi in zip(x[1:-1], y[1:-1]):
        if xi - kx[-1] > MAP_GAP_MM and yi - ky[-1] > MAP_GAP_MM and x[-1] - xi > MAP_GAP_MM and y[-1] - yi > MAP_GAP_MM:
            kx.append(xi)
            ky.append(yi)
    return np.array(kx + [x[-1]]), np.array(ky + [y[-1]])


def force_point(x, y, px, py):
    """Breakpoints with (px, py) inserted and every breakpoint that would break monotonicity removed."""

    keep = (((x < px - MAP_GAP_MM) & (y < py - MAP_GAP_MM)) | ((x > px + MAP_GAP_MM) & (y > py + MAP_GAP_MM)))
    keep[0] = keep[-1] = True
    xs = np.concatenate((x[keep], [px]))
    ys = np.concatenate((y[keep], [py]))
    o = np.argsort(xs)
    return xs[o], ys[o]


def merge_knots(values):
    s = np.sort(np.asarray(values, dtype=np.float64))
    keep = np.concatenate(([True], np.diff(s) > KNOT_EPS))
    s = s[keep]
    s[0], s[-1] = 0.0, 1.0
    return s


def interp_polyline(params, pts, q):
    return np.column_stack([np.interp(q, params, pts[:, k]) for k in range(3)])


def strip_halves(st, v):
    """Two halves of a strip: rows, ruling map, knots and the rulings' vertices.

    The halves meet on two rulings between loop vertices: the start (top vertex
    0 and the bottom vertex nearest its closest point) and the middle (the top
    vertex nearest half the top length and the bottom vertex nearest its image).
    """

    bot, top = st["bottom"], st["top"]
    i0, x, y, La, Lb = ruling_map(v[bot], v[top])
    bot = bot[i0:] + bot[:i0]
    n, m = len(bot), len(top)
    xb = arc_params(np.vstack((v[bot], v[bot[:1]])))
    yt = arc_params(np.vstack((v[top], v[top[:1]])))
    jm = int(np.argmin(np.abs(yt[1:m] - 0.5 * Lb))) + 1
    im = int(np.argmin(np.abs(xb[1:n] - np.interp(yt[jm], y, x)))) + 1
    x, y = force_point(x, y, xb[im], yt[jm])
    halves = []
    for (i_a, i_b), (j_a, j_b) in (((0, im), (0, jm)), ((im, n), (jm, m))):
        bv = [bot[i % n] for i in range(i_a, i_b + 1)]
        tv = [top[j % m] for j in range(j_a, j_b + 1)]
        bp, tp = v[bv], v[tv]
        ba, ta = arc_params(bp), arc_params(tp)
        sel = (x >= xb[i_a] - 1e-12) & (x <= xb[i_b] + 1e-12)
        psx = (x[sel] - xb[i_a]) / (xb[i_b] - xb[i_a])
        psy = (y[sel] - yt[j_a]) / (yt[j_b] - yt[j_a])
        psx[0], psy[0], psx[-1], psy[-1] = 0.0, 0.0, 1.0, 1.0
        if np.any(np.diff(psx) <= 0) or np.any(np.diff(psy) <= 0):
            raise ValueError("ruling map not strictly increasing")
        halves.append(face_data(bv, tv, v, psx, psy, "new"))
    return halves


def face_data(bv, tv, v, psx, psy, ruling):
    """Rows, knots and parameters of one ruled face between chains bv (v = 0) and tv (v = 1).

    psx, psy: normalized breakpoints of the strictly increasing map from the
    bottom to the top chain. `ruling` says whether the two end rulings are new
    straight edges ("new") or edges of the body ("mesh").
    """

    bp, tp = v[bv], v[tv]
    ba, ta = arc_params(bp), arc_params(tp)
    xbn, ytn = ba / ba[-1], ta / ta[-1]
    knots = merge_knots(np.concatenate((xbn, np.interp(ytn, psy, psx), psx)))
    rows = (interp_polyline(xbn, bp, knots), interp_polyline(ytn, tp, np.interp(knots, psx, psy)))
    return {"bv": bv, "tv": tv, "ba": ba, "ta": ta, "xb": xbn, "yt": ytn,
            "psx": psx, "psy": psy, "knots": knots, "rows": rows, "ruling": ruling}


def open_ruling_map(bp, tp):
    """Normalized monotone map between two open chains whose ends are paired (rulings)."""

    from shapely import line_locate_point, points
    from shapely.geometry import LineString

    xb, yt = arc_params(bp), arc_params(tp)
    La, Lb = xb[-1], yt[-1]
    lb, lt = LineString(bp[:, :2]), LineString(tp[:, :2])
    sx = np.asarray(line_locate_point(lb, points(tp[1:-1, :2])), dtype=float) * La / max(lb.length, 1e-30)
    sy = np.asarray(line_locate_point(lt, points(bp[1:-1, :2])), dtype=float) * Lb / max(lt.length, 1e-30)
    cx = np.concatenate((xb[1:-1], sx))
    cy = np.concatenate((sy, yt[1:-1]))
    ok = (cx > 1e-9) & (cx < La - 1e-9) & (cy > 1e-9) & (cy < Lb - 1e-9)
    cx, cy = cx[ok], cy[ok]
    o = np.lexsort((-cy, cx))
    cx, cy = cx[o], cy[o]
    keep = lis_strict(list(cy))
    x, y = separate(np.concatenate(([0.0], cx[keep], [La])), np.concatenate(([0.0], cy[keep], [Lb])))
    return x / La, y / Lb


def segments_of(tris, gid, f, v, a, b, tw, comp):
    """Ruled faces inside a wall group that is not an annulus.

    Such a group is a ring's wall joined, inside the band, by the wall of
    another ring: two rings below merging into one above, or a small hole that
    v2 subtracted as a prism under a leaning wall. A triangle is regular when
    its three vertices lie on the group's boundary loops, two of them
    consecutive on one loop and the third on a loop of the other level.
    Regular triangles of the same pair of loops, joined through their cross
    edges, form paths and cycles. A path whose two chains hold at least two
    vertices becomes one ruled face bounded by the body's own rulings ("mesh");
    a cycle is a full annulus between two loops and becomes two faces split on
    two of its cross edges ("new" rulings). Returns (faces, triangles covered),
    faces as (triangles, face data).
    """

    z = v[:, 2]
    hes = (tris[:, None] * 3 + np.arange(3)).ravel()
    bnd = hes[comp[tw[hes] // 3] != gid]
    loops = boundary_loops(bnd, a, tw, comp, gid)
    if not loops:
        return [], set()
    zl = [float(z[lp[0]]) if np.ptp(z[lp]) <= ZTOL else None for lp in loops]
    lv = sorted({x for x in zl if x is not None})
    if len(lv) != 2:
        return [], set()
    member, dup = {}, set()
    for li, lp in enumerate(loops):
        if zl[li] is None:
            continue
        for i, x in enumerate(lp):
            if x in member or x in dup:
                dup.add(x)
                member.pop(x, None)
            else:
                member[x] = (li, i)
    level = {li: (0 if zl[li] == lv[0] else 1) for li in range(len(loops)) if zl[li] is not None}

    regular = {}
    for t in tris:
        t = int(t)
        m = [member.get(int(x)) for x in f[t]]
        if any(x is None for x in m):
            continue
        lvl = [level[li] for li, _ in m]
        if sorted(lvl) not in ([0, 0, 1], [0, 1, 1]):
            continue
        two = [k for k in range(3) if lvl.count(lvl[k]) == 2]
        one = next(k for k in range(3) if k not in two)
        (l1, i1), (l2, i2) = m[two[0]], m[two[1]]
        n1 = len(loops[l1])
        if l1 != l2 or (i2 - i1) % n1 not in (1, n1 - 1):
            continue
        key = (l1, m[one][0]) if lvl[two[0]] == 0 else (m[one][0], l1)
        cross = [h for h in range(3 * t, 3 * t + 3) if level[member[int(a[h])][0]] != level[member[int(b[h])][0]]]
        if len(cross) == 2:
            regular[t] = (key, cross)
    nbr = {t: [int(tw[h]) // 3 for h in cr if int(tw[h]) // 3 in regular and regular[int(tw[h]) // 3][0] == k]
           for t, (k, cr) in regular.items()}

    def shared(t1, t2):
        return next(h for h in regular[t1][1] if int(tw[h]) // 3 == t2)

    def ends_of(h):
        p, q = int(a[h]), int(b[h])
        return (p, q) if level[member[p][0]] == 0 else (q, p)

    def chain(p, q, li, members):
        lp, n = loops[li], len(loops[li])
        i, j = member[p][1], member[q][1]
        fw = [lp[(i + k) % n] for k in range((j - i) % n + 1)]
        bw = [lp[(i - k) % n] for k in range((i - j) % n + 1)]
        for c in (fw, bw):
            if set(c) == members:
                return c
        return None

    def face_of(path, h0, h1, ruling):
        lb, lt = regular[path[0]][0]
        (p0, q0), (p1, q1) = ends_of(h0), ends_of(h1)
        bvs = {int(x) for t in path for x in f[t] if member[int(x)][0] == lb}
        tvs = {int(x) for t in path for x in f[t] if member[int(x)][0] == lt}
        if len(bvs) < 2 or len(tvs) < 2:
            return None
        bv, tv = chain(p0, p1, lb, bvs), chain(q0, q1, lt, tvs)
        if bv is None or tv is None or len(path) != len(bv) + len(tv) - 2:
            return None
        try:
            psx, psy = open_ruling_map(v[bv], v[tv])
        except ValueError:
            return None
        return face_data(bv, tv, v, psx, psy, ruling)

    seen, faces, covered = set(), [], set()
    for t0 in regular:
        if t0 in seen:
            continue
        prev, cur, cycle = None, t0, False
        while True:                                   # walk to one end of the path, or around a cycle
            nx = [x for x in nbr[cur] if x != prev]
            if not nx:
                break
            if nx[0] == t0:
                cycle = True
                break
            prev, cur = cur, nx[0]
        start = t0 if cycle else cur
        path, prev, cur = [start], None, start
        while True:
            nx = [x for x in nbr[cur] if x != prev and x != start]
            if not nx:
                break
            prev, cur = cur, nx[0]
            path.append(cur)
        seen.update(path)
        if cycle:
            K = len(path)
            built = []
            for k in (K // 2, K // 3, (2 * K) // 3):
                if not 1 <= k < K:
                    continue
                h_start = shared(path[-1], path[0])
                h_mid = shared(path[k - 1], path[k])
                fa = face_of(path[:k], h_start, h_mid, "new")
                fb = face_of(path[k:], h_mid, h_start, "new")
                if fa is not None and fb is not None:
                    built = [(path[:k], fa), (path[k:], fb)]
                    break
            for part, fd in built:
                faces.append((part, fd))
                covered.update(part)
            continue
        if len(path) == 1:
            h0, h1 = regular[path[0]][1]
        else:
            h0 = next(h for h in regular[path[0]][1] if int(tw[h]) // 3 != path[1])
            h1 = next(h for h in regular[path[-1]][1] if int(tw[h]) // 3 != path[-2])
        fd = face_of(path, h0, h1, "mesh")
        if fd is not None:
            faces.append((path, fd))
            covered.update(path)
    return faces, covered


def coplanar_groups(ts, f, v, tw, label_ok):
    """Connected sets of the triangles ts that share an edge and lie in one plane (within 1e-9 mm)."""

    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    ts = np.asarray(sorted(ts), dtype=np.int64)
    pos = -np.ones(len(f), dtype=np.int64)
    pos[ts] = np.arange(len(ts))
    p0 = v[f[ts, 0]]
    n = np.cross(v[f[ts, 1]] - p0, v[f[ts, 2]] - p0)
    n /= np.linalg.norm(n, axis=1)[:, None]
    rows, cols = [], []
    for i, t in enumerate(ts):
        for h in range(3 * t, 3 * t + 3):
            o = int(tw[h]) // 3
            j = pos[o]
            if j <= i or not label_ok(t, o):
                continue
            if n[i] @ n[j] < 1.0 - 1e-12:
                continue
            if np.max(np.abs((v[f[o]] - p0[i]) @ n[i])) > 1e-9:
                continue
            rows.append(i)
            cols.append(j)
    g = coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(ts), len(ts)))
    _, comp = connected_components(g, directed=False)
    return ts, comp, n


# ---------------------------------------------------------------- OCC construction

class Builder:
    def __init__(self):
        from OCP.BRep import BRep_Builder

        self.bb = BRep_Builder()
        self.vertices = {}

    def vertex(self, i, p):
        from OCP.TopoDS import TopoDS_Vertex
        from OCP.gp import gp_Pnt

        if i not in self.vertices:
            vx = TopoDS_Vertex()
            self.bb.MakeVertex(vx, gp_Pnt(*map(float, p)), TOL)
            self.vertices[i] = vx
        return self.vertices[i]

    def edge(self, ids, pts):
        """Degree-1 B-spline edge through pts, parametrized by chord length."""

        from OCP.Geom import Geom_BSplineCurve
        from OCP.TColgp import TColgp_Array1OfPnt
        from OCP.TColStd import TColStd_Array1OfInteger, TColStd_Array1OfReal
        from OCP.TopAbs import TopAbs_FORWARD, TopAbs_REVERSED
        from OCP.TopoDS import TopoDS_Edge
        from OCP.gp import gp_Pnt

        t = arc_params(pts)
        n = len(pts)
        poles = TColgp_Array1OfPnt(1, n)
        knots = TColStd_Array1OfReal(1, n)
        mults = TColStd_Array1OfInteger(1, n)
        for k in range(n):
            poles.SetValue(k + 1, gp_Pnt(*map(float, pts[k])))
            knots.SetValue(k + 1, float(t[k]))
            mults.SetValue(k + 1, 2 if k in (0, n - 1) else 1)
        curve = Geom_BSplineCurve(poles, knots, mults, 1)
        e = TopoDS_Edge()
        self.bb.MakeEdge(e, curve, TOL)
        self.bb.Add(e, self.vertices[ids[0]].Oriented(TopAbs_FORWARD))
        self.bb.Add(e, self.vertices[ids[-1]].Oriented(TopAbs_REVERSED))
        self.bb.Range(e, 0.0, float(t[-1]), True)
        return e, t

    def pcurve(self, e, face, tt, uv):
        from OCP.Geom2d import Geom2d_BSplineCurve
        from OCP.TColgp import TColgp_Array1OfPnt2d
        from OCP.TColStd import TColStd_Array1OfInteger, TColStd_Array1OfReal
        from OCP.gp import gp_Pnt2d

        tt = np.asarray(tt, dtype=float)
        uv = np.asarray(uv, dtype=float)
        keep = np.ones(len(tt), dtype=bool)
        last = tt[0]
        for k in range(1, len(tt) - 1):            # knots closer than SEG_EPS are one knot
            if tt[k] - last <= SEG_EPS or tt[-1] - tt[k] <= SEG_EPS:
                keep[k] = False
            else:
                last = tt[k]
        tt, uv = tt[keep], uv[keep]
        n = len(tt)
        poles = TColgp_Array1OfPnt2d(1, n)
        knots = TColStd_Array1OfReal(1, n)
        mults = TColStd_Array1OfInteger(1, n)
        for k in range(n):
            poles.SetValue(k + 1, gp_Pnt2d(float(uv[k][0]), float(uv[k][1])))
            knots.SetValue(k + 1, float(tt[k]))
            mults.SetValue(k + 1, 2 if k in (0, n - 1) else 1)
        self.bb.UpdateEdge(e, Geom2d_BSplineCurve(poles, knots, mults, 1), face, TOL)


def plane_of(origin, normal, xdir):
    from OCP.Geom import Geom_Plane
    from OCP.gp import gp_Ax3, gp_Dir, gp_Pnt

    ax = gp_Ax3(gp_Pnt(*map(float, origin)), gp_Dir(*map(float, normal)), gp_Dir(*map(float, xdir)))
    pl = Geom_Plane(ax)
    o = np.array(origin, dtype=float)
    X = np.array([ax.XDirection().X(), ax.XDirection().Y(), ax.XDirection().Z()])
    Y = np.array([ax.YDirection().X(), ax.YDirection().Y(), ax.YDirection().Z()])
    return pl, lambda p: np.column_stack(((p - o) @ X, (p - o) @ Y))


def ruled_surface(rows, knots):
    from OCP.Geom import Geom_BSplineSurface
    from OCP.TColgp import TColgp_Array2OfPnt
    from OCP.TColStd import TColStd_Array1OfInteger, TColStd_Array1OfReal
    from OCP.gp import gp_Pnt

    n = len(knots)
    poles = TColgp_Array2OfPnt(1, n, 1, 2)
    uk = TColStd_Array1OfReal(1, n)
    um = TColStd_Array1OfInteger(1, n)
    for k in range(n):
        poles.SetValue(k + 1, 1, gp_Pnt(*map(float, rows[0][k])))
        poles.SetValue(k + 1, 2, gp_Pnt(*map(float, rows[1][k])))
        uk.SetValue(k + 1, float(knots[k]))
        um.SetValue(k + 1, 2 if k in (0, n - 1) else 1)
    vk = TColStd_Array1OfReal(1, 2)
    vm = TColStd_Array1OfInteger(1, 2)
    vk.SetValue(1, 0.0)
    vk.SetValue(2, 1.0)
    vm.SetValue(1, 2)
    vm.SetValue(2, 2)
    return Geom_BSplineSurface(poles, uk, vk, um, vm, 1, 1)


# ---------------------------------------------------------------- the body

def build(v2_npz, out_dir, stats_only=False, band_dir=None):
    from OCP.BRep import BRep_Tool
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BRepGProp import BRepGProp
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.BinTools import BinTools
    from OCP.GProp import GProp_GProps
    from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE, TopAbs_REVERSED, TopAbs_SHELL, TopAbs_SOLID
    from OCP.TopExp import TopExp, TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopTools import TopTools_IndexedDataMapOfShapeListOfShape
    from OCP.TopoDS import TopoDS, TopoDS_Face, TopoDS_Shell, TopoDS_Solid, TopoDS_Wire

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    d = np.load(v2_npz)
    v, f = d["v"].astype(np.float64), d["f"].astype(np.int64)
    n_in = (len(v), len(f))
    levels = section_levels(v, f, band_dir)
    v, f, n_cut = slice_walls(v, f, levels)
    print("sliced", len(levels), "levels", n_cut, "triangles cut", len(f), "triangles", flush=True)
    a, b = half_edges(f)
    comp, horiz, up, tw, tri_n = group_triangles(v, f, levels)
    tri_area = 0.5 * np.linalg.norm(tri_n, axis=1)

    # ---- classify groups; wall groups that are not annuli fall back to single triangles
    order = np.argsort(comp, kind="stable")
    bounds = np.flatnonzero(np.diff(np.concatenate(([-1], comp[order], [comp.max() + 1]))))
    label = np.empty(len(f), dtype=np.int64)
    kinds, strips, reasons = [], {}, {}
    n_segments = 0
    fallback = []
    for s, e in zip(bounds[:-1], bounds[1:]):
        tris = order[s:e]
        g = int(comp[tris[0]])
        if horiz[tris[0]]:
            label[tris] = len(kinds)
            kinds.append("cap")
            continue
        st, why = strip_of(tris, g, f, v, a, b, tw, comp)
        if st is not None:
            try:
                st["halves"] = strip_halves(st, v)
            except ValueError as exc:
                st, why = None, str(exc)
        if st is None:
            reasons[why] = reasons.get(why, 0) + 1
            segs, covered = segments_of(tris, g, f, v, a, b, tw, comp)
            for path, fd in segs:
                label[path] = len(kinds)
                strips[len(kinds)] = {"halves": [fd]}
                kinds.append("segment")
            n_segments += len(segs)
            fallback += [int(t) for t in tris if int(t) not in covered]
            continue
        label[tris] = len(kinds)
        strips[len(kinds)] = st
        kinds.append("strip")
    # leftover wall triangles: exactly coplanar neighbours become one planar face
    n_planar = 0
    if fallback:
        ts, cc, _ = coplanar_groups(fallback, f, v, tw, lambda t, o: True)
        o = np.argsort(cc, kind="stable")
        cb = np.flatnonzero(np.diff(np.concatenate(([-1], cc[o], [cc.max() + 1]))))
        for s_, e_ in zip(cb[:-1], cb[1:]):
            members = ts[o[s_:e_]]
            label[members] = len(kinds)
            kinds.append("planar" if len(members) > 1 else "triangle")
            n_planar += len(members) > 1
    t_group = time.time() - t0
    print('t_group', round(time.time() - t0, 1), flush=True)
    tri_kind = np.array([kinds[x] for x in label])
    print("groups", json.dumps({"caps": kinds.count("cap"), "strips": kinds.count("strip"), "segments": n_segments,
                                "planar_polygons": n_planar,
                                "fallback_triangles": kinds.count("triangle"), "why_not_a_strip": reasons,
                                "area_share": {k: round(float(tri_area[tri_kind == k].sum() / tri_area.sum()), 4)
                                               for k in ("cap", "strip", "segment", "planar", "triangle")}}),
          flush=True)
    if stats_only:
        return None
    degenerate = [int(t) for t in np.flatnonzero(tri_area < 1e-12) if kinds[label[t]] == "triangle"]
    if degenerate:
        raise ValueError(f"{len(degenerate)} fallback triangles have no area")

    # ---- junctions: where the pair of groups along the boundary changes, plus strip rulings
    tlab = label[np.arange(len(a)) // 3]
    olab = label[tw // 3]
    feat = np.flatnonzero((tlab != olab) & (a < b))          # one half-edge per feature edge
    pair = np.stack((np.minimum(tlab[feat], olab[feat]), np.maximum(tlab[feat], olab[feat])), 1)
    inc = {}
    for k, h in enumerate(feat):
        for x in (int(a[h]), int(b[h])):
            inc.setdefault(x, []).append(k)
    junction = set()
    for x, ks in inc.items():
        if len(ks) != 2 or tuple(pair[ks[0]]) != tuple(pair[ks[1]]):
            junction.add(x)
    rulings = []                     # (strip label, half index at whose u=0 it lies, bottom vertex, top vertex)
    for g, st in strips.items():
        for hi, hf in enumerate(st["halves"]):
            for x in (hf["bv"][0], hf["tv"][0], hf["bv"][-1], hf["tv"][-1]):
                junction.add(x)
            if hf["ruling"] == "new":
                rulings.append((g, hi, hf["bv"][0], hf["tv"][0]))

    # ---- chains between junctions
    nbr = {}
    for k, h in enumerate(feat):
        p, q = int(a[h]), int(b[h])
        nbr.setdefault(p, []).append((q, k))
        nbr.setdefault(q, []).append((p, k))
    used = np.zeros(len(feat), dtype=bool)
    chains = []

    def walk(start, k0):
        ids, k, x = [start], k0, start
        while True:
            used[k] = True
            h = feat[k]
            y = int(b[h]) if int(a[h]) == x else int(a[h])
            ids.append(y)
            if y in junction:
                return ids
            nxt = [kk for _, kk in nbr[y] if not used[kk] and tuple(pair[kk]) == tuple(pair[k])]
            if not nxt:
                return ids
            k, x = nxt[0], y

    for x in list(junction):
        for _, k in nbr.get(x, []):
            if not used[k]:
                chains.append(walk(x, k))
    for k in range(len(feat)):
        if not used[k]:                       # closed loop without a junction
            x = int(a[feat[k]])
            junction.add(x)
            chains.append(walk(x, k))
    # a closed chain (both ends on one junction) is cut at its middle vertex
    split = []
    for c in chains:
        if c[0] == c[-1]:
            m = len(c) // 2
            junction.add(c[m])
            split += [c[:m + 1], c[m:]]
        else:
            split.append(c)
    chains = split
    for c in chains:
        if len(c) < 2:
            raise ValueError("empty chain")

    # ---- OCC vertices and edges
    B = Builder()
    for x in junction:
        B.vertex(x, v[x])
    edges, ekey = [], {}
    for ci, c in enumerate(chains):
        e, t = B.edge(c, v[c])
        edges.append((e, t, c))
        ekey[(c[0], c[1])] = (ci, False)
        ekey[(c[-1], c[-2])] = (ci, True)
    redges = {}
    for g, hi, p, q in rulings:
        if (p, q) not in redges:
            e, t = B.edge([p, q], v[[p, q]])
            redges[(p, q)] = (len(edges), t)
            edges.append((e, t, [p, q]))

    def chain_run(ids):
        """Edges covering the vertex path ids (from one junction to another), in order."""

        outl, k = [], 0
        while k < len(ids) - 1:
            ci, rev = ekey[(ids[k], ids[k + 1])]
            c = chains[ci]
            n = len(c)
            outl.append((ci, rev, k))
            k += n - 1
        if k != len(ids) - 1:
            raise ValueError("chain run overshoots")
        return outl

    def ruling_edge(hf, p, q):
        """Edge index of the ruling p (bottom) - q (top) and whether it is stored top to bottom."""

        if hf["ruling"] == "new":
            return redges[(p, q)][0], False
        ci, rev = ekey[(p, q)]
        if len(chains[ci]) != 2:
            raise ValueError("a segment's end ruling is not one edge of the body")
        return ci, rev

    faces, face_kind, face_label = [], [], []
    group_tris = {}
    for t in range(len(f)):
        group_tris.setdefault(int(label[t]), []).append(t)

    def add_wire(face, runs):
        from OCP.TopoDS import TopoDS_Wire

        w = TopoDS_Wire()
        B.bb.MakeWire(w)
        for ei, rev in runs:
            e = edges[ei][0]
            B.bb.Add(w, e.Oriented(TopAbs_REVERSED) if rev else e)
        B.bb.Add(face, w)

    def planar_face(lbl, loops, normal, origin, xdir):
        pl, to_uv = plane_of(origin, normal, xdir)
        face = TopoDS_Face()
        B.bb.MakeFace(face, pl, TOL)
        pc = []
        for lp in loops:
            ids = lp + [lp[0]]
            # rotate so the loop starts on a junction
            j0 = next(i for i, x in enumerate(lp) if x in junction)
            ids = lp[j0:] + lp[:j0] + [lp[j0]]
            runs = chain_run(ids)
            add_wire(face, [(ci, rev) for ci, rev, _ in runs])
            pc += [ci for ci, _, _ in runs]
        for ci in pc:
            e, t, c = edges[ci]
            B.pcurve(e, face, t, to_uv(v[c]))
        faces.append(face)
        face_edges.append(pc)
        face_label.append(lbl)
        return face

    n_planar_loops = 0
    n_reversed = 0
    face_edges = []
    for lbl, kind in enumerate(kinds):
        tris = np.array(group_tris[lbl])
        if kind == "cap":
            hes = (tris[:, None] * 3 + np.arange(3)).ravel()
            bnd = hes[label[tw[hes] // 3] != lbl]
            loops = boundary_loops(bnd, a, tw, label, lbl)
            if loops is None:
                raise ValueError(f"cap {lbl}: boundary vertex with two exits")
            zc = float(np.mean(v[f[tris], 2]))
            nrm = (0.0, 0.0, 1.0 if up[tris[0]] else -1.0)
            planar_face(lbl, loops, nrm, (0.0, 0.0, zc), (1.0, 0.0, 0.0))
            face_kind.append("cap")
            n_planar_loops += len(loops)
        elif kind == "planar":
            hes = (tris[:, None] * 3 + np.arange(3)).ravel()
            bnd = hes[label[tw[hes] // 3] != lbl]
            loops = boundary_loops(bnd, a, tw, label, lbl)
            if loops is None:
                raise ValueError(f"planar group {lbl}: boundary does not close")
            t = int(tris[0])
            p0, p1 = v[f[t, 0]], v[f[t, 1]]
            nrm = tri_n[t] / np.linalg.norm(tri_n[t])
            planar_face(lbl, loops, nrm, p0, (p1 - p0) / np.linalg.norm(p1 - p0))
            face_kind.append("planar")
            n_planar_loops += len(loops)
        elif kind == "triangle":
            t = int(tris[0])
            p0, p1 = v[f[t, 0]], v[f[t, 1]]
            nrm = tri_n[t] / np.linalg.norm(tri_n[t])
            xd = (p1 - p0) / np.linalg.norm(p1 - p0)
            planar_face(lbl, [[int(x) for x in f[t]]], nrm, p0, xd)
            face_kind.append("triangle")
        else:
            st = strips[lbl]
            hes = (tris[:, None] * 3 + np.arange(3)).ravel()
            bhe = {(int(a[h]), int(b[h])): int(h // 3) for h in hes}
            for hi, hf in enumerate(st["halves"]):
                surf = ruled_surface(hf["rows"], hf["knots"])
                face = TopoDS_Face()
                B.bb.MakeFace(face, surf, TOL)
                bv, tv = hf["bv"], hf["tv"]
                bruns = chain_run(bv)
                truns = chain_run(tv)
                r0, r0rev = ruling_edge(hf, bv[0], tv[0])
                r1, r1rev = ruling_edge(hf, bv[-1], tv[-1])
                add_wire(face, [(ci, rev) for ci, rev, _ in bruns] + [(r1, r1rev)]
                         + [(ci, not rev) for ci, rev, _ in truns[::-1]] + [(r0, not r0rev)])
                La, Lb = hf["ba"][-1], hf["ta"][-1]
                for ci, rev, k in bruns:
                    e, t, c = edges[ci]
                    u0 = hf["ba"][k] / La
                    u1 = hf["ba"][k + len(c) - 1] / La
                    if rev:
                        u0, u1 = u1, u0
                    B.pcurve(e, face, [t[0], t[-1]], [(u0, 0.0), (u1, 0.0)])
                for ci, rev, k in truns:
                    e, t, c = edges[ci]
                    s0 = hf["ta"][k] / Lb
                    s1 = hf["ta"][k + len(c) - 1] / Lb
                    sk = np.interp(hf["knots"], hf["psx"], hf["psy"])
                    inner = sk[(sk > s0 + KNOT_EPS) & (sk < s1 - KNOT_EPS)]
                    s = np.unique(np.concatenate((hf["yt"][k:k + len(c)], inner)))
                    tt = (s - s0) * Lb if not rev else (s1 - s) * Lb
                    o = np.argsort(tt)
                    tt, s = tt[o], s[o]
                    tt[0], tt[-1] = t[0], t[-1]
                    u = np.interp(s, hf["psy"], hf["psx"])
                    B.pcurve(e, face, tt, np.column_stack((u, np.ones_like(u))))
                for ei, rrev, u in ((r0, r0rev, 0.0), (r1, r1rev, 1.0)):
                    e, t, _ = edges[ei]
                    B.pcurve(e, face, [t[0], t[-1]], [(u, 1.0), (u, 0.0)] if rrev else [(u, 0.0), (u, 1.0)])
                # natural normal against the outward winding of v2's triangle on one bottom segment
                from OCP.gp import gp_Pnt, gp_Vec

                P, du, dv = gp_Pnt(), gp_Vec(), gp_Vec()
                k = max(1, len(hf["xb"]) // 2)
                surf.D1(0.5 * (hf["xb"][k - 1] + hf["xb"][k]), 0.5, P, du, dv)
                nv = du.Crossed(dv)
                tseg = bhe.get((bv[k - 1], bv[k]), bhe.get((bv[k], bv[k - 1])))
                if float(np.array([nv.X(), nv.Y(), nv.Z()]) @ tri_n[tseg]) < 0:
                    face = TopoDS.Face_s(face.Oriented(TopAbs_REVERSED))
                    n_reversed += 1
                faces.append(face)
                face_edges.append([ci for ci, _, _ in bruns + truns] + [r0, r1])
                face_label.append(lbl)
                face_kind.append("strip" if kind == "strip" else "segment")
    for e, t, _ in edges:
        B.bb.Range(e, 0.0, float(t[-1]), False)
        B.bb.SameParameter(e, True)
        B.bb.SameRange(e, True)
    t_faces = time.time() - t0 - t_group
    print('t_faces', round(time.time() - t0, 1), flush=True)

    # ---- shells: connected components of faces through shared edges
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    edge_faces = {}
    for fi, el in enumerate(face_edges):
        for ei in el:
            edge_faces.setdefault(ei, []).append(fi)
    uses = np.array([len(x) for x in edge_faces.values()])
    rows_, cols_ = [], []
    for fl in edge_faces.values():
        for x in fl[1:]:
            rows_.append(fl[0])
            cols_.append(x)
    ncomp, fcomp = connected_components(coo_matrix((np.ones(len(rows_)), (rows_, cols_)),
                                                   shape=(len(faces), len(faces))), directed=False)
    # faces enter their shells in face order, shells enter the solid outer first: a TopExp_Explorer
    # over the solid then visits the faces in the order kept in `ex_order`
    shell_faces = [np.flatnonzero(fcomp == c) for c in range(ncomp)]
    vols = []
    for c in range(ncomp):
        sh = TopoDS_Shell()
        B.bb.MakeShell(sh)
        for fi in shell_faces[c]:
            B.bb.Add(sh, faces[fi])
        so = TopoDS_Solid()
        B.bb.MakeSolid(so)
        B.bb.Add(so, sh)
        pr = GProp_GProps()
        BRepGProp.VolumeProperties_s(so, pr)
        vols.append(pr.Mass())
    outer = int(np.argmax(vols))
    shell_order = [outer] + [c for c in range(ncomp) if c != outer]
    solid = TopoDS_Solid()
    B.bb.MakeSolid(solid)
    for c in shell_order:
        sh = TopoDS_Shell()
        B.bb.MakeShell(sh)
        for fi in shell_faces[c]:
            B.bb.Add(sh, faces[fi])
        sh.Closed(True)
        B.bb.Add(solid, sh)
    ex_order = np.concatenate([shell_faces[c] for c in shell_order])
    t_shell = time.time() - t0 - t_group - t_faces
    print('t_shell', round(time.time() - t0, 1), flush=True)
    BinTools.Write_s(solid, str(out / "brep-body.bin"))

    # ---- face table (private), in explorer order: kind, share of v2 area
    lab_area = np.bincount(label, weights=tri_area, minlength=len(kinds))
    fl = np.array(face_label)[ex_order]
    v2_area = np.array([lab_area[x] / (2 if kinds[x] == "strip" else 1) for x in fl])
    kinds_arr = np.array(face_kind)[ex_order]
    np.save(out / "brep-body-face-kinds.npy", np.array([KIND_CODE[k] for k in kinds_arr], dtype=np.int8))
    np.save(out / "brep-body-face-v2-area.npy", v2_area)
    surf_poles = sum(2 * len(hf["knots"]) for st in strips.values() for hf in st["halves"])
    summary = {
        "schema": "935-cad-twin-brep-build/1",
        "started_utc": started,
        "script_sha256": sha256_file(Path(__file__)),
        "input": {"file": Path(v2_npz).name, "sha256": sha256_file(Path(v2_npz)),
                  "triangles": int(n_in[1]), "vertices": int(n_in[0])},
        "slicing": {"section_levels": int(len(levels)),
                    "levels_from": "ends of the band files" if band_dir else f"heights with {MIN_LEVEL_VERTICES} vertices or more",
                    "band_files": len(list(Path(band_dir).glob("band-*.npz"))) if band_dir else None,
                    "triangles_cut": n_cut, "triangles_after": int(len(f)), "vertices_after": int(len(v))},
        "groups": {"caps": kinds.count("cap"), "strips": kinds.count("strip"), "segments": n_segments,
                   "planar_polygons": n_planar,
                   "wall_triangles_not_in_a_strip": kinds.count("triangle"),
                   "why_not_a_strip": reasons},
        "faces": {"total": len(faces), "planar_caps": int((kinds_arr == "cap").sum()),
                  "ruled_strip_halves": int((kinds_arr == "strip").sum()),
                  "ruled_segments": int((kinds_arr == "segment").sum()),
                  "planar_polygons": int((kinds_arr == "planar").sum()),
                  "planar_triangles": int((kinds_arr == "triangle").sum()),
                  "cap_loops": n_planar_loops},
        "v2_area_share_by_face_kind": {k: round(float(v2_area[kinds_arr == k].sum() / v2_area.sum()), 5)
                                       for k in KIND_CODE},
        "edges": len(edges), "vertices": len(B.vertices), "strip_surface_poles": int(surf_poles),
        "shells": len(shell_order), "inner_shells": len(shell_order) - 1, "strip_faces_reversed": n_reversed,
        "construction_edges_not_used_by_two_faces": int((uses != 2).sum()),
        "brep_bin": {"bytes": (out / "brep-body.bin").stat().st_size, "sha256": sha256_file(out / "brep-body.bin")},
        "seconds": {"groups": round(t_group, 1), "faces": round(t_faces, 1), "shells": round(t_shell, 1)},
    }
    write_json(out / "brep-body-build.json", summary)
    print(json.dumps(summary, indent=1))
    return summary


KIND_CODE = {"cap": 0, "strip": 1, "triangle": 2, "segment": 3, "planar": 4}


def read_shape(out):
    from OCP.BinTools import BinTools
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS, TopoDS_Shape

    shape = TopoDS_Shape()
    BinTools.Read_s(shape, str(Path(out) / "brep-body.bin"))
    faces = []
    ex = TopExp_Explorer(shape, TopAbs_FACE)
    while ex.More():
        faces.append(TopoDS.Face_s(ex.Current()))
        ex.Next()
    return shape, faces


def update_summary(out, key, value):
    p = Path(out) / "brep-body-build.json"
    s = json.loads(p.read_text())
    s[key] = value
    write_json(p, s)


def check(out_dir):
    """BRepCheck of the whole solid, volume, free edges, counts; in a process of its own."""

    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE, TopAbs_SHELL, TopAbs_SOLID, TopAbs_VERTEX, TopAbs_WIRE
    from OCP.TopExp import TopExp, TopExp_Explorer
    from OCP.TopTools import TopTools_IndexedDataMapOfShapeListOfShape

    t0 = time.time()
    solid, faces = read_shape(out_dir)
    kinds = np.load(Path(out_dir) / "brep-body-face-kinds.npy")
    if len(kinds) != len(faces):
        raise ValueError("face table does not match the shape")
    ana = BRepCheck_Analyzer(solid, True)
    valid = bool(ana.IsValid())
    t_check = time.time() - t0

    def count(kind):
        ex, n = TopExp_Explorer(solid, kind), 0
        while ex.More():
            n += 1
            ex.Next()
        return n

    problems = {}
    if not valid:
        names = {v_: k_ for k_, v_ in KIND_CODE.items()}
        listed = []
        for kind, name in ((TopAbs_VERTEX, "vertex"), (TopAbs_EDGE, "edge"), (TopAbs_WIRE, "wire"),
                           (TopAbs_FACE, "face"), (TopAbs_SHELL, "shell"), (TopAbs_SOLID, "solid")):
            ex = TopExp_Explorer(solid, kind)
            fi = 0
            while ex.More():
                res = ana.Result(ex.Current())
                if res is not None:
                    for st_ in res.Status():
                        sname = str(st_).split(".")[-1]
                        if sname != "BRepCheck_NoError":
                            problems[f"{name}:{sname}"] = problems.get(f"{name}:{sname}", 0) + 1
                            if kind == TopAbs_FACE and len(listed) < 50:
                                listed.append([fi, names[int(kinds[fi])], sname])
                ex.Next()
                fi += 1
        problems["faces_listed"] = listed
    del ana
    pr = GProp_GProps()
    # adaptive integration: the default Gauss rule read 1% low on a ruled synthetic solid
    BRepGProp.VolumeProperties_s(solid, pr, VOLUME_EPS, False)
    efmap = TopTools_IndexedDataMapOfShapeListOfShape()
    TopExp.MapShapesAndAncestors_s(solid, TopAbs_EDGE, TopAbs_FACE, efmap)
    uses = [efmap.FindFromIndex(i).Extent() for i in range(1, efmap.Extent() + 1)]
    rec = {"brepcheck_valid": valid, "brepcheck_problems": problems,
           "solids": count(TopAbs_SOLID), "shells": count(TopAbs_SHELL), "faces": count(TopAbs_FACE),
           "edges_with_one_face": sum(1 for u in uses if u < 2),
           "edges_with_more_than_two_faces": sum(1 for u in uses if u > 2),
           "volume_mm3": round(float(pr.Mass()), 1),
           "volume_integration": f"BRepGProp adaptive, eps {VOLUME_EPS}",
           "seconds": {"brepcheck": round(t_check, 1), "total": round(time.time() - t0, 1)}}
    update_summary(out_dir, "check", rec)
    print(json.dumps(rec, indent=1))
    return rec


def tessellate(out_dir, deflection=DEFLECTION_MM, angular=ANGULAR_RAD):
    """Tessellation for the scorecard: one triangulation per face, wound outward, face index per triangle."""

    from OCP.BRep import BRep_Tool
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.TopAbs import TopAbs_REVERSED
    from OCP.TopLoc import TopLoc_Location

    t0 = time.time()
    out = Path(out_dir)
    solid, faces = read_shape(out)
    kinds = np.load(out / "brep-body-face-kinds.npy")
    BRepMesh_IncrementalMesh(solid, deflection, False, angular, True)
    tri_all, face_of, n_failed = [], [], 0
    for fi, face in enumerate(faces):
        loc = TopLoc_Location()
        pt = BRep_Tool.Triangulation_s(face, loc)
        if pt is None:
            n_failed += 1
            continue
        nodes = np.array([[pt.Node(i).X(), pt.Node(i).Y(), pt.Node(i).Z()] for i in range(1, pt.NbNodes() + 1)])
        tr = np.array([pt.Triangle(i).Get() for i in range(1, pt.NbTriangles() + 1)], dtype=np.int64) - 1
        if face.Orientation() == TopAbs_REVERSED:
            tr = tr[:, ::-1]
        tri_all.append(nodes[tr])
        face_of.append(np.full(len(tr), fi, dtype=np.int32))
    tri_all = np.concatenate(tri_all)
    face_of = np.concatenate(face_of)
    write_stl(out / "brep-body-tess.stl", tri_all)
    np.save(out / "brep-body-tess-faces.npy", face_of)
    area = 0.5 * np.linalg.norm(np.cross(tri_all[:, 1] - tri_all[:, 0], tri_all[:, 2] - tri_all[:, 0]), axis=1)
    f_area = np.bincount(face_of, weights=area, minlength=len(faces))
    names = {v_: k_ for k_, v_ in KIND_CODE.items()}
    rec = {"tool": "BRepMesh_IncrementalMesh", "linear_deflection_mm": deflection,
           "angular_deflection_rad": angular, "relative": False,
           "triangles": int(len(tri_all)), "faces_without_triangulation": n_failed,
           "sha256": sha256_file(out / "brep-body-tess.stl"),
           "area_mm2": round(float(area.sum()), 1),
           "volume_mm3": round(float(np.einsum("ij,ij->i", tri_all[:, 0],
                                               np.cross(tri_all[:, 1], tri_all[:, 2])).sum() / 6.0), 1),
           "seconds": round(time.time() - t0, 1)}
    update_summary(out, "tessellation", rec)
    update_summary(out, "area_share_by_face_kind",
                   {names[c]: round(float(f_area[kinds == c].sum() / f_area.sum()), 5) for c in sorted(names)})
    print(json.dumps(rec, indent=1))
    return rec


def write_stl(path, tri):
    tri = np.asarray(tri, dtype=np.float64)
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    ln = np.linalg.norm(n, axis=1)
    n = n / np.where(ln > 0, ln, 1.0)[:, None]
    rec = np.zeros(len(tri), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"] = n
    rec["v"] = tri
    with open(path, "wb") as fh:
        fh.write(b"935 head B-rep tessellation".ljust(80, b" "))
        fh.write(np.uint32(len(tri)).tobytes())
        fh.write(rec.tobytes())


STEP_FACE = re.compile(r"ADVANCED_FACE\('([^']*)'")
STEP_RGB = re.compile(r"COLOUR_RGB\('[^']*',\s*([-0-9.Ee+]+),\s*([-0-9.Ee+]+),\s*([-0-9.Ee+]+)\)")


def classes_in_step(step, tags):
    """Read the written STEP as text: each ADVANCED_FACE's name, and the colours it defines, against the tags."""

    named = {"observed": 0, "inferred_closure": 0}
    unnamed = other = styled = 0
    rgb = set()
    with open(step, encoding="latin-1") as fh:          # line by line: the STEP of the body is large
        for line in fh:
            styled += line.count("STYLED_ITEM(")
            for name in STEP_FACE.findall(line):
                cls = name.split(":", 1)[0]
                if not name:
                    unnamed += 1
                elif cls in named:
                    named[cls] += 1
                else:
                    other += 1
            rgb.update(tuple(round(float(x), 3) for x in m) for m in STEP_RGB.findall(line))
    want = {tuple(round(c, 3) for c in COLOURS[k]) for k, t in (("observed", 0), ("inferred_closure", 1))
            if (tags == t).any()}
    expected = {"observed": int((tags == 0).sum()), "inferred_closure": int((tags == 1).sum())}
    return {"faces_named": named, "faces_expected": expected, "faces_unnamed": unnamed, "faces_other_name": other,
            "colours_rgb": [list(c) for c in sorted(rgb)], "styled_items": styled,
            "passed": named == expected and unnamed == 0 and other == 0 and want <= rgb}


def export(out_dir, tags_npy):
    """STEP with one name and display colour per face, read back and checked.

    OCCT drops sub-shape names unless write.stepcaf.subshapes.name is set, and
    since 7.5 it reads Quantity_TOC_RGB as linear and writes sRGB; the colours
    of hypotheses.json are given as sRGB so that the file carries them as
    declared. classes_in_step() reads the file back as text to show both.
    """

    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BinTools import BinTools
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.Interface import Interface_Static
    from OCP.Quantity import Quantity_Color, Quantity_TOC_sRGB
    from OCP.STEPCAFControl import STEPCAFControl_Controller, STEPCAFControl_Writer
    from OCP.STEPControl import STEPControl_AsIs, STEPControl_Reader
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDataStd import TDataStd_Name
    from OCP.TDocStd import TDocStd_Document
    from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS_Shape
    from OCP.XCAFDoc import XCAFDoc_ColorSurf, XCAFDoc_DocumentTool

    out = Path(out_dir)
    t0 = time.time()
    shape = TopoDS_Shape()
    BinTools.Read_s(shape, str(out / "brep-body.bin"))
    tags = np.load(tags_npy)
    kinds = np.load(out / "brep-body-face-kinds.npy")
    faces = []
    ex = TopExp_Explorer(shape, TopAbs_FACE)
    while ex.More():
        faces.append(ex.Current())
        ex.Next()
    if len(faces) != len(tags):
        raise ValueError("face count differs from the tags")
    doc = TDocStd_Document(TCollection_ExtendedString("XmlXCAF"))
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    root = st.AddShape(shape, False)
    TDataStd_Name.Set_s(root, TCollection_ExtendedString("935-head-bare-body-brep"))
    names = ("cap", "strip", "triangle", "segment", "planar")
    for i, (fc, tag) in enumerate(zip(faces, tags)):
        cls = "inferred_closure" if tag else "observed"
        lab = st.AddSubShape(root, fc)
        ct.SetColor(lab, Quantity_Color(*COLOURS[cls], Quantity_TOC_sRGB), XCAFDoc_ColorSurf)
        TDataStd_Name.Set_s(lab, TCollection_ExtendedString(f"{cls}:{names[kinds[i]]}:{i}"))
    STEPCAFControl_Controller.Init_s()                  # registers the write.stepcaf.* switches
    switches = {"write.step.schema": "AP214IS", "write.step.unit": "MM", "write.stepcaf.subshapes.name": 1}
    Interface_Static.SetCVal_s("write.step.schema", "AP214IS")
    Interface_Static.SetCVal_s("write.step.unit", "MM")
    if not Interface_Static.SetIVal_s("write.stepcaf.subshapes.name", 1):
        raise RuntimeError("write.stepcaf.subshapes.name is not available")
    w = STEPCAFControl_Writer()
    w.SetColorMode(True)
    w.SetNameMode(True)
    if not w.Transfer(doc, STEPControl_AsIs):
        raise RuntimeError("STEP transfer failed")
    step = out / "brep-body.step"
    if w.Write(str(step)) != IFSelect_RetDone:
        raise RuntimeError("STEP write failed")
    del w, doc, st, ct, root
    t_write = time.time() - t0
    in_step = classes_in_step(step, tags)
    r = STEPControl_Reader()
    if r.ReadFile(str(step)) != IFSelect_RetDone:
        raise RuntimeError("STEP read failed")
    r.TransferRoots()
    back = r.OneShape()
    del r

    def count(s, kind):
        e, n = TopExp_Explorer(s, kind), 0
        while e.More():
            n += 1
            e.Next()
        return n

    rec = {
        "schema": "935-cad-twin-brep-export/1",
        "step": {"file": step.name, "bytes": step.stat().st_size, "sha256": sha256_file(step),
                 "schema": "AP214IS", "unit": "mm", "faces_named_and_coloured": len(faces)},
        "writer_switches": switches,
        "classes": {"observed": int((tags == 0).sum()), "inferred_closure": int((tags == 1).sum())},
        "classes_in_step": in_step,
        "read_back": {"solids": count(back, TopAbs_SOLID), "faces": count(back, TopAbs_FACE),
                      "brepcheck_valid": bool(BRepCheck_Analyzer(back, True).IsValid())},
        "seconds": {"write": round(t_write, 1), "read_and_check": round(time.time() - t0 - t_write, 1)},
    }
    write_json(out / "brep-body-export.json", rec)
    print(json.dumps(rec, indent=1))
    return rec


def main(argv):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("build")
    p.add_argument("v2_npz")
    p.add_argument("out_dir")
    p.add_argument("--stats-only", action="store_true")
    p.add_argument("--bands", default=None, help="loft_stack.py band files of the input body")
    p = sub.add_parser("check")
    p.add_argument("out_dir")
    p = sub.add_parser("tess")
    p.add_argument("out_dir")
    p.add_argument("--deflection", type=float, default=DEFLECTION_MM)
    p.add_argument("--angular", type=float, default=ANGULAR_RAD)
    p = sub.add_parser("export")
    p.add_argument("out_dir")
    p.add_argument("tags")
    a = ap.parse_args(argv)
    if a.cmd == "build":
        build(a.v2_npz, a.out_dir, a.stats_only, a.bands)
    elif a.cmd == "check":
        check(a.out_dir)
    elif a.cmd == "tess":
        tessellate(a.out_dir, a.deflection, a.angular)
    else:
        export(a.out_dir, a.tags)


if __name__ == "__main__":
    main(sys.argv[1:])
