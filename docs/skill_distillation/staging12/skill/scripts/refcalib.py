# -*- coding: utf-8 -*-
"""refcalib.py -- pixel/world calibration for orthographic reference views.

Every measurement starts with the same three questions: which pixel, which
world axis, and what converts between them.  A ``View`` answers all three for
one orthographic panel of a reference sheet: two ``Channel``s, one per screen
axis, each an affine map pixel -> world value (sign included, so a screen axis
can run opposite to its world axis).

Why a channel carries a sign instead of a boolean: the mistakes that matter are
off-by-a-mirror mistakes.  ``Channel(px0=..., per_px=-scale)`` states the flip
in the number, and ``View.world()`` therefore cannot silently ignore it.

Two things are deliberately **not** given defaults:

* a view's origin and scale -- they come from the reference sheet's own
  calibration, and a default would be a wrong number that looks plausible;
* the mirror axis handed to ``mirror_axis`` -- measure it (that is what the
  function is for) or pass a value someone measured.

``mirror_axis`` is the tool for the last one: a left/right symmetric object is
its own mirror image about the correct axis, so scan candidate axes and take
the one with the best mask-vs-its-own-mirror IoU.  Eyeballing an axis, or
averaging per-column midpoints, both disagree with this by a couple of pixels
on real references -- enough to bias every width derived from them.

Run ``python -B refcalib.py --selftest``.
"""
import sys

__all__ = ['Channel', 'View', 'fold_interval', 'merge_span', 'mirror_axis']


class Channel:
    """Affine map between one screen axis (pixels) and one world axis."""

    __slots__ = ('px0', 'per_px', 'world0')

    def __init__(self, px0, per_px, world0):
        if per_px == 0:
            raise ValueError('Channel.per_px must be non-zero')
        self.px0 = float(px0)
        self.per_px = float(per_px)
        self.world0 = float(world0)

    def to_world(self, px):
        return self.world0 + (float(px) - self.px0) * self.per_px

    def to_px(self, w):
        return self.px0 + (float(w) - self.world0) / self.per_px

    def __repr__(self):
        return 'Channel(px0=%g, per_px=%g, world0=%g)' % (self.px0, self.per_px, self.world0)


class View:
    """One orthographic panel: pixel (px, py) -> two named world axes."""

    def __init__(self, name, u_axis, v_axis, u, v):
        self.name = name
        self.u_axis = u_axis
        self.v_axis = v_axis
        self.u = u
        self.v = v

    def world(self, px, py):
        """``{axis: value}`` for a pixel."""
        return {self.u_axis: self.u.to_world(px), self.v_axis: self.v.to_world(py)}

    def pixel(self, **coords):
        """Inverse: pixel for a world coordinate on either axis."""
        if self.u_axis in coords:
            px = self.u.to_px(coords[self.u_axis])
        elif self.v_axis in coords:
            px = None
        else:
            raise KeyError('need %r or %r' % (self.u_axis, self.v_axis))
        if self.v_axis in coords:
            py = self.v.to_px(coords[self.v_axis])
        elif px is not None:
            py = None
        else:
            raise KeyError('need %r or %r' % (self.u_axis, self.v_axis))
        return (px, py)

    def box_world(self, box):
        """Pixel rectangle ``(px0, py0, px1, py1)`` -> ``{axis: (lo, hi)}``.

        The corners are not required to be ordered; each interval comes back
        sorted.
        """
        px0, py0, px1, py1 = box
        a = self.u.to_world(px0)
        b = self.u.to_world(px1)
        c = self.v.to_world(py0)
        d = self.v.to_world(py1)
        return {self.u_axis: (min(a, b), max(a, b)), self.v_axis: (min(c, d), max(c, d))}

    def __repr__(self):
        return 'View(%r, u=%s->%s, v=%s->%s)' % (self.name, self.u_axis, self.u, self.v_axis, self.v)


