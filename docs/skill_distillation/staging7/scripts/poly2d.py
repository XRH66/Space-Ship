# -*- coding: utf-8 -*-
"""poly2d.py -- 2D polygon and open-polyline primitives (pure Python, no bpy).

Domain-neutral core: plain tuples of floats in and out; nothing knows about
metres, axes, sides or materials.  Closed loops: ``area2``, ``dedupe_poly``,
``chamfer_rect``, ``point_in_polygon``, ``ear_clip``, ``ear_clip_exact``,
``clip_half_2d``, ``clip_z``.  Open polylines: ``clip_z`` (band); the rest of the
open-polyline set (``offset_path`` with a miter, ``seg_dist``, ``clip_path_z``)
lives in ``polyline.py``.

``clip_path_z`` is the important one historically: a clipper that only
extrapolates the first and last segment of a polyline will happily emit points
that are *off* the polyline, and geometry built from them leaves the silhouette
it was supposed to stay inside.  This module asserts the invariant instead of
trusting it.

Two triangulators, on purpose.  ``ear_clip`` reproduces the source routine
**exactly**, including its limitation (strict containment, so a reflex vertex
lying *on* a candidate ear's edge is treated as outside and the ears can
double-cover the region) -- kept so existing meshes rebuild bit-identically.
``ear_clip_exact`` uses a closed containment test plus a no-ear fallback, is
correct on the shapes ``ear_clip`` gets wrong, and is never used implicitly.
Neither handles holes: plates with holes need a tessellator injected (see
``prims.plate_holes``; in Blender, ``mathutils.geometry.tessellate_polygon``).
Run ``python -B poly2d.py --selftest``.
"""
import math
import sys

__all__ = ["area2", "dedupe_poly", "chamfer_rect", "point_in_polygon",
           "ear_clip", "ear_clip_exact", "clip_half_2d", "clip_z"]

EPS = 1e-12


# ---------------------------------------------------------------- closed loops
def area2(lp):
    """Twice the signed area of a 2-D loop (positive = counter-clockwise)."""
    n = len(lp)
    return sum(
        lp[i][0] * lp[(i + 1) % n][1] - lp[(i + 1) % n][0] * lp[i][1]
        for i in range(n)
    )


def dedupe_poly(P, eps=0.002):
    """Drop consecutive points closer than ``eps`` (and a duplicated closing point)."""
    out = []
    for p in P:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > eps:
            out.append((float(p[0]), float(p[1])))
    if len(out) > 2 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= eps:
        out.pop()
    return out


def chamfer_rect(u0, u1, v0, v1, c):
    """Axis-aligned rectangle with 45-degree corner cuts, counter-clockwise;
    ``c`` is clamped to 40% of the short side so opposite cuts cannot meet."""
    c = min(float(c), abs(u1 - u0) * 0.4, abs(v1 - v0) * 0.4)
    if c <= 1e-6:
        return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    return [
        (u0 + c, v0), (u1 - c, v0), (u1, v0 + c), (u1, v1 - c),
        (u1 - c, v1), (u0 + c, v1), (u0, v1 - c), (u0, v0 + c),
    ]


def point_in_polygon(p, poly):
    """Even-odd point-in-polygon test (concave loops included)."""
    x, y = p[0], p[1]
    inside = False
    n = len(poly)
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        if (a[1] > y) != (b[1] > y):
            xin = (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]
            if x < xin:
                inside = not inside
    return inside


def ear_clip(P):
    """Triangulate a simple polygon by ear clipping; returns index triples.

    Faithful reproduction of the source routine, quirks included: the
    containment test is strict (``> EPS``), so a reflex vertex sitting exactly
    on a candidate ear's edge does not block that ear and the region can end up
    double-covered.  ``ear_clip_exact`` is the corrected variant.
    """
    n = len(P)
    if n < 3:
        return []
    a2 = area2(P)
    idx = list(range(n)) if a2 > 0 else list(range(n))[::-1]

    def cross(o, a, b):
        return (
            (P[a][0] - P[o][0]) * (P[b][1] - P[o][1])
            - (P[a][1] - P[o][1]) * (P[b][0] - P[o][0])
        )

    def inside(p, a, b, c):
        return cross(p, a, b) > EPS and cross(p, b, c) > EPS and cross(p, c, a) > EPS

    out = []
    guard = 0
    while len(idx) > 3 and guard < 8000:
        guard += 1
        clipped = False
        for k in range(len(idx)):
            i0 = idx[k - 1]
            i1 = idx[k]
            i2 = idx[(k + 1) % len(idx)]
            if cross(i0, i1, i2) <= EPS:
                continue
            bad = False
            for m in idx:
                if m in (i0, i1, i2):
                    continue
                if inside(m, i0, i1, i2):
                    bad = True
                    break
            if not bad:
                out.append((i0, i1, i2))
                idx.pop(k)
                clipped = True
                break
        if not clipped:
            break
    if len(idx) == 3:
        out.append((idx[0], idx[1], idx[2]))
    return out


