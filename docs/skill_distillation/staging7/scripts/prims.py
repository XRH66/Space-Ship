# -*- coding: utf-8 -*-
"""prims.py -- solid primitives that emit into a ``meshbuild.Collector``.

Split out of ``meshbuild.py`` to keep each file reviewable.  Everything here
works on a collector (duck-typed: it needs ``face`` and ``quad``) and returns
faces with the caller's slot key.

* ``prism_x`` / ``prism_y`` / ``prism_z`` / ``prism`` -- a 2-D loop extruded
  along one axis into a closed solid; end caps triangulated by
  ``poly2d.ear_clip`` (the source routine's behaviour, quirks included).
* ``plate_holes`` -- a plate with holes.  The caps need a hole-aware
  tessellator **injected**: a pure fallback that silently produced a different
  triangulation would make rebuilt assets differ from the originals, so holes
  without a tessellator raise instead of guessing.  In Blender, pass
  ``build_bpy.mathutils_triangulator``.
* ``lathe_open`` -- revolve an open ``(radius, along)`` profile, cap both ends.
* ``revolve_closed`` -- revolve a *closed* profile; the surface closes on
  itself (rings, washers), so there are no caps.
* ``ring_plate`` -- rectangular-section annulus, the flange / washer base.

Frames are 4x4 matrices as 16 floats (row-major) or a nested 4x4 list.
Run ``python -B prims.py --selftest``.
"""
import math
import sys

from poly2d import area2, dedupe_poly, ear_clip
from meshbuild import Collector, m4_apply

__all__ = ["prism_x", "prism_y", "prism_z", "prism", "plate_holes",
           "lathe_open", "revolve_closed", "ring_plate"]


# ---------------------------------------------------------------- prisms
def prism_x(e, pts2d, x0, x1, slot):
    """Extrude a (y, z) loop along X into a closed prism."""
    pts2d = dedupe_poly(pts2d)
    A = [(x0, y, z) for y, z in pts2d]
    B = [(x1, y, z) for y, z in pts2d]
    e.tri_cap(A, slot, 'yz')
    e.tri_cap(B, slot, 'yz')
    n = len(pts2d)
    for i in range(n):
        j = (i + 1) % n
        e.quad(A[i], A[j], B[j], B[i], slot)


def prism_y(e, pts2d, y0, y1, slot):
    """Extrude an (x, z) loop along Y into a closed prism."""
    pts2d = dedupe_poly(pts2d)
    A = [(x, y0, z) for x, z in pts2d]
    B = [(x, y1, z) for x, z in pts2d]
    e.tri_cap(A, slot, 'xz')
    e.tri_cap(B, slot, 'xz')
    n = len(pts2d)
    for i in range(n):
        j = (i + 1) % n
        e.quad(A[i], A[j], B[j], B[i], slot)


def prism_z(e, pts2d, z0, z1, slot):
    """Extrude an (x, y) loop along Z into a closed prism."""
    pts2d = dedupe_poly(pts2d)
    A = [(x, y, z0) for x, y in pts2d]
    B = [(x, y, z1) for x, y in pts2d]
    e.tri_cap(A, slot, 'xy')
    e.tri_cap(B, slot, 'xy')
    n = len(pts2d)
    for i in range(n):
        j = (i + 1) % n
        e.quad(A[i], A[j], B[j], B[i], slot)




def prism(e, pts2d, axis, a0, a1, slot):
    """``prism_x/y/z`` behind one name; ``axis`` is ``'x'``, ``'y'`` or ``'z'``."""
    if axis == 'x':
        return prism_x(e, pts2d, a0, a1, slot)
    if axis == 'y':
        return prism_y(e, pts2d, a0, a1, slot)
    if axis == 'z':
        return prism_z(e, pts2d, a0, a1, slot)
    raise ValueError('axis must be x / y / z')


