# -*- coding: utf-8 -*-
"""scanstruct.py -- turning a reference image into numbers you can defend.

A contour reading is only as good as the three things behind it: the mask that
separated object from background, the scan that found the edge, and the
reduction that turned an edge into a vertex.  Each of those has a way of
quietly inventing structure:

* a mask that swallowed an annotation line (a two-pixel rule across the whole
  panel becomes part of the silhouette);
* an edge scan whose search window ends inside the object, so the 'edge' is the
  window's own boundary;
* a clamp that fires on a third of the columns, so the 'shelf' it reports is
  the clamp's shape, not the object's.

``clamp_hit_rate`` exists so the third one is impossible to miss: it returns
the hit count, the rate and whether the rate is under the limit, and callers
are expected to void the fit when it is not.

Functions are deliberately small and composable -- masks in, arrays out, no
plotting, no file IO.  ``column_edges`` / ``edge_vote`` / ``peaks_1d`` walk one
axis of a mask or a profile; ``rdp_keep`` reduces an ordered point list to the
corners that survive a perpendicular-distance tolerance.

Run ``python -B scanstruct.py --selftest``.
"""
import sys

import numpy as np

__all__ = [
    "luminance", "mask_band", "mask_above", "mask_below", "mask_diff", "mask_absdiff",
    "combine", "strip_rows", "label_components", "keep_components",
    "column_edges", "edge_vote", "peaks_1d", "rdp_keep", "clamp_hit_rate",
]


def luminance(rgb, weights=(0.299, 0.587, 0.114)):
    """Rec.601 luminance of an ``(h, w, 3)`` array."""
    a = np.asarray(rgb, dtype=np.float64)
    if a.ndim != 3 or a.shape[2] < 3:
        raise ValueError('luminance needs an (h, w, 3) array')
    return weights[0] * a[:, :, 0] + weights[1] * a[:, :, 1] + weights[2] * a[:, :, 2]


def mask_band(values, lo=None, hi=None):
    """Mask of values inside ``[lo, hi]``; either end may be ``None``."""
    v = np.asarray(values)
    m = np.ones(v.shape, dtype=bool)
    if lo is not None:
        m &= v >= lo
    if hi is not None:
        m &= v <= hi
    return m


def mask_above(values, th):
    return np.asarray(values) > th


def mask_below(values, th):
    return np.asarray(values) < th


def mask_absdiff(a, b, th):
    """``|a - b| < th`` (symmetric channel difference)."""
    return np.abs(np.asarray(a, dtype=np.float64) - np.asarray(b, dtype=np.float64)) < th


def mask_diff(a, b, th):
    """``a - b > th`` (channel separation, e.g. 'this is warmer than that')."""
    return (np.asarray(a, dtype=np.float64) - np.asarray(b, dtype=np.float64)) > th


def combine(*masks, mode='and'):
    """Combine masks with ``and`` / ``or``; a single mask passes through."""
    if not masks:
        raise ValueError('combine needs at least one mask')
    out = np.array(masks[0], dtype=bool, copy=True)
    for m in masks[1:]:
        if mode == 'and':
            out &= np.asarray(m, dtype=bool)
        elif mode == 'or':
            out |= np.asarray(m, dtype=bool)
        else:
            raise ValueError("mode must be 'and' or 'or'")
    return out


def strip_rows(mask, ranges):
    """Zero out half-open row ranges ``[(r0, r1), ...]`` (annotation bands)."""
    m = np.array(mask, dtype=bool, copy=True)
    h = m.shape[0]
    for r0, r1 in ranges:
        a = max(0, int(r0))
        b = min(h, int(r1))
        if b > a:
            m[a:b, :] = False
    return m


