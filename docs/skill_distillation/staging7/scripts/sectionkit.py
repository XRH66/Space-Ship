# -*- coding: utf-8 -*-
"""sectionkit.py -- a constant section swept along an axis, with facet addressing.

The pattern this implements is the one that keeps extruded hard-surface bodies
from drifting: define **one** cross-section as a polyline, name its facets, and
derive everything else (offset shells, bands between two heights, surface paths
clipped to a range, and local frames for parts that sit on a face) from that
one description.  The body itself is then a prism plus plane cuts, never a
per-station loft.

Coordinates: the section lives in a 2-D plane spanned by ``u_axis`` and
``v_axis``; the body runs along ``axis``.  Default ``axis='y', u_axis='x',
v_axis='z'``.  ``winding`` says which way the loop is wound so that the
computed normal points **out** of the body:

* ``'cw_outward'`` (default) -- the loop is clockwise in (u, v); the outward
  normal of edge a->b is ``(-dv, du)``.
* ``'ccw_outward'`` -- counter-clockwise loop; outward normal is ``(dv, -du)``.

The loop is **not** re-wound for you: facet indices are part of the API, so
silently reversing the list would silently re-map every facet.  Call
``winding_ok()`` (or pass ``strict=True``) if you want the check.

``offset()`` keeps the source convention: it offsets along ``(dv, -du)``, which
for a ``cw_outward`` loop is toward the inside.  Positive ``depth`` in ``at()``
is always inward, i.e. along minus the outward normal.

All results are plain tuples; ``place_on`` returns a 4x4 matrix as 16 floats
(row-major), ready for ``meshbuild.m4_apply`` or a Blender ``Matrix``.

Run ``python -B sectionkit.py --selftest``.
"""
import math
import sys

from polyline import clip_path_z, offset_path

__all__ = ['ConstantSection']

EPS = 1e-12

_AXES = {
    'x': ((0.0, 1.0, 0.0), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0)),  # u, v, along
    'y': ((1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, 1.0, 0.0)),
    'z': ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)),
}


