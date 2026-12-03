# -*- coding: utf-8 -*-
"""polyline.py -- open-polyline primitives (pure Python, no bpy).

Companion to ``poly2d.py`` (closed loops).  Three functions that all treat an
ordered point list as a path rather than a region:

* ``seg_dist`` -- point to segment distance.
* ``offset_path`` -- offset along ``(dy, -dx)`` with a miter length divided by the
  cosine of the half angle, so a sharp corner keeps the full distance on both
  incident faces instead of being under-offset by the naive mean-normal form.
* ``clip_path_z`` -- clip a path to a coordinate band, segment by segment.
  Nothing is extrapolated: a clipper that only extends the first and last
  segment will emit points that are *off* the path, and geometry built from
  them leaves the silhouette it was supposed to stay inside.  This one asserts
  the invariant before returning.

Run ``python -B polyline.py --selftest``.
"""
import math
import sys

__all__ = ["seg_dist", "offset_path", "clip_path_z"]

EPS = 1e-12


def seg_dist(p, a, b):
    """Distance from point ``p`` to the segment ``a-b``."""
    ex, ey = b[0] - a[0], b[1] - a[1]
    L2 = ex * ex + ey * ey
    t = 0.0 if L2 < EPS else max(0.0, min(1.0, ((p[0] - a[0]) * ex + (p[1] - a[1]) * ey) / L2))
    return math.hypot(p[0] - (a[0] + ex * t), p[1] - (a[1] + ey * t))


def offset_path(pts, t):
    """Offset an open polyline by ``t`` along its ``(dy, -dx)`` normal.

    Interior vertices get a *miter* offset (divided by the cosine of the half
    angle) so both incident faces keep the full distance at a sharp corner; a
    180-degree reversal falls back to the previous normal instead of dividing
    by zero.
    """
    n = len(pts)
    if n < 2:
        return list(pts)
    segs = []
    for i in range(n - 1):
        dx = pts[i + 1][0] - pts[i][0]
        dy = pts[i + 1][1] - pts[i][1]
        L = math.hypot(dx, dy) or 1e-9
        segs.append((dy / L, -dx / L))
    out = []
    for i, p in enumerate(pts):
        if i == 0:
            ux, uy = segs[0]
        elif i == n - 1:
            ux, uy = segs[-1]
        else:
            ax, ay = segs[i - 1]
            bx, by = segs[i]
            sx, sy = ax + bx, ay + by
            L = math.hypot(sx, sy)
            if L < 1e-9:
                ux, uy = ax, ay
            else:
                ux, uy = sx / L, sy / L
                c = ux * ax + uy * ay
                if abs(c) > 1e-6:
                    ux /= c
                    uy /= c
        out.append((p[0] + ux * t, p[1] + uy * t))
    return out


def clip_path_z(pts, lo=None, hi=None):
    """Clip an open polyline to ``lo <= second coord <= hi``, segment by segment.

    Each surviving piece is interpolated *inside* its own segment; a segment
    entirely outside is dropped.  Nothing is extrapolated, and every output
    point is checked against the input polyline before returning.
    """
    if lo is None and hi is None:
        return list(pts)
    out = []
    n = len(pts)
    for i in range(n - 1):
        a = pts[i]
        b = pts[i + 1]
        za = a[1]
        dz = b[1] - za
        t0, t1 = 0.0, 1.0
        if abs(dz) < EPS:
            if (lo is not None and za < lo - 1e-9) or (hi is not None and za > hi + 1e-9):
                continue
        else:
            if lo is not None:
                ta = (lo - za) / dz
                if dz > 0:
                    t0 = max(t0, ta)
                else:
                    t1 = min(t1, ta)
            if hi is not None:
                tb = (hi - za) / dz
                if dz > 0:
                    t1 = min(t1, tb)
                else:
                    t0 = max(t0, tb)
            if t0 > t1 + EPS:
                continue
        pa = (a[0] + (b[0] - a[0]) * t0, za + dz * t0)
        pb = (a[0] + (b[0] - a[0]) * t1, za + dz * t1)
        if not out or abs(out[-1][0] - pa[0]) > 1e-9 or abs(out[-1][1] - pa[1]) > 1e-9:
            out.append(pa)
        out.append(pb)
    res = []
    for q in out:
        if not res or math.hypot(q[0] - res[-1][0], q[1] - res[-1][1]) > 1e-9:
            res.append(q)
    for q in res:
        if min(seg_dist(q, pts[k], pts[k + 1]) for k in range(len(pts) - 1)) > 1e-6:
            raise RuntimeError('clip_path_z produced a point off the input polyline')
    return res



# ---------------------------------------------------------------- selftest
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

    path = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0)]
    off = offset_path(path, 0.1)
    check('offset start', abs(off[0][0]) < 1e-12 and abs(off[0][1] + 0.1) < 1e-12, str(off))
    check('offset miter', abs(off[1][0] - 1.1) < 1e-12 and abs(off[1][1] + 0.1) < 1e-12, str(off[1]))
    check('offset end', abs(off[2][0] - 1.1) < 1e-12 and abs(off[2][1] - 1.0) < 1e-12, str(off[2]))
    back = offset_path(off, -0.1)
    err = max(math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(back, path))
    check('offset roundtrip', err < 1e-12, '%.2e' % err)
    check('offset single point', offset_path([(0.0, 0.0)], 0.1) == [(0.0, 0.0)])
    rev = offset_path([(0.0, 0.0), (1.0, 0.0), (0.0, 0.0)], 0.1)
    check('offset reversal safe', len(rev) == 3 and all(abs(v[1]) < 1.0 for v in rev))
    sharp = offset_path([(0.0, 0.0), (1.0, 0.0), (1.0, 1.0)], 0.5)
    check('offset miter length', abs(math.hypot(sharp[1][0] - 1.0, sharp[1][1] - 0.0) - 0.70710678) < 1e-6,
          str(sharp[1]))

    pl = [(0.0, 0.0), (1.0, 1.0), (2.0, 0.5), (3.0, 1.4)]
    cut = clip_path_z(pl, 0.4, 1.2)
    check('clip_path_z points', len(cut) == 4, str(cut))
    check('clip_path_z in range', all(0.4 - 1e-9 <= q[1] <= 1.2 + 1e-9 for q in cut), str(cut))
    on = max(min(seg_dist(q, pl[k], pl[k + 1]) for k in range(len(pl) - 1)) for q in cut)
    check('clip_path_z on line', on < 1e-12, '%.2e' % on)
    check('clip_path_z all out', clip_path_z(pl, 9.0, 10.0) == [])
    check('clip_path_z crosses once', len(clip_path_z([(0.0, 0.0), (1.0, 2.0)], 0.5, 1.5)) == 2)
    check('clip_path_z no bounds', clip_path_z(pl) == pl)
    check('clip_path_z horizontal', len(clip_path_z([(0.0, 1.0), (2.0, 1.0)], 0.5, 1.5)) == 2)
    check('clip_path_z single point', clip_path_z([(5.0, 5.0)]) == [(5.0, 5.0)])

    total = ok + len(bad)
    print('[self-test] polyline: %d/%d pass' % (ok, total))
    if bad:
        print('[self-test] failing: ' + ', '.join(bad))
    return ok, len(bad)


if __name__ == '__main__':
    if '--selftest' in sys.argv:
        p, f = selftest(verbose='--verbose' in sys.argv)
        sys.exit(0 if f == 0 else 1)
    print(__doc__)