def ear_clip_exact(P):
    """Ear clipping with a closed containment test and a no-ear fallback.

    Same output *order* as ``ear_clip`` where that routine is correct; where a
    vertex lies on a candidate ear's edge it keeps going instead of
    double-covering.  For a simple polygon: n-2 triangles, areas summing to the
    polygon area.
    """
    n = len(P)
    if n < 3:
        return []
    a2 = area2(P)
    idx = list(range(n)) if a2 > 0 else list(range(n))[::-1]
    pts = [P[i] for i in idx]

    def cross(o, a, b):
        return (
            (pts[a][0] - pts[o][0]) * (pts[b][1] - pts[o][1])
            - (pts[a][1] - pts[o][1]) * (pts[b][0] - pts[o][0])
        )

    def inside(p, a, b, c):
        return (
            cross(p, a, b) >= -EPS and cross(p, b, c) >= -EPS and cross(p, c, a) >= -EPS
        )

    out = []
    pos = list(range(n))
    guard = 0
    while len(pos) > 3 and guard < 8000:
        guard += 1
        clipped = False
        fallback = None
        for k in range(len(pos)):
            i0 = pos[k - 1]
            i1 = pos[k]
            i2 = pos[(k + 1) % len(pos)]
            c = cross(i0, i1, i2)
            if c <= EPS:
                continue
            bad = False
            for m in pos:
                if m in (i0, i1, i2):
                    continue
                if inside(m, i0, i1, i2):
                    bad = True
                    break
            if not bad:
                out.append((idx[i0], idx[i1], idx[i2]))
                pos.pop(k)
                clipped = True
                break
            if fallback is None or c > fallback[0]:
                fallback = (c, k)
        if not clipped:
            if fallback is None:
                break
            k = fallback[1]
            out.append((idx[pos[k - 1]], idx[pos[k]], idx[pos[(k + 1) % len(pos)]]))
            pos.pop(k)
    if len(pos) == 3:
        out.append((idx[pos[0]], idx[pos[1]], idx[pos[2]]))
    return out


def clip_half_2d(poly, a, b, keep_pos=True):
    """Clip a 2-D polygon against the directed line ``a -> b``.

    The kept side is where ``cross(b - a, p - a) >= 0`` (the left side of the
    direction) when ``keep_pos`` is true, the other side otherwise.
    """
    nx = -(b[1] - a[1])
    ny = b[0] - a[0]
    out = []
    n = len(poly)
    for i in range(n):
        p = poly[i]
        q = poly[(i + 1) % n]
        dp = (p[0] - a[0]) * nx + (p[1] - a[1]) * ny
        dq = (q[0] - a[0]) * nx + (q[1] - a[1]) * ny
        sp = dp >= 0
        sq = dq >= 0
        if sp == keep_pos:
            out.append(p)
        if sp != sq:
            t = dp / (dp - dq)
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def clip_z(poly, zmin, zmax):
    """Clip a 2-D polygon to ``zmin <= second coord <= zmax`` (two passes)."""
    def half(pts, keep, cut_v):
        out = []
        n = len(pts)
        for i in range(n):
            a = pts[i]
            b = pts[(i + 1) % n]
            ia = keep(a)
            ib = keep(b)
            if ia:
                out.append(a)
            if ia != ib:
                t = (cut_v - a[1]) / (b[1] - a[1]) if abs(b[1] - a[1]) > EPS else 0.0
                out.append((a[0] + (b[0] - a[0]) * t, cut_v))
        return out

    p = half(poly, lambda q: q[1] >= zmin - 1e-9, zmin)
    if len(p) < 3:
        return []
    p = half(p, lambda q: q[1] <= zmax + 1e-9, zmax)
    return p if len(p) >= 3 else []


# ---------------------------------------------------------------- selftest
def _tri_areas(tris, P):
    tot = 0.0
    for t in tris:
        a, b, c = P[t[0]], P[t[1]], P[t[2]]
        tot += abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) * 0.5
    return tot


