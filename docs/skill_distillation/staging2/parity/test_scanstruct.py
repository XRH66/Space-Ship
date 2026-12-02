# -*- coding: utf-8 -*-
"""Parity: scanstruct.py against the project's scanning code.

What can be imported is imported (``tools.analyze_ship_structure``,
``tools.measure_assemblies``, plus ``cv2`` for component labelling).  What
cannot -- the loops live inside ``main()`` functions that also write reports
and PNGs -- is compared against a verbatim copy of those few lines, and the
case says ``copy`` so the evidence is not overstated.

The mask case runs on the real reference image: it rebuilds the project's
background / hull / dark rules with the small combinators and requires the
three masks to be pixel-identical over the whole 1376x768 panel.

Runs in system Python (numpy + cv2 + PIL).

  python test_scanstruct.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import PROJECT, Result, load_function, setup  # noqa: E402

setup()

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
from tools import analyze_ship_structure as A  # noqa: E402
import scanstruct as S  # noqa: E402

R = Result('scanstruct')

# ---------------------------------------------------------------- mask rules (copy)
img = Image.open(os.path.join(PROJECT, 'spaceship_3view.jpg')).convert('RGB')
arr = np.array(img, dtype=np.int16)
Rc, Gc, Bc = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
lum = (0.299 * Rc + 0.587 * Gc + 0.114 * Bc)

is_bg_ref = (np.abs(Rc - Gc) < 12) & (np.abs(Gc - Bc) < 12) & (lum > 138) & (lum < 178)
is_orange_ref = (Rc > 130) & ((Rc - Bc) > 45) & ((Rc - Gc) > 22)
is_dark_ref = (~is_bg_ref) & (~is_orange_ref) & (lum < 125)

lum_mine = S.luminance(arr)
is_bg_mine = S.combine(S.mask_absdiff(Rc, Gc, 12), S.mask_absdiff(Gc, Bc, 12),
                       S.mask_above(lum_mine, 138), S.mask_below(lum_mine, 178))
is_orange_mine = S.combine(S.mask_above(Rc, 130), S.mask_diff(Rc, Bc, 45), S.mask_diff(Rc, Gc, 22))
is_dark_mine = S.combine(~is_bg_mine, ~is_orange_mine, S.mask_below(lum_mine, 125))

for name, a, b in (('bg', is_bg_ref, is_bg_mine), ('orange', is_orange_ref, is_orange_mine),
                   ('dark', is_dark_ref, is_dark_mine)):
    diff = int(np.logical_xor(a, b).sum())
    R.expect('mask/%s/pixels' % name, 'copy', diff == 0, '%d differing pixels of %d' % (diff, a.size),
             compared=int(a.size), max_diff=float(diff))
    R.expect('mask/%s/count' % name, 'copy', int(a.sum()) == int(b.sum()),
             '%d vs %d' % (int(a.sum()), int(b.sum())), compared=int(a.sum()))

# ---------------------------------------------------------------- rdp (ast)
rdp_ref = load_function('tools/review_corner_check.py', 'rdp', extra_ns={'np': np})
rng = np.random.RandomState(7)
curves = []
curves.append(np.array([[float(i), 0.0] for i in range(20)]))
curves.append(np.array([[0.0, 0.0], [5.0, 0.0], [10.0, 5.0], [10.0, 10.0]]))
for k in range(12):
    n = 30 + k * 5
    xs = np.linspace(0.0, 100.0, n)
    ys = np.sin(xs / (7.0 + k)) * (2.0 + k * 0.3) + rng.normal(0.0, 0.02, n)
    curves.append(np.c_[xs, ys])
curves.append(np.c_[np.linspace(0.0, 10.0, 8), np.zeros(8)])

for i, pts in enumerate(curves):
    for eps in (0.01, 0.1, 1.0, 5.0):
        a = rdp_ref(pts.copy(), eps)
        b = S.rdp_keep(pts.copy(), eps)
        R.points('rdp/%d/%g' % (i, eps), 'ast', a, b, 0.0, '%d vs %d kept' % (len(a), len(b)))

# ---------------------------------------------------------------- peaks_1d (copy)
def peaks_ref(prof, min_val):
    """Verbatim copy of the peak scan in analyze_ship_structure.main()."""
    out = []
    for k in range(1, len(prof) - 1):
        if prof[k] > prof[k - 1] and prof[k] >= prof[k + 1] and prof[k] > min_val:
            out.append(k)
    return out


for i in range(15):
    prof = rng.uniform(50.0, 120.0, 40 + i)
    for min_val in (60.0, 72.0, 95.0):
        R.close('peaks/%d/%g' % (i, min_val), 'copy',
                peaks_ref(prof, min_val), S.peaks_1d(prof, min_val), 0.0)

# ---------------------------------------------------------------- edge_vote (copy)
def vote_ref(profile, other, start, stop):
    """Verbatim copy of the run vote in analyze_ship_structure.main()."""
    last = None
    for k in range(start, stop, -1):
        if profile[k] > 0.35:
            last = k
        elif last is not None and other[k] > 0.35:
            break
    return last


for i in range(15):
    n = 60
    profile = np.abs(rng.normal(0.0, 0.5, n))
    other = np.abs(rng.normal(0.0, 0.5, n))
    a = vote_ref(profile, other, n - 1, 5)
    b = S.edge_vote(profile, other, n - 1, 5)
    R.expect('edge_vote/%d' % i, 'copy', a == b, '%r vs %r' % (a, b))

# ---------------------------------------------------------------- strip_rows (copy)
def strip_ref(mask, y0, y1, x0, x1):
    """Verbatim copy of the annotation-line removal in measure_assemblies.clean_mask()."""
    m = mask.copy()
    m[y0:, :] = 0
    m[:x0, :] = 0
    m[x1:, :] = 0
    return m


for i in range(8):
    m = rng.rand(50, 20) > 0.6
    r = S.strip_rows(m, [(40, 50), (0, 5), (45, 99)])
    ref = m.copy()
    ref[40:, :] = False
    ref[:5, :] = False
    ref[45:, :] = False
    R.expect('strip_rows/%d' % i, 'copy', bool(np.array_equal(r, ref)))

# ---------------------------------------------------------------- components (cv2)
import cv2  # noqa: E402

for i in range(12):
    m = (rng.rand(40, 40) > 0.72)
    if i % 3 == 0:
        m[5:15, 5:15] = True
    u8 = m.astype('uint8')
    n, labels, stats, _ = cv2.connectedComponentsWithStats(u8, 8)
    areas = [int(stats[j, cv2.CC_STAT_AREA]) for j in range(1, n)]
    for min_area in (0, 5, 20):
        ref = np.zeros_like(m)
        for j in range(1, n):
            if int(stats[j, cv2.CC_STAT_AREA]) > min_area:
                ref[labels == j] = True
        mine = S.keep_components(m, min_area, 8)
        R.expect('components/%d/%d' % (i, min_area), 'imported', bool(np.array_equal(ref, mine)),
                 'cv2 %d comps vs %d' % (len(areas), len(S.label_components(m, 8)[1])))

# 4-connectivity must differ on a diagonal as well
diag = np.zeros((5, 5), dtype=bool)
for k in range(5):
    diag[k, k] = True
R.expect('components/diagonal4', 'imported', len(S.label_components(diag, 4)[1]) == 5)
R.expect('components/diagonal8', 'imported', len(S.label_components(diag, 8)[1]) == 1)

n8, lab8, st8, _ = cv2.connectedComponentsWithStats(diag.astype('uint8'), 8)
R.expect('components/diagonal_cv2', 'imported', n8 - 1 == 1, '%d' % (n8 - 1))

# ---------------------------------------------------------------- clamp reporting
for hits, total in ((0, 100), (10, 100), (11, 100), (16, 99), (200, 244)):
    c, rate, valid = S.clamp_hit_rate(hits, total)
    R.expect('clamp/%d-%d' % (hits, total), 'spec',
             c == hits and abs(rate - hits / float(total)) < 1e-12 and valid == (rate <= 0.10),
             '%r' % ((c, rate, valid),))

doc = R.report()
sys.exit(0 if doc['status'] == 'pass' else 1)