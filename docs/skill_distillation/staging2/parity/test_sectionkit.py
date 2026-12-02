# -*- coding: utf-8 -*-
"""Parity: sectionkit.py against modules/ship_kit.py SectionXZ (read-only).

The 2-D methods are pure float arithmetic -> tolerance 0.  ``place_on`` builds a
mathutils Matrix in the original (single precision), so it is compared at 1e-6.

  blender -b --factory-startup --python test_sectionkit.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Result, setup  # noqa: E402

setup()

import ship_kit as K  # noqa: E402
import sectionkit as S  # noqa: E402

R = Result('sectionkit')

sections = {
    'rect': ([(0.0, 0.0), (0.0, 2.0), (4.0, 2.0), (4.0, 0.0)],
             {'left': (0, 1), 'top': (1, 2), 'right': (2, 3), 'bottom': (3, 0)}),
    'trapezoid': ([(0.0, 0.0), (0.0, 3.0), (1.5, 2.4), (2.4, 1.2), (2.4, 0.0)],
                  {'back': (0, 1), 'shoulder': (1, 2), 'slope': (2, 3), 'belly': (3, 4), 'floor': (4, 0)}),
    'concave_L': ([(0.0, 0.0), (0.0, 3.0), (1.2, 3.0), (1.2, 1.4), (3.0, 1.4), (3.0, 0.0)],
                  {'left': (0, 1), 'top': (1, 2), 'notch': (2, 3), 'ledge': (3, 4), 'right': (4, 5),
                   'bottom': (5, 0)}),
}

for name, (outer, facets) in sections.items():
    a = K.SectionXZ(outer, facets)
    b = S.ConstantSection(outer, facets)
    R.expect(name + '/winding', 'imported', a.outer == b.outer)
    R.close(name + '/offset', 'imported',
            [c for p in a.offset(0.15) for c in p], [c for p in b.offset(0.15) for c in p], 0.0)
    for f in facets:
        for u in (0.0, 0.25, 0.5, 1.0, -0.5):
            R.close('%s/%s/at/%g' % (name, f, u), 'imported', a.at(f, u), b.at(f, u), 0.0)
            R.close('%s/%s/at_depth/%g' % (name, f, u), 'imported',
                    a.at(f, u, 0.1), b.at(f, u, 0.1), 0.0)
        R.close(name + '/' + f + '/tangent', 'imported', a.tangent(f), b.tangent(f), 0.0)
    for f in facets:
        a0, a1 = a.outer[a.facets[f][0]]
        for z in (0.4, 1.1, 2.5):
            R.close('%s/%s/z_to_u/%g' % (name, f, z), 'imported',
                    [a.z_to_u(f, z)], [b.param(f, z, 'v')], 0.0)
        for x in (0.3, 1.2, 2.9):
            R.close('%s/%s/x_to_u/%g' % (name, f, x), 'imported',
                    [a.x_to_u(f, x)], [b.param(f, x, 'u')], 0.0)

    # bands and paths over a pair of facets
    pairs = [list(facets)[:2], list(facets)[1:3], [list(facets)[-1]]]
    for i, chain in enumerate(pairs):
        for z0, z1 in ((0.4, 1.6), (None, 1.0), (0.2, None)):
            R.points('%s/band%d/%r-%r' % (name, i, z0, z1), 'imported',
                     a.band(chain[0], 0.4 if z0 is None else z0, 1.6 if z1 is None else z1, 0.0, 0.1),
                     b.band(chain[0], 0.4 if z0 is None else z0, 1.6 if z1 is None else z1, 0.0, 0.1),
                     0.0)
            flat_a = a.path_of(chain, z0, z1)
            flat_b = b.path_of(chain, z0, z1)
            R.points('%s/path%d/%r-%r' % (name, i, z0, z1), 'imported', flat_a, flat_b, 0.0)

    # place_on: Matrix vs 16 floats, single precision on the original side
    for f in list(facets)[:3]:
        for s in (0.0, 2.5):
            for v in (0.0, 0.7, 2.0):
                ma = a.place_on(f, s, z=v)
                mb = b.place_on(f, s, v=v)
                flat_a = [ma[r][c] for r in range(4) for c in range(4)]
                R.close('%s/%s/place/%g/%r' % (name, f, s, v), 'imported', flat_a, mb, 1e-6)
        ma = a.place_on(f, 1.25, z=None, u=0.3, depth=0.05)
        mb = b.place_on(f, 1.25, t=0.3, depth=0.05)
        R.close('%s/%s/place_t' % (name, f), 'imported',
                [ma[r][c] for r in range(4) for c in range(4)], mb, 1e-6)

# the winding flag must reproduce the source convention by default
outer, facets = sections['rect']
src = K.SectionXZ(outer, facets)
mine = S.ConstantSection(outer, facets)
R.expect('default winding matches', 'imported',
         all(mine.at('right', 0.5)[2:] == src.at('right', 0.5)[2:] for _ in (0,)),
         '%r vs %r' % (mine.at('right', 0.5)[2:], src.at('right', 0.5)[2:]))
flipped = S.ConstantSection([(0.0, 0.0), (4.0, 0.0), (4.0, 2.0), (0.0, 2.0)],
                            {'right': (1, 2)}, winding='ccw_outward')
R.expect('ccw flag flips normal', 'spec', abs(flipped.at('right', 0.5)[2] - 1.0) < 1e-12,
         str(flipped.at('right', 0.5)[2:]))

doc = R.report()
sys.exit(0 if doc['status'] == 'pass' else 1)