def plate_holes(e, loops2d, axis, a0, a1, slot, triangulate=None):
    """Extrude a loop-with-holes along ``axis`` into a closed plate.

    ``loops2d[0]`` is the outer loop, ``loops2d[1:]`` are holes (winding is
    normalised: a hole wound like the outer loop is reversed).  ``triangulate``
    receives the normalised loops and must return triangles as **point**
    triples, i.e. ``[((u, v), (u, v), (u, v)), ...]``.  Points may repeat the
    loop vertices, nothing else is needed for a clean cap.

    Raises ``ValueError`` when holes are present and no tessellator is given:
    a wrong-but-plausible triangulation is worse than a refusal.
    """
    if not loops2d:
        raise ValueError('plate_holes needs at least one loop')
    outer = list(loops2d[0])
    holes = [list(h) for h in loops2d[1:]]
    if holes and triangulate is None:
        raise ValueError('plate_holes: holes need a tessellator (see module docstring)')
    a2o = area2(outer)
    hs = [h[::-1] if area2(h) * a2o > 0 else list(h) for h in holes]
    loops = [outer] + hs
    if triangulate is None:
        tris = []
        P = [(p[0], p[1]) for p in outer]
        for ia, ib, ic in ear_clip(P):
            tris.append((P[ia], P[ib], P[ic]))
    else:
        tris = list(triangulate(loops))
    if axis == 'x':
        proj = lambda u, v, a: (a, u, v)
    elif axis == 'y':
        proj = lambda u, v, a: (u, a, v)
    elif axis == 'z':
        proj = lambda u, v, a: (u, v, a)
    else:
        raise ValueError('axis must be x / y / z')
    for tri in tris:
        A = [proj(p[0], p[1], a0) for p in tri]
        B = [proj(p[0], p[1], a1) for p in tri]
        e.face(B, slot)
        e.face(A[::-1], slot)
    for lp in loops:
        n = len(lp)
        for i in range(n):
            p = lp[i]
            q = lp[(i + 1) % n]
            e.quad(proj(p[0], p[1], a0), proj(q[0], q[1], a0),
                   proj(q[0], q[1], a1), proj(p[0], p[1], a1), slot)