def label_components(mask, connectivity=8):
    """Connected components of a 2-D mask.

    Returns ``(labels, comps)``: ``labels`` is int32 with 0 for background and
    1..n for components (scan order); ``comps`` is a list of
    ``{'id', 'n', 'bbox': (x0, y0, x1, y1)}`` with ``x1``/``y1`` exclusive.
    """
    m = np.asarray(mask, dtype=bool)
    if m.ndim != 2:
        raise ValueError('label_components needs a 2-D mask')
    h, w = m.shape
    labels = np.zeros((h, w), dtype=np.int32)
    if connectivity == 8:
        nbrs = ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1))
    elif connectivity == 4:
        nbrs = ((-1, 0), (0, -1), (0, 1), (1, 0))
    else:
        raise ValueError('connectivity must be 4 or 8')
    comps = []
    cur = 0
    ys, xs = np.nonzero(m)
    for y0, x0 in zip(ys.tolist(), xs.tolist()):
        if labels[y0, x0]:
            continue
        cur += 1
        stack = [(y0, x0)]
        labels[y0, x0] = cur
        n = 0
        bx0 = bx1 = x0
        by0 = by1 = y0
        while stack:
            y, x = stack.pop()
            n += 1
            if x < bx0:
                bx0 = x
            if x > bx1:
                bx1 = x
            if y < by0:
                by0 = y
            if y > by1:
                by1 = y
            for dy, dx in nbrs:
                yy, xx = y + dy, x + dx
                if 0 <= yy < h and 0 <= xx < w and m[yy, xx] and not labels[yy, xx]:
                    labels[yy, xx] = cur
                    stack.append((yy, xx))
        comps.append({'id': cur, 'n': n, 'bbox': (bx0, by0, bx1 + 1, by1 + 1)})
    return labels, comps


def keep_components(mask, min_area, connectivity=8):
    """Drop components of ``min_area`` pixels or fewer (area filter, not opening)."""
    labels, comps = label_components(mask, connectivity)
    keep = np.zeros(labels.shape, dtype=bool)
    for c in comps:
        if c['n'] > min_area:
            keep |= labels == c['id']
    return keep


def column_edges(mask, edge='first', cols=None):
    """Row index of the first/last foreground pixel per column, -1 if none."""
    m = np.asarray(mask, dtype=bool)
    if m.ndim != 2:
        raise ValueError('column_edges needs a 2-D mask')
    h, w = m.shape
    idx = np.full(w, -1, dtype=np.int32)
    rng = range(w) if cols is None else cols
    for x in rng:
        col = np.flatnonzero(m[:, x]) if edge == 'first' else None
        if col is not None:
            if len(col):
                idx[x] = int(col[0])
            continue
        col = np.flatnonzero(m[:, x])
        if len(col):
            idx[x] = int(col[-1])
        elif edge not in ('first', 'last'):
            raise ValueError("edge must be 'first' or 'last'")
    return idx


def edge_vote(profile, gate, start, stop, th=0.35, gate_th=0.35, step=-1):
    """Walk a 1-D profile and return the last index above ``th``.

    ``gate`` is a second profile (the object the edge belongs to).  The walk
    stops as soon as it has recorded a hit and then crosses back into ``gate``
    -- i.e. it finds the outermost run that faces the gap, not just any pixel
    above threshold.  Returns ``None`` when nothing was found.
    """
    p = np.asarray(profile, dtype=np.float64)
    g = np.asarray(gate, dtype=np.float64)
    if p.shape != g.shape:
        raise ValueError('profile and gate must have the same shape')
    idx = range(start, stop, step)
    found = None
    for k in idx:
        if p[k] > th:
            found = k
        elif found is not None and g[k] > gate_th:
            break
    return found


def peaks_1d(profile, min_val, min_sep=1):
    """Strict local maxima above ``min_val`` (plateau keeps its first index)."""
    p = np.asarray(profile, dtype=np.float64)
    out = []
    for k in range(1, len(p) - 1):
        if p[k] > p[k - 1] and p[k] >= p[k + 1] and p[k] > min_val:
            if out and (k - out[-1]) < min_sep:
                if p[k] > p[out[-1]]:
                    out[-1] = k
                continue
            out.append(k)
    return out


