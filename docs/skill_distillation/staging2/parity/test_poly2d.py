# -*- coding: utf-8 -*-
"""Parity: poly2d.py against modules/ship_kit.py (imported read-only).

All of these are pure float arithmetic in both versions, so the tolerance is 0:
a difference of one ulp means the arithmetic was rewritten, which is exactly
what this test is here to catch.  Runs inside Blender only because ship_kit
imports bpy at module level.

  blender -b --factory-startup --python test_poly2d.py
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Result, setup  # noqa: E402

setup()

import ship_kit as K  # noqa: E402  (project original, read-only)
import poly2d as P  # noqa: E402

R = Result('poly2d')

# ---------------------------------------------------------------- area2
polys = {
    'square': [(0.0, 0.0), (2.0, 0.0), (2.0, 2.0), (0.0, 2.0)],
    'square_cw': [(0.0, 2.0), (2.0, 2.0), (2.0, 0.0), (0.0, 0.0)],
    'triangle': [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0)],
    'concave_L': [(0.0, 0.0), (2.0, 0.0), (2.0, 1.0), (1.0, 1.0), (1.0, 2.0), (0.0, 2.0)],
    'star': [(0.0, 0.0), (3.0, 0.0), (3.0, 3.0), (2.0, 1.0), (1.0, 3.0), (0.0, 3.0)],
    'bowtie': [(0.0, 0.0), (2.0, 2.0), (2.0, 0.0), (0.0, 2.0)],
    'collinear': [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0)],
    'tiny': [(0.0, 0.0), (1e-9, 0.0), (0.0, 1e-9)],
}
for name, lp in polys.items():
    R.close('area2/' + name, 'imported', [K.area2(lp)], [P.area2(lp)], 0.0)

# ---------------------------------------------------------------- dedupe_poly
dedupe_cases = {
    'exact_dup': [(0.0, 0.0), (0.0, 0.0), (1.0, 0.0)],
    'near_dup': [(0.0, 0.0), (0.0, 0.0001), (1.0, 0.0), (1.0, 0.0), (0.0, 0.0)],
    'closing_dup': [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 0.0)],
    'all_same': [(0.5, 0.5), (0.5, 0.5), (0.5, 0.5)],
    'two_points': [(0.0, 0.0), (0.001, 0.0)],
    'spread': [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
}
for name, pts in dedupe_cases.items():
    for eps in (0.002, 0.0, 0.01):
        R.points('dedupe/%s/%g' % (name, eps), 'imported',
                 K.dedupe_poly(pts, eps), P.dedupe_poly(pts, eps), 0.0)

# ---------------------------------------------------------------- chamfer_rect
chamfers = [(0.0, 2.0, 0.0, 1.0, 0.2), (0.0, 2.0, 0.0, 1.0, 0.0), (0.0, 2.0, 0.0, 1.0, 99.0),
            (-1.0, 1.0, -0.5, 0.5, 0.1), (0.0, 0.02, 0.0, 1.0, 0.01), (0.0, 2.0, 0.0, 1.0, 0.4),
            (0.0, 2.0, 0.0, 1.0, -1.0), (1.0, 0.0, 0.0, 1.0, 0.3)]
for i, args in enumerate(chamfers):
    R.points('chamfer_rect/%d' % i, 'imported', K.chamfer_rect(*args), P.chamfer_rect(*args), 0.0)

# ---------------------------------------------------------------- ear_clip
ear_cases = [
    [(0.0, 0.0), (2.0, 0.0), (2.0, 2.0), (0.0, 2.0)],
    [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0)],
    [(0.0, 0.0), (4.0, 0.0), (4.0, 1.0), (3.0, 1.0), (3.0, 2.0), (4.0, 2.0), (4.0, 3.0), (0.0, 3.0)],
    [(0.0, 0.0), (3.0, 0.0), (3.0, 3.0), (2.0, 1.0), (1.0, 3.0), (0.0, 3.0)],
    [(0.0, 0.0), (2.0, 0.0), (2.0, 1.0), (1.0, 1.0), (1.0, 2.0), (0.0, 2.0)],
    [(0.0, 0.0), (0.0, 2.0), (2.0, 2.0), (2.0, 0.0)],
    [(0.0, 0.0), (1.0, 0.0)],
    [(0.0, 0.0), (0.0, 1.0), (1.0, 0.0)],
    [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.5, 1.2), (0.0, 1.0)],
]
for i, poly in enumerate(ear_cases):
    a = [tuple(t) for t in K.ear_clip(poly)]
    b = [tuple(t) for t in P.ear_clip(poly)]
    R.expect('ear_clip/%d/identical' % i, 'imported', a == b,
             'original %r new %r' % (a[:3], b[:3]), compared=len(a))

# ---------------------------------------------------------------- clipping
clips = [
    ([(0.0, 0.0), (2.0, 0.0), (2.0, 2.0), (0.0, 2.0)], (1.0, -1.0), (1.0, 3.0)),
    ([(0.0, 0.0), (2.0, 0.0), (2.0, 2.0), (0.0, 2.0)], (0.0, 0.0), (2.0, 2.0)),
    ([(0.0, 0.0), (2.0, 0.0), (2.0, 2.0), (0.0, 2.0)], (5.0, 0.0), (5.0, 1.0)),
    ([(0.0, 0.0), (1.0, 3.0), (2.0, 0.0)], (0.0, 1.0), (2.0, 1.0)),
    ([(0.0, 0.0), (1.0, 0.0)], (0.0, 1.0), (2.0, 1.0)),
    ([(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.5, 1.5), (0.0, 1.0)], (0.3, 0.2), (0.8, 0.9)),
]
for i, (poly, a, b) in enumerate(clips):
    for keep in (True, False):
        R.points('clip_half_2d/%d/%s' % (i, keep), 'imported',
                 K.clip_half_2d(poly, a, b, keep), P.clip_half_2d(poly, a, b, keep), 0.0)

for i, (poly, _, _) in enumerate(clips[:4]):
    for lo, hi in ((0.5, 1.5), (-1.0, 0.5), (5.0, 6.0), (1.0, 2.0)):
        R.points('clip_z/%d/%g-%g' % (i, lo, hi), 'imported',
                 K.clip_z(poly, lo, hi), P.clip_z(poly, lo, hi), 0.0)

doc = R.report()
sys.exit(0 if doc['status'] == 'pass' else 1)