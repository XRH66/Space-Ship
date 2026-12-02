# -*- coding: utf-8 -*-
"""Parity: polyline.py against modules/ship_kit.py (imported read-only).

Same rules as test_poly2d.py: pure float arithmetic on both sides, tolerance 0.
``seg_dist`` is compared against the kit's private ``_seg_dist_pt`` (the
function that ``clip_path_z`` uses internally, so it is the same arithmetic).

  blender -b --factory-startup --python test_polyline.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Result, setup  # noqa: E402

setup()

import ship_kit as K  # noqa: E402
import polyline as PL  # noqa: E402

R = Result('polyline')

# ---------------------------------------------------------------- seg_dist
pts = [(0.0, 0.0), (0.3, 0.7), (-1.5, 2.0), (10.0, -3.0)]
segs = [((0.0, 0.0), (1.0, 0.0)), ((0.0, 0.0), (0.0, 1.0)), ((-1.0, -1.0), (1.0, 1.0)),
        ((2.0, 2.0), (2.0, 2.0)), ((5.0, 0.0), (5.0, 10.0))]
for i, p in enumerate(pts):
    for j, (a, b) in enumerate(segs):
        R.close('seg_dist/%d/%d' % (i, j), 'imported', [K._seg_dist_pt(p, a, b)], [PL.seg_dist(p, a, b)], 0.0)

# ---------------------------------------------------------------- offset_path
paths = [
    [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0)],
    [(0.0, 0.0), (2.0, 0.0), (2.0, 1.0), (0.0, 1.0)],
    [(0.0, 0.0), (1.0, 1.0), (2.0, 0.0)],
    [(0.0, 0.0), (1.0, 0.2), (2.0, 0.0), (3.0, 0.2)],
    [(0.0, 0.0), (0.0, 1.0)],
    [(0.0, 0.0)],
    [(0.0, 0.0), (1.0, 0.0), (0.0, 0.0)],
    [(0.0, 0.0), (10.0, 0.0), (10.0, 0.02), (20.0, 0.02)],
    [(-3.0, 2.0), (-1.5, 3.5), (0.0, 2.0), (1.5, 3.5), (3.0, 2.0)],
]
for i, path in enumerate(paths):
    for t in (0.1, -0.05, 0.0, 1.25):
        R.points('offset_path/%d/%g' % (i, t), 'imported',
                 K.offset_path(path, t), PL.offset_path(path, t), 0.0)

# ---------------------------------------------------------------- clip_path_z
path_cases = [
    ([(0.0, 0.0), (1.0, 1.0), (2.0, 0.5), (3.0, 1.4)], 0.4, 1.2),
    ([(0.0, 0.0), (1.0, 1.0), (2.0, 0.5), (3.0, 1.4)], None, 0.8),
    ([(0.0, 0.0), (1.0, 1.0), (2.0, 0.5), (3.0, 1.4)], 0.6, None),
    ([(0.0, 0.0), (1.0, 1.0), (2.0, 0.5), (3.0, 1.4)], 9.0, 10.0),
    ([(0.0, 0.0), (1.0, 2.0)], 0.5, 1.5),
    ([(0.0, 0.0), (1.0, 0.0), (2.0, 0.0)], -1.0, 1.0),
    ([(0.0, 0.0), (0.0, 1.0), (0.0, 2.0)], 0.5, 1.5),
    ([(0.0, 2.0), (1.0, 1.0), (2.0, 0.0)], 0.5, 1.5),
    ([(5.0, 5.0)], 0.0, 1.0),
    ([(0.0, 0.0), (1.0, 0.0), (2.0, 0.0), (3.0, 0.0)], None, None),
    ([(0.0, 0.0), (1.0, 0.0), (2.0, 0.0), (3.0, 0.0)], 0.5, 0.5),
]
for i, (pts_, lo, hi) in enumerate(path_cases):
    try:
        a = K.clip_path_z(pts_, lo, hi)
    except Exception as exc:  # noqa: BLE001 - the original may refuse
        a = ('raises', type(exc).__name__)
    try:
        b = PL.clip_path_z(pts_, lo, hi)
    except Exception as exc:  # noqa: BLE001
        b = ('raises', type(exc).__name__)
    if isinstance(a, tuple) or isinstance(b, tuple):
        R.expect('clip_path_z/%d/raises' % i, 'imported', a == b, '%r vs %r' % (a, b))
    else:
        R.points('clip_path_z/%d' % i, 'imported', a, b, 0.0)

doc = R.report()
sys.exit(0 if doc['status'] == 'pass' else 1)