class ConstantSection:
    """A 2-D loop plus named facets, addressed by parameter along each facet.

    ``outer``  : [(u, v), ...] the section loop.
    ``facets`` : {name: (i, j)} -- the facet spans ``outer[i] -> outer[j]``.
    """

    def __init__(self, outer, facets, axis='y', u_axis='x', v_axis='z', winding='cw_outward'):
        if axis not in _AXES:
            raise ValueError('axis must be x / y / z')
        eu, ev, ea = _AXES[axis]
        if axis == 'x' and (u_axis, v_axis) != ('y', 'z'):
            raise ValueError('axis=x implies u_axis=y, v_axis=z')
        if axis == 'y' and (u_axis, v_axis) != ('x', 'z'):
            raise ValueError('axis=y implies u_axis=x, v_axis=z')
        if axis == 'z' and (u_axis, v_axis) != ('x', 'y'):
            raise ValueError('axis=z implies u_axis=x, v_axis=y')
        if winding not in ('cw_outward', 'ccw_outward'):
            raise ValueError('winding must be cw_outward / ccw_outward')
        self.outer = [tuple(float(c) for c in p) for p in outer]
        self.facets = dict(facets)
        self.axis = axis
        self.eu = eu
        self.ev = ev
        self.ea = ea
        self.winding = winding
        # a clockwise loop already has (-dv, du) pointing out; ccw needs the flip
        self._ns = 1.0 if winding == 'cw_outward' else -1.0

    # ---------------------------------------------------------------- winding
    def signed_area2(self):
        """Twice the signed area of the loop (positive = counter-clockwise)."""
        n = len(self.outer)
        return sum(
            self.outer[i][0] * self.outer[(i + 1) % n][1] - self.outer[(i + 1) % n][0] * self.outer[i][1]
            for i in range(n)
        )

    def winding_ok(self):
        """True when the loop is wound the way ``winding`` claims."""
        a2 = self.signed_area2()
        return (a2 < 0) if self.winding == 'cw_outward' else (a2 > 0)

    # ---------------------------------------------------------------- facets
    def edge(self, facet):
        """(a, b, length, outward normal) of one facet."""
        i, j = self.facets[facet]
        a, b = self.outer[i], self.outer[j]
        du, dv = b[0] - a[0], b[1] - a[1]
        L = math.hypot(du, dv) or 1e-9
        return a, b, L, (self._ns * (-dv / L), self._ns * (du / L))

    def at(self, facet, t, depth=0.0):
        """Point at parameter ``t`` in [0, 1] on ``facet``, pushed ``depth`` inward.

        Returns ``(u, v, nu, nv)`` where the normal is the outward facet normal.
        """
        i, j = self.facets[facet]
        a, b = self.outer[i], self.outer[j]
        du, dv = b[0] - a[0], b[1] - a[1]
        L = math.hypot(du, dv) or 1e-9
        nu, nv = self._ns * (-dv / L), self._ns * (du / L)
        return (a[0] + du * t - nu * depth, a[1] + dv * t - nv * depth, nu, nv)

    def param(self, facet, value, coord='v'):
        """Parameter of a world coordinate on a facet (0 when the facet is flat in it)."""
        i, j = self.facets[facet]
        a, b = self.outer[i], self.outer[j]
        k = 1 if coord == 'v' else 0
        d = b[k] - a[k]
        if abs(d) < 1e-9:
            return 0.0
        return (value - a[k]) / d

    def tangent(self, facet):
        """Unit tangent of a facet, in (u, v)."""
        a, b, L, _ = self.edge(facet)
        return ((b[0] - a[0]) / L, (b[1] - a[1]) / L)

    # ---------------------------------------------------------------- derivatives
    def offset(self, d):
        """Offset the whole loop by ``d`` along ``(dv, -du)`` (inside for cw loops)."""
        return offset_path(self.outer, d)

    def band(self, facet, v0, v1, d0, d1):
        """Quad on ``facet`` between two ``v`` values and two inward depths."""
        t0 = self.param(facet, v0, 'v')
        t1 = self.param(facet, v1, 'v')
        a = self.at(facet, t0, d0)
        b = self.at(facet, t1, d0)
        c = self.at(facet, t1, d1)
        e = self.at(facet, t0, d1)
        return [(a[0], a[1]), (b[0], b[1]), (c[0], c[1]), (e[0], e[1])]

    def path_of(self, facets, v0=None, v1=None):
        """Chained outer-surface polyline over ``facets``, optionally clipped to ``v0..v1``.

        Facets are chained while each one starts where the previous ended; a
        facet that does not continue the chain starts a new chain from itself.
        That is the source behaviour and it is what makes ``[f1, f2, f3]`` and
        ``[f2, f1]`` give very different paths -- pass them in walking order.
        """
        idx = []
        for f in facets:
            i, j = self.facets[f]
            if idx and idx[-1] == i:
                idx.append(j)
            else:
                idx = [i, j]
        pts = [self.outer[k] for k in idx]
        if v0 is not None or v1 is not None:
            pts = clip_path_z(pts, v0, v1)
        return pts

    # ---------------------------------------------------------------- placement
    def place_on(self, facet, s, v=None, t=None, depth=0.0):
        """Frame of a part sitting on ``facet`` at along-axis position ``s``.

        ``v`` (world coordinate) or ``t`` (facet parameter) picks the spot.
        Local axes: ``Z`` = outward facet normal, ``X`` = the along axis,
        ``Y = Z x X``.  Returns 16 floats, row-major.
        """
        tt = self.param(facet, v, 'v') if t is None else t
        u, vv, nu, nv = self.at(facet, tt, depth)
        Z = (nu * self.eu[0] + nv * self.ev[0],
             nu * self.eu[1] + nv * self.ev[1],
             nu * self.eu[2] + nv * self.ev[2])
        X = self.ea
        Y = (Z[1] * X[2] - Z[2] * X[1], Z[2] * X[0] - Z[0] * X[2], Z[0] * X[1] - Z[1] * X[0])
        T = (u * self.eu[0] + vv * self.ev[0] + float(s) * self.ea[0],
             u * self.eu[1] + vv * self.ev[1] + float(s) * self.ea[1],
             u * self.eu[2] + vv * self.ev[2] + float(s) * self.ea[2])
        # columns are X, Y, Z; stored row-major
        return (X[0], Y[0], Z[0], T[0],
                X[1], Y[1], Z[1], T[1],
                X[2], Y[2], Z[2], T[2],
                0.0, 0.0, 0.0, 1.0)


