# -*- coding: utf-8 -*-
"""Parity: meshquery.py against modules/ship_kit.py BVH helpers (read-only).

Both sides build a BVH from the *same* object, so this isolates the query code
from any difference in how the object was made.  ``raycast_frame`` is compared
element by element against the original's ``Matrix``; a miss must be a miss on
both sides.

  blender -b --factory-startup --python test_meshquery.py
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Result, setup  # noqa: E402

setup()

import bpy  # noqa: E402
import ship_kit as K  # noqa: E402
import meshbuild as M  # noqa: E402
import build_bpy as B  # noqa: E402
import meshquery as Q  # noqa: E402

R = Result('meshquery')

mats = {i: m for i, m in enumerate(K.ensure_mats())}
col = bpy.data.collections.new('MQ_PARITY')
bpy.context.scene.collection.children.link(col)


def make_box(name, x0, x1, y0, y1, z0, z1):
    e = M.Collector()
    M.box(e, x0, x1, y0, y1, z0, z1, 0)
    return B.finish(name, e, col, mats)


a = make_box('MQP_A', 0.0, 1.0, 0.0, 1.0, 0.0, 1.0)
b = make_box('MQP_B', 0.5, 1.5, 0.0, 1.0, 0.0, 1.0)
c = make_box('MQP_C', 4.0, 5.0, 0.0, 1.0, 0.0, 1.0)

# one object is moved and rotated so the world-space transform is exercised
b.location = (0.25, -0.5, 0.75)
b.rotation_euler = (0.0, 0.0, math.radians(30.0))
bpy.context.view_layer.update()

plane_e = M.Collector()
plane_e.face([(-2.0, -2.0, 0.0), (2.0, -2.0, 0.0), (2.0, 2.0, 0.0), (-2.0, 2.0, 0.0)], 0)
plane = B.finish('MQP_PLANE', plane_e, col, mats, seal=True)
plane.location = (0.0, 0.0, 0.5)
plane.rotation_euler = (math.radians(15.0), 0.0, 0.0)
bpy.context.view_layer.update()

# ---------------------------------------------------------------- bvh + raycast
bvh_k = K.build_bvh(plane)
bvh_q = Q.build_bvh(plane)
bvh_ak = K.build_bvh(a)
bvh_aq = Q.build_bvh(a)

rays = [
    ((0.0, 0.0, 2.0), (0.0, 0.0, -1.0)),
    ((0.3, 0.2, 2.0), (0.0, 0.0, -1.0)),
    ((0.3, 0.2, 2.0), (0.1, 0.2, -1.0)),
    ((1.9, 1.9, 2.0), (0.0, 0.0, -1.0)),
    ((5.0, 5.0, 2.0), (0.0, 0.0, -1.0)),
    ((0.0, 0.0, 0.25), (0.0, 0.0, 1.0)),
    ((0.5, 0.5, 2.0), (0.0, 0.0, -1.0)),
]
for i, (origin, direction) in enumerate(rays):
    mk = K.raycast_frame(bvh_k, origin, direction)
    mq = Q.raycast_frame(bvh_q, origin, direction)
    if mk is None or mq is None:
        R.expect('raycast/%d/miss' % i, 'imported', (mk is None) == (mq is None),
                 '%r vs %r' % (mk, mq))
        continue
    flat = [mk[r][c] for r in range(4) for c in range(4)]
    R.close('raycast/%d' % i, 'imported', flat, mq, 1e-6)

for i, (origin, direction) in enumerate(rays[:4]):
    mk = K.raycast_frame(bvh_ak, origin, direction)
    mq = Q.raycast_frame(bvh_aq, origin, direction)
    if mk is None or mq is None:
        R.expect('raycast_box/%d/miss' % i, 'imported', (mk is None) == (mq is None))
        continue
    R.close('raycast_box/%d' % i, 'imported',
            [mk[r][c] for r in range(4) for c in range(4)], mq, 1e-6)

# sink and hint fallback
for i, kwargs in enumerate(({'sink': 0.01}, {'sink': 0.25},
                            {'x_hint': (0.0, 0.0, 1.0)},
                            {'x_hint': (1.0, 1.0, 0.0)},
                            {'max_dist': 1.0})):
    mk = K.raycast_frame(bvh_k, (0.0, 0.0, 2.0), (0.0, 0.0, -1.0), **kwargs)
    mq = Q.raycast_frame(bvh_q, (0.0, 0.0, 2.0), (0.0, 0.0, -1.0), **kwargs)
    if mk is None or mq is None:
        R.expect('raycast_kw/%d/miss' % i, 'imported', (mk is None) == (mq is None), str(kwargs))
        continue
    R.close('raycast_kw/%d' % i, 'imported',
            [mk[r][c] for r in range(4) for c in range(4)], mq, 1e-6, str(kwargs))

# ---------------------------------------------------------------- overlaps
sets = [
    ([a], [b]),
    ([a], [c]),
    ([a, c], [b]),
    ([a], [a]),
    ([a, b, c], [a, b, c]),
]
for i, (left, right) in enumerate(sets):
    ka = sorted((x, y, n) for (x, y, n) in K.bvh_overlap_pairs(left, right))
    qa = sorted((x, y, n) for (x, y, n) in Q.overlap_pairs(left, right))
    R.expect('overlap/%d' % i, 'imported', ka == qa, '%r vs %r' % (ka, qa), compared=len(ka))

# moving a part must change the answer for both
before = len(Q.overlap_pairs([a], [c]))
c.location = (-4.25, 0.0, 0.0)
bpy.context.view_layer.update()
after_q = len(Q.overlap_pairs([a], [c]))
after_k = len(K.bvh_overlap_pairs([a], [c]))
R.expect('overlap/transform', 'imported', after_q == after_k and after_q > before,
         '%d %d %d' % (before, after_q, after_k))

doc = R.report()
sys.exit(0 if doc['status'] == 'pass' else 1)