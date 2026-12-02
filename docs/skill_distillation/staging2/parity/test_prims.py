# -*- coding: utf-8 -*-
"""Parity: prims.py against modules/ship_kit.py primitives (read-only).

Split from test_meshbuild.py when the primitives moved to their own module.
Tolerances: 0 where both sides are pure floats; 1e-5 where the original route
passes coordinates through mathutils (single precision).

  blender -b --factory-startup --python test_prims.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Result, setup  # noqa: E402

setup()

import ship_kit as K  # noqa: E402
import meshbuild as M  # noqa: E402
import prims as PR  # noqa: E402
import build_bpy  # noqa: E402
from mathutils import Matrix  # noqa: E402

R = Result('prims')


def rows(m4):
    return [m4[r][c] for r in range(4) for c in range(4)]


def pair(tag, a, b, tol):
    """Compare two collectors: vertices in order, faces, slots."""
    R.points(tag + '/verts', 'imported', a.v, b.v, tol, '%d vs %d' % (len(a.v), len(b.v)))
    fa = [(list(f), s) for f, s in zip(a.f, a.fm)]
    fb = [(list(f), s) for f, s in zip(b.f, b.fm)]
    R.expect(tag + '/faces', 'imported', fa == fb, '%d vs %d' % (len(fa), len(fb)), compared=len(fa))


# ---------------------------------------------------------------- prisms
loops = [
    [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0)],
    [(0.0, 0.0), (2.0, 0.0), (2.0, 1.0), (0.0, 1.0)],
    [(0.0, 0.0), (4.0, 0.0), (4.0, 1.0), (1.0, 1.0), (1.0, 3.0), (0.0, 3.0)],
    [(0.0, 0.0), (1.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0), (0.0, 0.0)],
]
for i, lp in enumerate(loops):
    for axis, kfn, pfn in (('x', 'prism_x', PR.prism_x), ('y', 'prism_y', PR.prism_y),
                           ('z', 'prism_z', PR.prism_z)):
        ka, mb = K.SB(), M.Collector()
        getattr(K, kfn)(ka, lp, -0.5, 0.5, 0)
        pfn(mb, lp, -0.5, 0.5, 0)
        pair('prism_%s/%d' % (axis, i), ka, mb, 0.0)

# ---------------------------------------------------------------- plate with holes
outer = [(0.0, 0.0), (4.0, 0.0), (4.0, 2.0), (0.0, 2.0)]
holes1 = [[(1.0, 0.5), (2.0, 0.5), (2.0, 1.5), (1.0, 1.5)]]
holes2 = [[(0.5, 0.4), (1.5, 0.4), (1.5, 1.0), (0.5, 1.0)],
          [(2.5, 1.0), (3.5, 1.0), (3.5, 1.6), (2.5, 1.6)]]
for i, hs in enumerate((holes1, holes2, [])):
    ka, mb = K.SB(), M.Collector()
    K.plate_holes_x(ka, outer, hs, 0.0, 0.3, 0)
    PR.plate_holes(mb, [outer] + hs, 'x', 0.0, 0.3, 0,
                   triangulate=build_bpy.mathutils_triangulator)
    pair('plate_holes/%d' % i, ka, mb, 1e-6)

# ---------------------------------------------------------------- revolves
for i, rings in enumerate(([(0.5, 0.0), (0.5, 2.0)], [(0.5, 0.0), (0.25, 1.0), (0.5, 2.0)])):
    ka, mb = K.SB(), M.Collector()
    K.lathe_x(ka, 0.0, 0.0, rings, 8, 0)
    PR.lathe_open(mb, rings, 'x', (0.0, 0.0), 8, 0)
    pair('lathe_open/%d' % i, ka, mb, 0.0)

prof = [(0.4, 0.0), (0.6, 0.0), (0.6, 0.2), (0.4, 0.2)]
m_id = Matrix.Identity(4)
m_tr = Matrix.Translation((1.5, -2.0, 0.5))
for i, m4 in enumerate((m_id, m_tr)):
    ka, mb = K.SB(), M.Collector()
    K.revolve_z(ka, m4, prof, 16, 0)
    PR.revolve_closed(mb, prof, 16, 0, frame=rows(m4), axis='z')
    pair('revolve_closed/%d' % i, ka, mb, 1e-5)

for i, (r0, r1, n0, n1, seg) in enumerate(((0.4, 0.6, 0.0, 0.2, 16), (1.0, 1.4, 0.0, 0.3, 12))):
    ka, mb = K.SB(), M.Collector()
    K.ring_plate(ka, m_id, r0, r1, n0, n1, 0, seg)
    PR.ring_plate(mb, rows(m_id), r0, r1, n0, n1, seg, 0)
    pair('ring_plate/%d' % i, ka, mb, 1e-5)

doc = R.report()
sys.exit(0 if doc['status'] == 'pass' else 1)