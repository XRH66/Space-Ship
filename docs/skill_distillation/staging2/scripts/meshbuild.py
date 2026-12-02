# -*- coding: utf-8 -*-
"""meshbuild.py -- welded mesh collector (pure Python).

A mesh under construction is a ``Collector``: a vertex pool welded by rounded
position, plus faces carrying an opaque *slot* key.  Nothing here creates
Blender data; ``build_bpy.finish`` turns a collector into an object.

Primitives: ``box`` / ``box_local`` (axis-aligned, frame-local); ``prism_x/y/z``
(a 2-D loop extruded along one axis into a closed solid, caps triangulated by
``poly2d.ear_clip``); ``plate_holes`` (a plate with holes -- caps need a
hole-aware tessellator injected); ``lathe_open`` (open ``(radius, along)``
profile revolved, both ends capped); ``revolve_closed`` (closed profile, the
surface closes on itself: rings, washers); ``ring_plate`` (rectangular-section
annulus, written out because it is the flange/washer base).

Frames are 4x4 matrices as 16 floats (row-major) or a nested 4x4 list, so no
``mathutils`` is needed.  Slot keys are any hashable -- the caller decides.

``plate_holes`` deliberately does **not** bundle a general tessellator: a
pure-Python fallback that silently produced a different triangulation would be
a trap, so holes without a tessellator raise instead.  To rebuild an existing
asset exactly, inject the host's tessellator
(``build_bpy.mathutils_triangulator``).

Run ``python meshbuild.py --selftest``.
"""
import math
import sys

from poly2d import area2, dedupe_poly, ear_clip

__all__ = [
    "Collector", "m4_apply", "box", "box_local",
    "prism", "prism_x", "prism_y", "prism_z", "plate_holes",
    "lathe_open", "revolve_closed", "ring_plate",
]


# ---------------------------------------------------------------- collector
class Collector:
    """Welded multi-shell mesh under construction.

    ``v``  : list of (x, y, z) tuples, welded to 1e-6.
    ``f``  : list of index lists (polygons, any size >= 3).
    ``fm`` : parallel list of slot keys.
    """

    def __init__(self):
        self.v = []
        self.key = {}
        self.f = []
        self.fm = []

    def vid(self, p):
        """Vertex id for a position, welded to six decimals."""
        k = (round(float(p[0]), 6), round(float(p[1]), 6), round(float(p[2]), 6))
        i = self.key.get(k)
        if i is None:
            i = len(self.v)
            self.key[k] = i
            self.v.append(k)
        return i

    def face(self, pts, slot):
        """Add a polygon; consecutive duplicates and a repeated closing point are dropped."""
        ids = []
        for p in pts:
            i = self.vid(p)
            if not ids or ids[-1] != i:
                ids.append(i)
        if len(ids) > 2 and ids[0] == ids[-1]:
            ids.pop()
        if len(ids) >= 3:
            self.f.append(ids)
            self.fm.append(slot)

    def tri_cap(self, pts, slot, plane='xz'):
        """Triangulate a planar cap and add the triangles (plane = projection to use)."""
        if plane == 'xz':
            P = [(p[0], p[2]) for p in pts]
        elif plane == 'yz':
            P = [(p[1], p[2]) for p in pts]
        elif plane == 'xy':
            P = [(p[0], p[1]) for p in pts]
        else:
            raise ValueError('plane must be xz / yz / xy')
        for a, b, c in ear_clip(P):
            self.face([pts[a], pts[b], pts[c]], slot)

    def quad(self, a, b, c, d, slot):
        self.face([a, b, c, d], slot)

    def stats(self):
        """(n_vertices, n_faces, n_slots) -- handy for assertions."""
        return (len(self.v), len(self.f), len(set(self.fm)))


# ---------------------------------------------------------------- frames
def _rows(m):
    """Normalise a 4x4 (16 floats row-major, or nested) to four rows of four."""
    if m is None:
        return ((1.0, 0.0, 0.0, 0.0), (0.0, 1.0, 0.0, 0.0), (0.0, 0.0, 1.0, 0.0), (0.0, 0.0, 0.0, 1.0))
    if len(m) == 16 and not isinstance(m[0], (list, tuple)):
        f = [float(x) for x in m]
        return tuple(tuple(f[4 * i:4 * i + 4]) for i in range(4))
    return tuple(tuple(float(x) for x in row) for row in m[:4])


def m4_apply(m, p):
    """Apply a 4x4 affine matrix to a point (w = 1)."""
    r = _rows(m)
    x, y, z = float(p[0]), float(p[1]), float(p[2])
    return (
        r[0][0] * x + r[0][1] * y + r[0][2] * z + r[0][3],
        r[1][0] * x + r[1][1] * y + r[1][2] * z + r[1][3],
        r[2][0] * x + r[2][1] * y + r[2][2] * z + r[2][3],
    )


# ---------------------------------------------------------------- boxes
def box(e, x0, x1, y0, y1, z0, z1, slot):
    """Axis-aligned box, six quads, outward winding."""
    a = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]
    b = [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    e.face(a[::-1], slot)
    e.face(b, slot)
    for i in range(4):
        j = (i + 1) % 4
        e.quad(a[i], a[j], b[j], b[i], slot)


def box_local(e, m, x0, x1, y0, y1, z0, z1, slot):
    """Box built in a local frame (``m`` = 4x4), then transformed to world."""
    cs = []
    for zz in (z0, z1):
        for (xx, yy) in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            cs.append(m4_apply(m, (xx, yy, zz)))
    a = cs[:4]
    b = cs[4:]
    e.face(a[::-1], slot)
    e.face(b, slot)
    for i in range(4):
        j = (i + 1) % 4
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

    e = Collector()
    box(e, 0, 1, 0, 2, 0, 3, 'a')
    check('box counts', e.stats() == (8, 6, 1), str(e.stats()))
    check('box watertight', _watertight(e))
    check('box bounds', _bounds(e) == ((0.0, 1.0), (0.0, 2.0), (0.0, 3.0)), str(_bounds(e)))

    e2 = Collector()
    box_local(e2, None, 0, 1, 0, 2, 0, 3, 'a')
    check('box_local identity', sorted(e2.v) == sorted(e.v), '%d vs %d' % (len(e2.v), len(e.v)))

    # 45-degree rotation about Z plus a translation, given as 16 row-major floats
    c, s = math.cos(math.pi / 4), math.sin(math.pi / 4)
    m = (c, -s, 0.0, 5.0, s, c, 0.0, -2.0, 0.0, 0.0, 1.0, 0.4, 0.0, 0.0, 0.0, 1.0)
    p = m4_apply(m, (1.0, 0.0, 0.0))
    check('m4_apply rot', abs(p[0] - (5.0 + c)) < 1e-12 and abs(p[1] - (-2.0 + s)) < 1e-12, str(p))
    e2 = Collector()
    box_local(e2, ((1, 0, 0, 2), (0, 1, 0, 3), (0, 0, 1, 4), (0, 0, 0, 1)), 0, 1, 0, 1, 0, 1, 'a')
    check('box_local nested matrix', _bounds(e2) == ((2.0, 3.0), (3.0, 4.0), (4.0, 5.0)), str(_bounds(e2)))

    total = ok + len(bad)
    print('[self-test] meshbuild: %d/%d pass' % (ok, total))
    if bad:
        print('[self-test] failing: ' + ', '.join(bad))
    return ok, len(bad)


if __name__ == '__main__':
    if '--selftest' in sys.argv:
        p, f = selftest(verbose='--verbose' in sys.argv)
        sys.exit(0 if f == 0 else 1)
    print(__doc__)