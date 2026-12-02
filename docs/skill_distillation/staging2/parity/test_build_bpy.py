# -*- coding: utf-8 -*-
"""Parity: build_bpy.py against modules/ship_kit.py finish/extrude (read-only).

Compares the object that comes out: vertex coordinates, polygon count, material
slots and indices, shading flags and the modifier stack.  The original creates
its materials from the kit's own table, so the staged call is handed exactly
those materials -- no colours are re-invented here.

  blender -b --factory-startup --python test_build_bpy.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Result, setup  # noqa: E402

setup()

import bpy  # noqa: E402
import ship_kit as K  # noqa: E402
import meshbuild as M  # noqa: E402
import prims as PR  # noqa: E402
import build_bpy as B  # noqa: E402

R = Result('build_bpy')

mats = K.ensure_mats()
MATS = {i: m for i, m in enumerate(mats)}

col_a = bpy.data.collections.new('PARITY_SRC')
col_b = bpy.data.collections.new('PARITY_NEW')
for c in (col_a, col_b):
    bpy.context.scene.collection.children.link(c)


def object_facts(ob):
    return {
        'verts': len(ob.data.vertices),
        'polys': len(ob.data.polygons),
        'slots': [m.name if m else None for m in ob.data.materials],
        'indices': sorted(p.material_index for p in ob.data.polygons),
        'smooth': sorted(set(bool(p.use_smooth) for p in ob.data.polygons)),
        'mods': [(m.type, round(getattr(m, 'width', -1.0), 6), getattr(m, 'segments', -1),
                  getattr(m, 'limit_method', None)) for m in ob.modifiers],
    }


def coords(ob, tol_round=6):
    return sorted(tuple(round(c, tol_round) for c in v.co) for v in ob.data.vertices)


def compare(tag, a, b, tol=1e-6):
    fa, fb = object_facts(a), object_facts(b)
    R.expect(tag + '/verts', 'imported', fa['verts'] == fb['verts'], '%r' % (fa['verts'],),
             compared=fa['verts'])
    R.expect(tag + '/polys', 'imported', fa['polys'] == fb['polys'], '%r' % (fa['polys'],),
             compared=fa['polys'])
    R.expect(tag + '/slots', 'imported', fa['slots'] == fb['slots'], '%r vs %r' % (fa['slots'], fb['slots']))
    R.expect(tag + '/indices', 'imported', fa['indices'] == fb['indices'])
    R.expect(tag + '/smooth', 'imported', fa['smooth'] == fb['smooth'], '%r' % (fa['smooth'],))
    R.expect(tag + '/mods', 'imported', fa['mods'] == fb['mods'], '%r vs %r' % (fa['mods'], fb['mods']))
    ca, cb = coords(a), coords(b)
    if len(ca) != len(cb):
        R.fail(tag + '/coords', 'imported', 'count %d vs %d' % (len(ca), len(cb)))
        return
    worst = 0.0
    for pa, pb in zip(ca, cb):
        for x, y in zip(pa, pb):
            worst = max(worst, abs(x - y))
    R.expect(tag + '/coords', 'imported', worst <= tol, 'max %.3e' % worst, compared=len(ca), max_diff=worst)


def build_pair(tag, fill, bevel=0.0, seal=False, segments=3):
    sa = K.SB()
    sb = M.Collector()
    fill(sa, sb)
    a = K.finish(tag + '_SRC', sa, col_a, bevel=bevel, seal=seal, bevel_segments=segments)
    b = B.finish(tag + '_NEW', sb, col_b, MATS, bevel=bevel, seal=seal, bevel_segments=segments)
    compare(tag, a, b)
    return a, b


def fill_box(sa, sb):
    K.box(sa, 0.0, 1.0, 0.0, 2.0, 0.0, 3.0, 0)
    M.box(sb, 0.0, 1.0, 0.0, 2.0, 0.0, 3.0, 0)


def fill_two_slots(sa, sb):
    K.box(sa, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 2)
    K.box(sa, 0.5, 1.5, 0.0, 1.0, 0.0, 1.0, 0)
    K.box(sa, 2.0, 2.5, 0.0, 1.0, 0.0, 1.0, 5)
    M.box(sb, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 2)
    M.box(sb, 0.5, 1.5, 0.0, 1.0, 0.0, 1.0, 0)
    M.box(sb, 2.0, 2.5, 0.0, 1.0, 0.0, 1.0, 5)


def fill_prism(sa, sb):
    lp = [(0.0, 0.0), (1.0, 0.0), (1.0, 0.6), (0.4, 0.6), (0.4, 1.0), (0.0, 1.0)]
    K.prism_y(sa, lp, -0.5, 0.5, 1)
    PR.prism_y(sb, lp, -0.5, 0.5, 1)


def fill_open(sa, sb):
    pts = [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (1.0, 1.0, 0.0), (0.0, 1.0, 0.0)]
    sa.face(pts, 0)
    sb.face(pts, 0)


build_pair('box', fill_box)
build_pair('box_bevel', fill_box, bevel=0.012, segments=3)
build_pair('two_slots', fill_two_slots, bevel=0.008)
build_pair('prism', fill_prism, bevel=0.01)
build_pair('open_seal', fill_open, seal=True)
build_pair('open_noseal', fill_open, seal=False)

# extrude helpers
a = K.extrude_y('EXTRUDE_SRC', col_a, [(0.0, 0.0), (2.0, 0.0), (2.0, 1.0), (0.0, 1.0)],
                -0.4, 0.4, 1, bevel=0.01, seal=True)
b = B.extrude('EXTRUDE_NEW', col_b, [(0.0, 0.0), (2.0, 0.0), (2.0, 1.0), (0.0, 1.0)], 'y',
              -0.4, 0.4, 1, MATS, bevel=0.01, seal=True)
compare('extrude', a, b)

# add_bevel parameters must land on the modifier verbatim
ea = K.SB()
K.box(ea, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0)
oa = K.finish('BEVEL_SRC', ea, col_a)
K.add_bevel(oa, 0.015, segments=2, angle_deg=25.0)
eb = M.Collector()
M.box(eb, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0)
ob = B.finish('BEVEL_NEW', eb, col_b, MATS)
B.add_bevel(ob, 0.015, segments=2, angle_deg=25.0)
R.expect('add_bevel/params', 'imported',
         tuple(object_facts(oa)['mods']) == tuple(object_facts(ob)['mods']),
         '%r vs %r' % (object_facts(oa)['mods'], object_facts(ob)['mods']))
R.expect('add_bevel/angle', 'imported',
         abs(oa.modifiers['BEVEL'].angle_limit - ob.modifiers['BEVEL'].angle_limit) < 1e-9)

doc = R.report()
sys.exit(0 if doc['status'] == 'pass' else 1)