# ---------------------------------------------------------------- selftest
def _rect_section():
    """A 4 x 2 rectangle, clockwise in (u, v) so normals point out."""
    outer = [(0.0, 0.0), (0.0, 2.0), (4.0, 2.0), (4.0, 0.0)]
    facets = {'left': (0, 1), 'top': (1, 2), 'right': (2, 3), 'bottom': (3, 0)}
    return ConstantSection(outer, facets)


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

    s = _rect_section()
    check('winding ok', s.winding_ok())
    check('area2 negative', abs(s.signed_area2() + 16.0) < 1e-12, '%.3f' % s.signed_area2())

    p = s.at('right', 0.5)
    check('at right', abs(p[0] - 4.0) < 1e-12 and abs(p[1] - 1.0) < 1e-12, str(p))
    check('normal right', abs(p[2] - 1.0) < 1e-12 and abs(p[3]) < 1e-12, str(p[2:]))
    pb = s.at('bottom', 0.5)
    check('normal bottom', abs(pb[2]) < 1e-12 and abs(pb[3] + 1.0) < 1e-12, str(pb[2:]))
    pl = s.at('left', 0.5)
    check('normal left', abs(pl[2] + 1.0) < 1e-12, str(pl[2:]))
    pt = s.at('top', 0.5)
    check('normal top', abs(pt[3] - 1.0) < 1e-12, str(pt[2:]))

    pin = s.at('right', 0.5, depth=0.25)
    check('at depth inward', abs(pin[0] - 3.75) < 1e-12, str(pin))
    check('at t extrapolates', abs(s.at('right', 2.0)[1] + 2.0) < 1e-12, str(s.at('right', 2.0)))

    check('param v', abs(s.param('right', 1.5, 'v') - 0.25) < 1e-12, str(s.param('right', 1.5, 'v')))
    check('param flat', s.param('bottom', 7.0, 'v') == 0.0)
    check('param u', abs(s.param('top', 3.0, 'u') - 0.75) < 1e-12)

    tg = s.tangent('top')
    check('tangent', abs(tg[0] - 1.0) < 1e-12 and abs(tg[1]) < 1e-12, str(tg))

    band = s.band('right', 0.5, 1.5, 0.0, 0.2)
    check('band quad', len(band) == 4 and abs(band[0][1] - 0.5) < 1e-12 and abs(band[2][0] - 3.8) < 1e-12, str(band))

    # walking order matters: right -> top -> left chains, mixed order restarts
    path = s.path_of(['right', 'bottom', 'left'])
    check('path_of chain', len(path) == 4 and path[0] == (4.0, 2.0) and path[-1] == (0.0, 2.0), str(path))
    restarted = s.path_of(['right', 'left'])
    check('path_of restarts on gap', len(restarted) == 2, str(restarted))
    clipped = s.path_of(['right', 'bottom', 'left'], 0.5, 1.5)
    check('path_of clip count', len(clipped) == 4, str(clipped))
    check('path_of clip range', all(0.5 - 1e-9 <= q[1] <= 1.5 + 1e-9 for q in clipped), str(clipped))

    off = s.offset(0.1)
    check('offset inward for cw', abs(off[0][0] - 0.1) < 1e-12, str(off[0]))

    m = s.place_on('right', 3.0, v=1.0)
    check('place_on len', len(m) == 16)
    X = (m[0], m[4], m[8])
    Y = (m[1], m[5], m[9])
    Z = (m[2], m[6], m[10])
    T = (m[3], m[7], m[11])
    check('place_on translation', abs(T[0] - 4.0) < 1e-12 and abs(T[1] - 3.0) < 1e-12 and abs(T[2] - 1.0) < 1e-12, str(T))
    check('place_on Z outward', abs(Z[0] - 1.0) < 1e-12 and abs(Z[1]) < 1e-12 and abs(Z[2]) < 1e-12, str(Z))
    check('place_on X along axis', abs(X[0]) < 1e-12 and abs(X[1] - 1.0) < 1e-12 and abs(X[2]) < 1e-12, str(X))
    check('place_on Y = Z x X', abs(Y[0]) < 1e-12 and abs(Y[1]) < 1e-12 and abs(Y[2] - 1.0) < 1e-12, str(Y))
    check('place_on orthonormal',
          abs(X[0] * Y[0] + X[1] * Y[1] + X[2] * Y[2]) < 1e-12
          and abs(X[0] * Z[0] + X[1] * Z[1] + X[2] * Z[2]) < 1e-12
          and abs(Y[0] * Z[0] + Y[1] * Z[1] + Y[2] * Z[2]) < 1e-12)
    check('place_on last row', m[12:16] == (0.0, 0.0, 0.0, 1.0))

    m2 = s.place_on('top', 2.5, t=0.25, depth=0.1)
    check('place_on t/depth', abs(m2[3] - 1.0) < 1e-12 and abs(m2[7] - 2.5) < 1e-12 and abs(m2[11] - 1.9) < 1e-12,
          str((m2[3], m2[7], m2[11])))

    # a real wall section: 0.2 thick, 3 tall, counter-clockwise
    wl = [(0.0, 0.0), (0.2, 0.0), (0.2, 3.0), (0.0, 3.0)]
    wall = ConstantSection(wl, {'left': (3, 0)}, winding='ccw_outward')
    check('wall winding', wall.winding_ok())
    check('wall normal ccw', abs(wall.at('left', 0.5)[2] + 1.0) < 1e-12, str(wall.at('left', 0.5)[2:]))
    check('wall normal cw flip', abs(ConstantSection(wl, {'left': (3, 0)}).at('left', 0.5)[2] - 1.0) < 1e-12)

    raised = 0
    for bad_args in (dict(axis='w'), dict(axis='x', u_axis='x', v_axis='z'), dict(winding='ccw')):
        try:
            ConstantSection([(0.0, 0.0), (1.0, 0.0), (1.0, 1.0)], {'a': (0, 1)}, **bad_args)
        except ValueError:
            raised += 1
    check('bad args raise', raised == 3, str(raised))

    missing = False
    try:
        s.at('nope', 0.5)
    except KeyError:
        missing = True
    check('missing facet raises', missing)

    total = ok + len(bad)
    print('[self-test] sectionkit: %d/%d pass' % (ok, total))
    if bad:
        print('[self-test] failing: ' + ', '.join(bad))
    return ok, len(bad)


if __name__ == '__main__':
    if '--selftest' in sys.argv:
        p, f = selftest(verbose='--verbose' in sys.argv)
        sys.exit(0 if f == 0 else 1)
    print(__doc__)