def selftest(verbose=False):
    """Synthetic checks; returns (passed, failed)."""
    ok = 0
    bad = []

    def check(name, cond, detail=''):
        nonlocal ok
        if cond:
            ok += 1
            if verbose:
                print('  ok   %s %s' % (name, detail))
        else:
            bad.append(name)
            print('  FAIL %s %s' % (name, detail))

    sq = [(0.0, 0.0), (2.0, 0.0), (2.0, 1.0), (0.0, 1.0)]
    check('area2 ccw', abs(area2(sq) - 4.0) < 1e-12)
    check('area2 cw', abs(area2(sq[::-1]) + 4.0) < 1e-12)
    check('area2 degenerate', abs(area2([(0.0, 0.0), (1.0, 1.0)])) < 1e-12)

    d = dedupe_poly([(0, 0), (0, 0.0001), (1, 0), (1, 0), (0, 0)], eps=0.002)
    check('dedupe', len(d) == 2, str(d))
    check('dedupe keeps far points', len(dedupe_poly([(0, 0), (1, 0), (2, 0)])) == 3)

    r = chamfer_rect(0, 2, 0, 1, 0.2)
    check('chamfer_rect 8pt', len(r) == 8 and abs(area2(r) / 2 - 1.92) < 1e-12, '%.6f' % (area2(r) / 2))
    r2 = chamfer_rect(0, 2, 0, 1, 99)
    check('chamfer_rect clamps', max(p[0] for p in r2) == 2.0 and len(r2) == 8)
    r3 = chamfer_rect(0, 1, 0, 1, 0)
    check('chamfer_rect zero', len(r3) == 4 and abs(area2(r3) / 2 - 1.0) < 1e-12)

    check('pip inside', point_in_polygon((1.0, 0.5), sq))
    check('pip outside', not point_in_polygon((-0.5, 0.5), sq))
    U = [(0, 0), (4, 0), (4, 3), (3, 3), (3, 1), (1, 1), (1, 3), (0, 3)]
    check('pip notch', not point_in_polygon((2.0, 2.0), U))

    pent = [(0.0, 0.0), (2.0, 0.0), (2.6, 1.2), (1.0, 2.2), (-0.6, 1.2)]
    tr = ear_clip(pent)
    check('ear_clip convex count', len(tr) == 3, str(len(tr)))
    check('ear_clip convex area', abs(_tri_areas(tr, pent) - abs(area2(pent)) / 2) < 1e-12)
    check('ear_clip cw input', len(ear_clip(pent[::-1])) == 3)
    check('ear_clip too few', ear_clip([(0, 0), (1, 0)]) == [])

    # documented limitation of the source routine: a reflex vertex exactly on a
    # candidate ear's edge is not seen by the strict containment test
    L = [(0, 0), (2, 0), (2, 1), (1, 1), (1, 2), (0, 2)]
    check('ear_clip L overcounts (known)', _tri_areas(ear_clip(L), L) > abs(area2(L)) / 2 + 1e-9,
          '%.3f vs %.3f' % (_tri_areas(ear_clip(L), L), abs(area2(L)) / 2))
    check('ear_clip_exact L area', abs(_tri_areas(ear_clip_exact(L), L) - 3.0) < 1e-12)
    check('ear_clip_exact L count', len(ear_clip_exact(L)) == 4)
    check('ear_clip_exact U area', abs(_tri_areas(ear_clip_exact(U), U) - 8.0) < 1e-12)
    check('ear_clip_exact matches on convex', ear_clip_exact(pent) == ear_clip(pent))

    cl = clip_half_2d([(0.0, 0.0), (2.0, 0.0), (2.0, 2.0), (0.0, 2.0)], (1.0, -1.0), (1.0, 3.0), True)
    check('clip_half keeps left', abs(area2(cl) / 2 - 2.0) < 1e-9, str(cl))
    cl2 = clip_half_2d([(0.0, 0.0), (2.0, 0.0), (2.0, 2.0), (0.0, 2.0)], (1.0, -1.0), (1.0, 3.0), False)
    check('clip_half keeps right', abs(area2(cl2) / 2 - 2.0) < 1e-9, str(cl2))
    check('clip_half empty side', clip_half_2d(sq, (5, 0), (5, 1), False) == [])
    check('clip_half all kept', len(clip_half_2d(sq, (5, 0), (5, 1), True)) == 4)

    band = clip_z([(0.0, 0.0), (2.0, 0.0), (2.0, 2.0), (0.0, 2.0)], 0.5, 1.5)
    check('clip_z band area', abs(area2(band) / 2 - 2.0) < 1e-9, str(band))
    check('clip_z all out', clip_z(sq, 5.0, 6.0) == [])
    touch = clip_z(sq, 1.0, 2.0)
    check('clip_z touching', touch == [] or abs(area2(touch)) < 1e-9, str(touch))

    total = ok + len(bad)
    print('[self-test] poly2d: %d/%d pass' % (ok, total))
    if bad:
        print('[self-test] failing: ' + ', '.join(bad))
    return ok, len(bad)


if __name__ == '__main__':
    if '--selftest' in sys.argv:
        p, f = selftest(verbose='--verbose' in sys.argv)
        sys.exit(0 if f == 0 else 1)
    print(__doc__)