def rdp_keep(pts, eps):
    """Ramer-Douglas-Peucker corners of an ordered ``(n, 2)`` point list.

    The tolerance is a perpendicular distance to the chord, in the same units
    as the points.  Returned points are the surviving vertices in order, which
    is what you want to write into a specification: corners, not a radius.
    """
    P = np.asarray(pts, dtype=np.float64)
    if P.ndim != 2 or P.shape[1] != 2:
        raise ValueError('rdp_keep needs an (n, 2) array')
    n = len(P)
    if n < 3:
        return P.copy()
    keep = np.zeros(n, dtype=bool)
    keep[0] = keep[-1] = True
    stack = [(0, n - 1)]
    while stack:
        i, j = stack.pop()
        if j <= i + 1:
            continue
        s = P[i]
        e = P[j]
        v = e - s
        norm = np.hypot(v[0], v[1]) or 1.0
        seg = P[i + 1:j]
        d = np.abs(v[0] * (seg[:, 1] - s[1]) - v[1] * (seg[:, 0] - s[0])) / norm
        if d.size == 0:
            continue
        k = int(np.argmax(d))
        if d[k] > eps:
            keep[i + 1 + k] = True
            stack.append((i, i + 1 + k))
            stack.append((i + 1 + k, j))
    return P[keep]