# ---------------------------------------------------------------- revolves
def lathe_open(e, profile, axis, center, seg, slot, frame=None):
    """Revolve an open ``(radius, along)`` profile and cap both ends.

    ``center`` is the (u, v) of the axis in the perpendicular plane; ``frame``
    (4x4) is applied last when given.
    """
    cu, cv = float(center[0]), float(center[1])
    loops = []
    for r, t in profile:
        loop = []
        for k in range(seg):
            a = 2.0 * math.pi * k / seg
            u = cu + r * math.cos(a)
            v = cv + r * math.sin(a)
            if axis == 'x':
                p = (t, u, v)
            elif axis == 'y':
                p = (u, t, v)
            elif axis == 'z':
                p = (u, v, t)
            else:
                raise ValueError('axis must be x / y / z')
            if frame is not None:
                p = m4_apply(frame, p)
            loop.append(p)
        loops.append(loop)
    e.face(loops[0][::-1], slot)
    e.face(loops[-1], slot)
    for a, b in zip(loops, loops[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            e.quad(a[i], a[j], b[j], b[i], slot)


def revolve_closed(e, profile, seg, slot, frame=None, axis='z'):
    """Revolve a *closed* ``(radius, along)`` profile; the rings wrap, no caps."""
    loops = []
    for r, t in profile:
        loop = []
        for k in range(seg):
            a = 2.0 * math.pi * k / seg
            u = r * math.cos(a)
            v = r * math.sin(a)
            if axis == 'z':
                p = (u, v, t)
            elif axis == 'x':
                p = (t, u, v)
            elif axis == 'y':
                p = (u, t, v)
            else:
                raise ValueError('axis must be x / y / z')
            if frame is not None:
                p = m4_apply(frame, p)
            loop.append(p)
        loops.append(loop)
    n = len(loops)
    for i in range(n):
        a = loops[i]
        b = loops[(i + 1) % n]
        for k in range(seg):
            k2 = (k + 1) % seg
            e.quad(a[k], a[k2], b[k2], b[k], slot)


def ring_plate(e, m, r0, r1, n0, n1, seg, slot):
    """Rectangular-section annulus between ``r0..r1`` and ``n0..n1``."""
    loops = []
    for (r, n) in ((r0, n0), (r1, n0), (r1, n1), (r0, n1)):
        loop = []
        for k in range(seg):
            a = 2.0 * math.pi * k / seg
            loop.append(m4_apply(m, (r * math.cos(a), r * math.sin(a), n)))
        loops.append(loop)
    cnt = len(loops)
    for k in range(cnt):
        a = loops[k]
        b = loops[(k + 1) % cnt]
        for i in range(seg):
            j = (i + 1) % seg
            e.quad(a[i], a[j], b[j], b[i], slot)



# ---------------------------------------------------------------- selftest
def _bounds(e):
    xs = [p[0] for p in e.v]
    ys = [p[1] for p in e.v]
    zs = [p[2] for p in e.v]
    return (min(xs), max(xs)), (min(ys), max(ys)), (min(zs), max(zs))


def _watertight(e):
    """Every undirected edge used by exactly two faces."""
    from collections import Counter
    c = Counter()
    for f in e.f:
        n = len(f)
        for i in range(n):
            a, b = f[i], f[(i + 1) % n]
            c[(min(a, b), max(a, b))] += 1
    return all(v == 2 for v in c.values())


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

    tri = Collector()
    prism_x(tri, [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0)], -0.5, 0.5, 'b')
    check('prism_x counts', tri.stats() == (6, 5, 1), str(tri.stats()))
    check('prism_x watertight', _watertight(tri))
    check('prism_x bounds', _bounds(tri) == ((-0.5, 0.5), (0.0, 1.0), (0.0, 1.0)), str(_bounds(tri)))

    quad = Collector()
    prism_z(quad, [(0.0, 0.0), (2.0, 0.0), (2.0, 1.0), (0.0, 1.0)], 0.0, 1.5, 'c')
    check('prism_z quad', quad.stats() == (8, 8, 1), str(quad.stats()))
    check('prism_z watertight', _watertight(quad))

    disp = Collector()
    prism(disp, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0)], 'y', -1.0, 2.0, 'd')
    check('prism dispatch', _bounds(disp)[1] == (-1.0, 2.0), str(_bounds(disp)))

    # duplicated points are removed before extruding
    dup = Collector()
    prism_y(dup, [(0, 0), (1, 0), (1, 0), (1, 1), (0, 1), (0, 0)], -1.0, 1.0, 'e')
    check('prism dedupes', dup.stats() == (8, 8, 1), str(dup.stats()))

    # plate without holes: default tessellator, watertight
    pl = Collector()
    plate_holes(pl, [box_loop := [(0.0, 0.0), (3.0, 0.0), (3.0, 2.0), (0.0, 2.0)]], 'x', 0.0, 0.4, 'f')
    check('plate no hole watertight', _watertight(pl), str(pl.stats()))
    check('plate no hole counts', pl.stats() == (8, 8, 1), str(pl.stats()))

    # plate with a hole: wiring only (a real tessellator is injected in Blender)
    holes = [(1.0, 0.5), (2.0, 0.5), (2.0, 1.5), (1.0, 1.5)]
    with_hole = Collector()
    plate_holes(with_hole, [box_loop, holes], 'x', 0.0, 0.4, 'g',
                triangulate=lambda loops: [(loops[0][0], loops[0][1], loops[0][2])])
    side_faces = 4 + len(holes)
    check('plate hole side walls', len(with_hole.f) == side_faces + 2, str(len(with_hole.f)))
    hole_pts = [p for f in with_hole.f for p in [with_hole.v[i] for i in f] if 0.99 < p[1] < 2.01 and 0.49 < p[2] < 1.51]
    check('plate hole kept', len(hole_pts) > 0)
    raised = False
    try:
        plate_holes(Collector(), [box_loop, holes], 'x', 0.0, 0.4, 'h')
    except ValueError:
        raised = True
    check('plate hole needs tessellator', raised)

    # open lathe: square tube with caps
    lt = Collector()
    lathe_open(lt, [(0.5, 0.0), (0.5, 2.0)], 'z', (0.0, 0.0), 8, 'i')
    check('lathe counts', lt.stats() == (16, 10, 1), str(lt.stats()))
    check('lathe watertight', _watertight(lt))
    lb = _bounds(lt)
    check('lathe radius', abs(lb[0][1] - 0.5) < 1e-12 and abs(lb[2][0]) < 1e-12 and abs(lb[2][1] - 2.0) < 1e-12, str(lb))

    lt2 = Collector()
    lathe_open(lt2, [(0.5, 0.0), (0.25, 1.0)], 'x', (0.0, 3.0), 6, 'j')
    check('lathe axis x', lt2.stats() == (12, 8, 1), str(lt2.stats()))
    lb2 = _bounds(lt2)
    check('lathe axis x center', abs((lb2[2][0] + lb2[2][1]) / 2.0 - 3.0) < 1e-12, str(lb2))

    # closed revolve: a rectangular (r, z) profile makes an annular ring
    rc = Collector()
    revolve_closed(rc, [(0.4, 0.0), (0.6, 0.0), (0.6, 0.2), (0.4, 0.2)], 16, 'k')
    check('revolve closed counts', rc.stats() == (64, 64, 1), str(rc.stats()))
    check('revolve closed watertight', _watertight(rc))
    check('revolve closed no caps', all(len(f) == 4 for f in rc.f))

    rp = Collector()
    ring_plate(rp, None, 1.0, 1.4, 0.0, 0.3, 12, 'l')
    check('ring_plate counts', rp.stats() == (48, 48, 1), str(rp.stats()))
    check('ring_plate watertight', _watertight(rp))
    rb = _bounds(rp)
    check('ring_plate radii', abs(rb[0][1] - 1.4) < 1e-12 and abs(rb[2][0]) < 1e-12 and abs(rb[2][1] - 0.3) < 1e-12, str(rb))

    check('slots kept separate', tri.stats()[2] == 1)

    total = ok + len(bad)
    print('[self-test] prims: %d/%d pass' % (ok, total))
    if bad:
        print('[self-test] failing: ' + ', '.join(bad))
    return ok, len(bad)


if __name__ == '__main__':
    if '--selftest' in sys.argv:
        p, f = selftest(verbose='--verbose' in sys.argv)
        sys.exit(0 if f == 0 else 1)
    print(__doc__)