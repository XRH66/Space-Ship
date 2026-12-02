# -*- coding: utf-8 -*-
'''Parity: maskrender vs measure_assemblies.render_model_masks (Blender).'''
import importlib
import json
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

import maskrender as new

orig = importlib.import_module('tools.measure_assemblies')
R = Result('maskrender')

VIEWS = [
    {'name': 'side', 'location': (60, 0, 0.248), 'direction': (-1, 0, 0),
     'ortho_scale': 46.0, 'resolution': (834, 238), 'sensor_fit': 'HORIZONTAL'},
    {'name': 'top', 'location': (0, 0, 60), 'rotation': (0.0, 0.0, math.pi / 2.0),
     'ortho_scale': 46.0, 'resolution': (833, 359), 'sensor_fit': 'HORIZONTAL'},
    {'name': 'front', 'location': (0, -60, 0.2755), 'direction': (0, 1, 0),
     'ortho_scale': 13.073, 'resolution': (359, 237), 'sensor_fit': 'VERTICAL'},
]


def _scene():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    specs = [
        ('FWD_blk_01', (0, -4, 0), 2.0),
        ('CPK_blk_01', (0, -2, 1), 1.0),
        ('SPD_blk_01', (0, 2, 0), 2.0),
        ('SPD_blk_02', (0, 0, 0), 1.0),
        ('MID_blk_01', (3, 3, 0), 1.0),
        ('ENG_blk_01', (0, 6, 0), 2.0),
        ('POD_blk_01', (3, -3, -1), 1.0),
    ]
    for name, loc, size in specs:
        bpy.ops.mesh.primitive_cube_add(size=size, location=loc)
        bpy.context.object.name = name
    return bpy.context.scene


def _groups():
    out = {}
    for ob in bpy.data.objects:
        if '_blk_' not in ob.name:
            continue
        key = ob.name.split('_blk_')[0]
        out.setdefault(key, []).append(ob)
    return out


def test_masks():
    scene = _scene()
    out_orig = os.path.join(H.OUT, 'mask_orig')
    out_new = os.path.join(H.OUT, 'mask_new')
    orig.OUT = out_orig
    proxy = _guard.make_bpy_proxy(bpy, block_open=True)
    with _guard.use_bpy_proxy(proxy):
        orig.render_model_masks('unused.blend')
    paths = new.render_views(scene, VIEWS, out_new, prefix='model')
    for view in VIEWS:
        name = view['name']
        a = np.asarray(Image.open(os.path.join(out_orig, 'model_%s.png' % name)).convert('RGBA'))[..., 3] > 127
        b = np.asarray(Image.open(paths[name]).convert('RGBA'))[..., 3] > 127
        inter = int((a & b).sum())
        union = int((a | b).sum())
        iou = inter / max(1, union)
        R.expect('mask/%s/alpha' % name, 'imported', iou >= 0.999,
                 'iou=%.6f area %d/%d' % (iou, int(a.sum()), int(b.sum())))
    with open(os.path.join(out_orig, 'model_points.json'), encoding='utf-8') as f:
        want = json.load(f)['points']
    groups = _groups()
    by_name = {ob.name: ob for ob in bpy.data.objects}
    groups['SPD_blk_02'] = [by_name['SPD_blk_02']]
    groups['POD_blk_01'] = [by_name['POD_blk_01']]
    specs = [
        {'name': 'nose_tip', 'group': 'FWD', 'kind': 'min_tip', 'axis': 1, 'avg_axis': 2, 'fixed': {0: 0.0}},
        {'name': 'canopy_front', 'group': 'CPK', 'kind': 'min_tip', 'axis': 1, 'avg_axis': 2},
        {'name': 'ring_center', 'group': 'SPD_blk_02', 'kind': 'bbox_center', 'axis': 1, 'axes': (1, 2), 'fixed': {0: 0.0}},
        {'name': 'nozzle_face', 'group': 'ENG', 'kind': 'max_tip', 'axis': 1, 'avg_axis': 2},
        {'name': 'side_armor_edge', 'group': 'MID', 'kind': 'max_axis', 'axis': 0},
        {'name': 'pod_front', 'group': 'POD_blk_01', 'kind': 'min_tip', 'axis': 1, 'avg_axis': 2},
    ]
    got = new.feature_points(groups, specs)
    for key in want:
        same = all(abs(float(want[key][ax]) - float(got[key][ax])) < 1e-6 for ax in ('X', 'Y', 'Z')
                   if want[key].get(ax) is not None and got[key].get(ax) is not None)
        R.expect('points/%s' % key, 'imported', same, str((want[key], got.get(key))))


if __name__ == '__main__':
    test_masks()
    R.report()
    print('save_guard_tripped', _guard.trip_count())