def clamp_hit_rate(hits, total, limit=0.10):
    """The honesty check for a window/clamp/filter.

    Returns ``(count, rate, valid)``.  ``valid`` is False when the constraint
    fired on more than ``limit`` of the samples, in which case the fit that
    used it is void -- the constraint shaped the data instead of selecting it.
    """
    total = int(total)
    count = int(hits)
    if total <= 0:
        return count, 0.0, True
    rate = count / float(total)
    return count, rate, rate <= limit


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

    rgb = np.zeros((2, 2, 3), dtype=np.float64)
    rgb[:] = (100.0, 150.0, 200.0)
    check('luminance', abs(luminance(rgb)[0, 0] - (0.299 * 100 + 0.587 * 150 + 0.114 * 200)) < 1e-9)
    raised = False
    try:
        luminance(np.zeros((2, 2)))
    except ValueError:
        raised = True
    check('luminance shape raises', raised)

    v = np.array([[0.0, 0.5, 1.0], [1.5, 2.0, 2.5]])
    check('mask_band', mask_band(v, 0.5, 2.0).tolist() == [[False, True, True], [True, True, False]])
    check('mask_band open end', mask_band(v, lo=1.0).tolist() == [[False, False, True], [True, True, True]])
    check('mask_above', mask_above(v, 1.0).tolist() == [[False, False, False], [True, True, True]])
    check('mask_below', mask_below(v, 0.5).tolist() == [[True, False, False], [False, False, False]])
    check('mask_diff', mask_diff(np.array([[10.0, 0.0]]), np.array([[0.0, 0.0]]), 5.0).tolist() == [[True, False]])
    check('combine and', combine(v > 0.4, v < 2.0).tolist() == [[False, True, True], [True, False, False]])
    check('combine or', combine(v > 2.0, v < 0.6, mode='or').tolist() == [[True, True, False], [False, False, True]])

    mm = np.zeros((10, 5), dtype=bool)
    mm[2:4, 1:3] = True
    mm[5:6, 4:5] = True
    stripped = strip_rows(mm, [(0, 3), (9, 12)])
    check('strip_rows', not stripped[2, 1] and stripped[3, 1] and stripped[5, 4])
    check('strip_rows copies', mm[2, 1])

    labels, comps = label_components(mm)
    check('labels count', len(comps) == 2, str(len(comps)))
    check('labels ids', sorted(c['id'] for c in comps) == [1, 2])
    check('labels areas', sorted(c['n'] for c in comps) == [1, 4], str([c['n'] for c in comps]))
    check('labels bbox', sorted(c['bbox'] for c in comps) == [(1, 2, 3, 4), (4, 5, 5, 6)],
          str(sorted(c['bbox'] for c in comps)))

    diag = np.zeros((3, 3), dtype=bool)
    diag[0, 0] = diag[1, 1] = diag[2, 2] = True
    check('8-connected', len(label_components(diag, 8)[1]) == 1)
    check('4-connected', len(label_components(diag, 4)[1]) == 3)

    kept = keep_components(mm, 1)
    check('keep_components', kept.sum() == 4 and not kept[5, 4])
    check('keep_components keeps all', keep_components(mm, 0).sum() == mm.sum())

    mask = np.zeros((6, 4), dtype=bool)
    mask[1:3, 0] = True
    mask[4:6, 3] = True
    first = column_edges(mask, 'first')
    last = column_edges(mask, 'last')
    check('column_edges first', first.tolist() == [1, -1, -1, 4], str(first.tolist()))
    check('column_edges last', last.tolist() == [2, -1, -1, 5], str(last.tolist()))

    prof = np.array([0.0, 0.9, 0.8, 0.1, 0.6, 0.2])
    gate = np.array([0.0, 0.0, 0.0, 0.0, 0.9, 0.0])
    check('edge_vote outermost', edge_vote(prof, gate, 5, 0) == 1, str(edge_vote(prof, gate, 5, 0)))
    prof2 = np.array([0.0, 0.9, 0.1, 0.1, 0.6, 0.2])
    gate2 = np.array([0.0, 0.0, 0.9, 0.0, 0.0, 0.0])
    check('edge_vote stops at gate', edge_vote(prof2, gate2, 5, 0) == 4, str(edge_vote(prof2, gate2, 5, 0)))
    check('edge_vote upward', edge_vote(prof, gate, 0, 6, step=1) == 4, str(edge_vote(prof, gate, 0, 6, step=1)))
    check('edge_vote none', edge_vote(np.zeros(4), np.zeros(4), 3, 0) is None)

    pk = peaks_1d(np.array([0.0, 1.0, 0.0, 2.0, 2.0, 0.0]), 0.5)
    check('peaks_1d', pk == [1, 3], str(pk))
    check('peaks_1d min_val', peaks_1d(np.array([0.0, 0.2, 0.0]), 0.5) == [])
    check('peaks_1d merge', peaks_1d(np.array([0.0, 1.0, 0.0, 2.0, 0.0]), 0.5, min_sep=4) == [3])

    line = np.array([[0.0, 0.0], [1.0, 0.0], [2.0, 0.0], [3.0, 0.0]])
    check('rdp straight', len(rdp_keep(line, 0.1)) == 2, str(len(rdp_keep(line, 0.1))))
    corner = np.array([[0.0, 0.0], [1.0, 0.0], [2.0, 1.0], [2.0, 2.0]])
    keptp = rdp_keep(corner, 0.1)
    check('rdp corner kept', any(abs(p[0] - 1.0) < 1e-9 and abs(p[1]) < 1e-9 for p in keptp), str(keptp))
    check('rdp keeps ends', keptp[0].tolist() == [0.0, 0.0] and keptp[-1].tolist() == [2.0, 2.0])
    check('rdp short input', len(rdp_keep(np.array([[0.0, 0.0], [1.0, 1.0]]), 0.1)) == 2)

    c, r, good = clamp_hit_rate(0, 100)
    check('clamp rate zero', c == 0 and r == 0.0 and good)
    c, r, good = clamp_hit_rate(16, 99)
    check('clamp rate void', c == 16 and abs(r - 16 / 99.0) < 1e-12 and not good, str(r))
    c, r, good = clamp_hit_rate(10, 100)
    check('clamp rate edge', good)
    c, r, good = clamp_hit_rate(11, 100)
    check('clamp rate over', not good)
    check('clamp zero total', clamp_hit_rate(0, 0) == (0, 0.0, True))

    total = ok + len(bad)
    print('[self-test] scanstruct: %d/%d pass' % (ok, total))
    if bad:
        print('[self-test] failing: ' + ', '.join(bad))
    return ok, len(bad)


if __name__ == '__main__':
    if '--selftest' in sys.argv:
        p, f = selftest(verbose='--verbose' in sys.argv)
        sys.exit(0 if f == 0 else 1)
    print(__doc__)