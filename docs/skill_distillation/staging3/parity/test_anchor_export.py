# -*- coding: utf-8 -*-
'''Parity: anchor_export vs export_detail_anchors (Blender).'''
import importlib
import math
import os
import sys

import bpy
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import _guard
_guard.install_image_guard()
try:
    bpy.ops.wm.save_as_mainfile = None
except Exception:
    pass

import _harness as H
H.setup()
from _harness import Result

import anchor_export as new

orig = importlib.import_module('tools.export_detail_anchors')
R = Result('anchor_export')


def _scene():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    made = []
    for i, (x, y, z) in enumerate(((0, 0, 0), (4, 0, 0), (-3, 0, 0))):
        bpy.ops.mesh.primitive_cube_add(size=2.0, location=(x, y, z))
        ob = bpy.context.object
        ob.name = 'probe_%d' % i
        made.append(ob)
    bpy.ops.mesh.primitive_cube_add(size=1.5, location=(0, 4, 0))
    tip = bpy.context.object
    tip.name = 'tilted'
    tip.rotation_euler = (math.radians(35.0), 0.0, 0.0)
    made.append(tip)
    return made


def _top():
    return new.Projection(name='TOP_XY', point_axes=(0, 1), normal_axis=2, normal_min=0.40,
                          bounds=(-4, 8, -4, 8), guide_size=(160, 160),
                          texture_size=(320, 320), v_flip=False, uv_order=(1, 0))


def _side():
    return new.Projection(name='SIDE_YZ', point_axes=(1, 2), normal_axis=0, normal_min=0.45,
                          bounds=(-4, 8, -4, 8), guide_size=(160, 160),
                          texture_size=(320, 320), v_flip=True,
                          center_axis=0, center_min=0.0)


def test_collect():
    objs = _scene()
    bbox_a, per_a, polys_a = new.collect_polys(objs, _top())
    bbox_b, per_b, polys_b = orig.collect_polys(objs, mode='TOP_XY')
    R.expect('top/bbox', 'imported', bbox_a == bbox_b, str((bbox_a, bbox_b)))
    R.expect('top/per_object', 'imported', per_a == per_b)
    print('  top polys', len(polys_a), len(polys_b))
    R.expect('top/poly_count', 'imported', len(polys_a) == len(polys_b))
    same = len(polys_a) == len(polys_b) and all(
        a[0] == b[0] and len(a[1]) == len(b[1]) and all(
            abs(float(p[0]) - float(q[0])) < 1e-6 and abs(float(p[1]) - float(q[1])) < 1e-6
            for p, q in zip(a[1], b[1])) for a, b in zip(polys_a, polys_b))
    R.expect('top/polys', 'imported', same)

    _, _, side_a = new.collect_polys(objs, _side())
    _, _, side_b = orig.collect_polys(objs, mode='SIDE_YZ')
    print('  side polys', len(side_a), len(side_b))
    R.expect('side/poly_count', 'imported', len(side_a) == len(side_b))
    same = len(side_a) == len(side_b) and all(
        a[0] == b[0] and len(a[1]) == len(b[1]) and all(
            abs(float(p[0]) - float(q[0])) < 1e-6 and abs(float(p[1]) - float(q[1])) < 1e-6
            for p, q in zip(a[1], b[1])) for a, b in zip(side_a, side_b))
    R.expect('side/polys', 'imported', same)
    return objs, polys_a


def test_guide(polys):
    pa = os.path.join(H.OUT, 'anchor_orig.png')
    pb = os.path.join(H.OUT, 'anchor_new.png')
    orig.draw_guide(polys, 'TOP_XY', (-4, 8, -4, 8), pa, W=160, H=160)
    new.draw_guide(polys, _top(), pb)
    a = np.asarray(Image.open(pa).convert('RGB'), np.uint8)
    b = np.asarray(Image.open(pb).convert('RGB'), np.uint8)
    R.expect('guide/pixels', 'imported', np.array_equal(a, b),
             'differing pixels=%d' % int((a != b).sum()))


def test_document():
    objs = _scene()
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        doc = new.build_anchor_document({'top': {'objs': objs, 'projection': _top()}}, None)
    R.expect('document/fields', 'spec',
             doc['top']['count'] == len(objs) and doc['top']['proj']['tex_w'] == 320
             and doc['top']['proj']['v_flip'] is False)


if __name__ == '__main__':
    _, polys = test_collect()
    test_guide(polys)
    test_document()
    R.report()
    print('save_guard_tripped', _guard.trip_count())