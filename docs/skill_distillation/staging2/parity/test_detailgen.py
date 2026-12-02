# -*- coding: utf-8 -*-
"""Parity: detailgen.py against modules/ship_kit.py generators (read-only).

Every generator in the original returns nothing and writes into the collector,
so parity is: same vertices in the same order, same faces, same slots.  The kit
constants (edge stock, weld, decal thickness) are read from the original module
rather than typed here, so this file carries no project numbers of its own.

Tolerances: 0 where both sides are pure floats, 1e-5 where the original goes
through mathutils (frames).

  blender -b --factory-startup --python test_detailgen.py
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Result, setup  # noqa: E402

setup()

import ship_kit as K  # noqa: E402
import detailgen as D  # noqa: E402
from mathutils import Matrix  # noqa: E402

R = Result('detailgen')


def rows(m4):
    return [m4[r][c] for r in range(4) for c in range(4)]


def pair(tag, a, b, tol):
    R.points(tag + '/verts', 'imported', a.v, b.v, tol, '%d vs %d' % (len(a.v), len(b.v)))
    fa = [(list(f), s) for f, s in zip(a.f, a.fm)]
    fb = [(list(f), s) for f, s in zip(b.f, b.fm)]
    R.expect(tag + '/faces', 'imported', fa == fb, '%d vs %d' % (len(fa), len(fb)), compared=len(fa))


M_ID = Matrix.Identity(4)
M_TR = Matrix.Translation((1.5, -2.0, 0.75))
M_ROT = Matrix.Rotation(math.radians(25.0), 4, 'X') @ Matrix.Translation((0.25, 0.5, -0.4))
FRAMES = [('id', M_ID, None), ('tr', M_TR, rows(M_TR)), ('rot', M_ROT, rows(M_ROT))]

GU, BK, WH, LG = K.GU, K.BK, K.WH, K.LG
EDGE_T, WELD, DECAL_T = K.EDGE_T, K.WELD, K.DECAL_T

# ---------------------------------------------------------------- hex head / frustum
for tag, m4, m16 in FRAMES:
    a, b = K.SB(), __import__('meshbuild').Collector()
    K.hex_head(a, m4, 0.024, 0.012, GU)
    D.hex_head(b, m16, 0.024, 0.012, GU, purpose='fasten')
    pair('hex_head/' + tag, a, b, 1e-5)

    a, b = K.SB(), __import__('meshbuild').Collector()
    K.hex_frustum(a, m4, 0.024, 0.0, 0.035, 0.006, GU)
    D.hex_frustum(b, m16, 0.024, 0.0, 0.035, 0.006, GU, purpose='fasten')
    pair('hex_frustum/' + tag, a, b, 1e-5)

# ---------------------------------------------------------------- caps, bolts, decals
for tag, m4, m16 in FRAMES:
    a, b = K.SB(), __import__('meshbuild').Collector()
    K.gen_round_cap(a, m4, {'d': 0.2, 'h': 0.05}, GU)
    D.round_cap(b, m16, 0.2, 0.05, GU, purpose='cap', edge_t=EDGE_T)
    pair('round_cap/' + tag, a, b, 1e-5)

    a, b = K.SB(), __import__('meshbuild').Collector()
    K.gen_round_cap(a, m4, {'d': 0.2, 'h': 0.01, 'hole': 0.06}, GU)
    D.round_cap(b, m16, 0.2, 0.01, GU, purpose='cap', edge_t=EDGE_T, hole=0.06)
    pair('round_cap_thin/' + tag, a, b, 1e-5)

    a, b = K.SB(), __import__('meshbuild').Collector()
    K.gen_ring_bolt(a, m4, {'bolt': 0.08}, GU)
    D.ring_bolt(b, m16, GU, purpose='fasten', bolt=0.08)
    pair('ring_bolt/' + tag, a, b, 1e-5)

    a, b = K.SB(), __import__('meshbuild').Collector()
    K.gen_ring_decal(a, m4, {'d': 0.4, 'w': 0.06}, WH, GU)
    D.ring_decal(b, m16, 0.4, 0.06, WH, purpose='mark', decal_t=DECAL_T, bolt_slot=GU)
    pair('ring_decal/' + tag, a, b, 1e-5)

# ---------------------------------------------------------------- vents, recesses, labels
for tag, m4, m16 in FRAMES:
    for slats, depth in ((5, 0.04), (1, 0.04), (8, 0.02)):
        a, b = K.SB(), __import__('meshbuild').Collector()
        K.gen_louver(a, m4, 0.3, 0.2, {'slats': slats, 'depth': depth}, GU)
        D.louver(b, m16, 0.3, 0.2, GU, purpose='vent', slats=slats, depth=depth)
        pair('louver/%s/%d/%g' % (tag, slats, depth), a, b, 1e-5)

    a, b = K.SB(), __import__('meshbuild').Collector()
    K.gen_slot(a, m4, 0.12, 0.08, BK)
    D.slot(b, m16, 0.12, 0.08, BK, purpose='recess', edge_t=EDGE_T)
    pair('slot/' + tag, a, b, 1e-5)

    a, b = K.SB(), __import__('meshbuild').Collector()
    K.gen_label(a, m4, 0.2, 0.1, GU, LG)
    D.label(b, m16, 0.2, 0.1, GU, LG, purpose='identify', edge_t=EDGE_T)
    pair('label/' + tag, a, b, 1e-5)

    a, b = K.SB(), __import__('meshbuild').Collector()
    K.gen_label_framed(a, m4, 0.2, 0.1, {'frame': 0.03}, LG, WH)
    D.label_framed(b, m16, 0.2, 0.1, LG, WH, purpose='identify',
                   edge_t=EDGE_T, weld=WELD, frame_w=0.03)
    pair('label_framed/' + tag, a, b, 1e-5)

# ---------------------------------------------------------------- purpose is inert
e1, e2 = __import__('meshbuild').Collector(), __import__('meshbuild').Collector()
D.louver(e1, None, 0.3, 0.2, GU, purpose='vent', slats=4)
D.louver(e2, None, 0.3, 0.2, GU, purpose='other:dump waste heat', slats=4)
same = e1.v == e2.v and e1.f == e2.f and e1.fm == e2.fm
R.expect('purpose_changes_nothing', 'imported', same)

# the record must point at the faces it added, and reach e.marks
e3 = __import__('meshbuild').Collector()
e3.marks = []
rec = D.slot(e3, None, 0.1, 0.1, BK, purpose='recess', edge_t=EDGE_T)
R.expect('record_faces', 'imported', rec['faces'] == (0, len(e3.f)) and len(e3.marks) == 1, str(rec))
R.expect('record_purpose', 'imported', rec['purpose'] == 'recess')

doc = R.report()
sys.exit(0 if doc['status'] == 'pass' else 1)