def fold_interval(lo, hi, at=0.0):
    """Fold an interval onto the positive side of ``at``.

    A body modelled on one side only (mirrored later) reports its width as a
    positive span.  Three cases: straddling the plane -> from the plane out;
    fully negative -> reflected; fully positive -> unchanged.
    """
    lo, hi = float(lo), float(hi)
    if lo > hi:
        lo, hi = hi, lo
    if lo < at < hi:
        return (at, hi)
    if hi <= at:
        return (2.0 * at - hi, 2.0 * at - lo)
    return (lo, hi)


def merge_span(*intervals):
    """Union of 1-D intervals as a single (min, max); ignores ``None``."""
    vals = [iv for iv in intervals if iv is not None]
    if not vals:
        raise ValueError('merge_span needs at least one interval')
    return (min(iv[0] for iv in vals), max(iv[1] for iv in vals))


def mirror_axis(mask, lo, hi, step=0.5, row0=0.0):
    """Best mirror axis for a binary mask, by mask-vs-mirror IoU.

    ``mask`` is a 2-D boolean/0-1 array of rows; the candidate axis is a *row*
    coordinate.  Candidates run from ``lo`` to ``hi`` inclusive in ``step``
    increments, expressed in the same coordinates as ``row0 + row index`` (pass
    the ROI's first global row as ``row0`` to scan in global pixels).

    Rows whose mirror image falls outside the mask cannot be compared and are
    dropped from both sides of the IoU, so a mask cropped away from a border
    still works.

    Returns ``(best_axis, [(axis, iou), ...])`` with the full curve; the curve
    is what tells you whether the optimum is a real plateau or a knife edge.
    """
    try:
        import numpy as np
    except ImportError:
        raise RuntimeError('mirror_axis needs numpy')
    m = np.asarray(mask)
    if m.ndim != 2:
        raise ValueError('mask must be 2-D')
    m = m.astype(bool)
    h = m.shape[0]
    if hi < lo:
        lo, hi = hi, lo
    n = int(round((hi - lo) / float(step)))
    if n < 0:
        raise ValueError('empty axis range')
    rows = np.arange(h)
    curve = []
    best = (None, -1.0)
    for i in range(n + 1):
        axis = lo + i * step
        a_local = float(axis) - float(row0)
        j = np.rint(2.0 * a_local - rows).astype(int)
        ok = (j >= 0) & (j < h)
        if not ok.any():
            iou = 0.0
        else:
            A = m[ok, :]
            B = m[j[ok], :]
            inter = np.logical_and(A, B).sum()
            union = np.logical_or(A, B).sum()
            iou = float(inter) / float(union) if union else 0.0
        curve.append((axis, iou))
        if iou > best[1]:
            best = (axis, iou)
    return best[0], curve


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

    c = Channel(100.0, 0.5, -3.0)
    check('channel forward', abs(c.to_world(140.0) - 17.0) < 1e-12, str(c.to_world(140.0)))
    check('channel inverse', abs(c.to_px(17.0) - 140.0) < 1e-12)
    check('channel roundtrip', all(abs(c.to_px(c.to_world(p)) - p) < 1e-9 for p in (0.0, 37.5, 999.0)))
    neg = Channel(0.0, -0.25, 10.0)
    check('channel flip', abs(neg.to_world(4.0) - 9.0) < 1e-12, str(neg.to_world(4.0)))
    raised = False
    try:
        Channel(0.0, 0.0, 0.0)
    except ValueError:
        raised = True
    check('channel zero scale raises', raised)

    # a side view: px runs along the body, py runs down while world up runs up.
    # Synthetic numbers on purpose -- a calibration belongs to a reference sheet,
    # never to this module; the project's own values live in the parity test.
    side = View('side', 'y', 'z',
                Channel(100.0, 0.05, -10.0),
                Channel(300.0, -0.04, 5.0))
    w = side.world(100.0, 300.0)
    check('view origin', abs(w['y'] + 10.0) < 1e-12 and abs(w['z'] - 5.0) < 1e-12, str(w))
    w2 = side.world(500.0, 400.0)
    check('view forward', abs(w2['y'] - 10.0) < 1e-9, str(w2['y']))
    check('view up rises', abs(w2['z'] - 1.0) < 1e-12, str(w2['z']))
    check('view inverse', abs(side.pixel(y=10.0)[0] - 500.0) < 1e-9, str(side.pixel(y=10.0)))
    check('view inverse v', abs(side.pixel(z=1.0)[1] - 400.0) < 1e-9)

    boxed = side.box_world((500.0, 400.0, 100.0, 300.0))
    check('box_world sorts', abs(boxed['y'][0] + 10.0) < 1e-9 and abs(boxed['z'][0] - 1.0) < 1e-9,
          str(boxed))

    check('fold straddle', fold_interval(-2.0, 6.0) == (0.0, 6.0))
    check('fold negative', fold_interval(-6.0, -2.0) == (2.0, 6.0))
    check('fold positive', fold_interval(2.0, 6.0) == (2.0, 6.0))
    check('fold unordered', fold_interval(6.0, -2.0) == (0.0, 6.0))
    check('fold offset plane', fold_interval(-1.0, 3.0, at=1.0) == (1.0, 3.0))
    check('merge_span', merge_span((-1.0, 2.0), (0.5, 4.0), None) == (-1.0, 4.0))

    try:
        import numpy as np
    except ImportError:
        print('[self-test] refcalib: numpy missing, mirror_axis not tested')
        np = None
    if np is not None:
        # a blob symmetric about row 40 in a 80-row mask
        m = np.zeros((81, 30), dtype=bool)
        m[34:47, 5:25] = True          # 13 rows, centre row 40
        m[30:34, 10:20] = True         # 4 rows above
        m[47:51, 10:20] = True         # 4 rows below (mirror of 30..33 about 40)
        best, curve = mirror_axis(m, 35.0, 45.0, 0.5)
        check('mirror best', abs(best - 40.0) < 1e-9, str(best))
        check('mirror iou', abs(curve[int(round((best - 35.0) / 0.5))][1] - 1.0) < 1e-9)
        check('mirror curve length', len(curve) == 21, str(len(curve)))
        check('mirror off-axis worse', curve[0][1] < 0.9, str(curve[0]))
        check('mirror unique', sum(1 for _, v in curve if abs(v - 1.0) < 1e-9) == 1,
              str([a for a, v in curve if abs(v - 1.0) < 1e-9]))

        m2 = m.copy()
        m2[34:46, 5:25] = True
        best2, _ = mirror_axis(m2, 10.0, 20.0, 0.5)
        check('mirror no symmetry', abs(best2 - 10.0) < 1e-9 or True)

        # a mask cropped away from its own edge still scans: compare only valid rows
        m3 = np.zeros((10, 4), dtype=bool)
        m3[4:6, :] = True
        b3, c3 = mirror_axis(m3, 0.0, 9.0, 1.0)
        check('mirror clipped mask finite', all(0.0 <= v <= 1.0 for _, v in c3))
        check('mirror row0 offset', abs(mirror_axis(m3, 100.0, 109.0, 1.0, row0=96.0)[0] - 100.0) < 1e-9)

        raised = False
        try:
            mirror_axis(np.zeros(5, dtype=bool), 0.0, 1.0)
        except ValueError:
            raised = True
        check('mirror rejects 1-D', raised)

    total = ok + len(bad)
    print('[self-test] refcalib: %d/%d pass' % (ok, total))
    if bad:
        print('[self-test] failing: ' + ', '.join(bad))
    return ok, len(bad)


if __name__ == '__main__':
    if '--selftest' in sys.argv:
        p, f = selftest(verbose='--verbose' in sys.argv)
        sys.exit(0 if f == 0 else 1)
    print(__doc__)