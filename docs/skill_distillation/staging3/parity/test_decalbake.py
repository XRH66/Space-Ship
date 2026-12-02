# -*- coding: utf-8 -*-
'''Parity: decalbake vs bake_port_readable on an exact synthetic object.'''
import importlib
import itertools
import math
import os
import sys

import bpy
from mathutils import Vector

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

import decalbake as new

orig = importlib.import_module('tools.portflip_lib')
R = Result('decalbake')


def _grid(nu, nv, y0, y1, z0, z1, x):
    verts = []
    for j in range(nv):
        for i in range(nu):
            verts.append((x, y0 + (y1 - y0) * i / (nu - 1.0), z0 + (z1 - z0) * j / (nv - 1.0)))
    faces = []
    for j in range(nv - 1):
        for i in range(nu - 1):
            a = j * nu + i
            faces.append((a, a + 1, a + 1 + nu, a + nu))
    return verts, faces


def _tri_area(p, q, r):
    return (q[1] - p[1]) * (r[2] - p[2]) - (q[2] - p[2]) * (r[1] - p[1])


def _pad_faces(verts, faces, target):
    have = {tuple(sorted(f)) for f in faces}
    for a, b, c in itertools.combinations(range(len(verts)), 3):
        if len(faces) >= target:
            break
        key = tuple(sorted((a, b, c)))
        if key in have:
            continue
        area = _tri_area(verts[a], verts[b], verts[c])
        if abs(area) < 1e-9:
            continue
        tri = (a, b, c) if area > 0 else (a, c, b)
        faces.append(tri)
        have.add(key)
    return faces


def _build(name):
    va, fa = _grid(8, 4, 3.511, 4.434, 0.0, 1.0, 8.8047)
    vb, fb = _grid(12, 4, 4.611, 5.534, 0.0, 1.0, 8.8047)
    off = len(va)
    vb = [(x, y, z) for (x, y, z) in vb]
    faces = _pad_faces(va, fa, 64)
    faces = faces + [tuple(i + off for i in f) for f in _pad_faces(vb, fb, 64)]
    verts = va + vb
    me = bpy.data.meshes.new(name + '_mesh')
    me.from_pydata(verts, [], faces)
    me.validate()
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _scene():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    origin = bpy.data.objects.new('MIRROR_ORIGIN_X0', None)
    bpy.context.scene.collection.objects.link(origin)
    return origin


def _mirror(ob, origin):
    md = ob.modifiers.new('Mirror_X', 'MIRROR')
    md.use_axis = (True, False, False)
    md.mirror_object = origin
    return ob


EXPECTED = {'name': 'MID_number_01', 'mirror_object': 'MIRROR_ORIGIN_X0',
            'pre_range': (0, 8.800, 8.805),
            'baked_verts': 160, 'baked_faces': 256,
            'side_axis': 0, 'side_sign': -1.0, 'island_sizes': [32, 48],
            'island_ranges': [(1, 4.611, 5.534), (1, 3.511, 4.434)],
            'outer_axis': 0, 'outer_max': -8.8044, 'outer_sign': -1.0,
            'outer_nx_min': 0.9}


def test_bake():
    origin = _scene()
    a = _mirror(_build('MID_number_01'), origin)
    want = orig.bake_port_readable(a)
    a.name = 'baked_original'
    b = _mirror(_build('MID_number_01'), origin)
    print('  pre counts', len(a.data.vertices), len(a.data.polygons), len(b.data.vertices), len(b.data.polygons))
    got = new.bake_mirror_rotation(b, axis='Z', expected=EXPECTED)
    R.expect('bake/ok', 'imported', want['ok'] and got['ok'])
    R.expect('bake/counts', 'imported',
             (got['verts'], got['faces']) == (want['verts'], want['faces']))
    R.expect('bake/evaluated', 'imported',
             (got['evaluated_verts'], got['evaluated_faces'])
             == (want['evaluated_verts'], want['evaluated_faces']))
    R.expect('bake/islands', 'imported', got['side_islands'] == sorted(want['left_islands_verts']))
    R.expect('bake/modifiers', 'imported', got['modifiers'] == want['modifiers'])
    R.expect('bake/center', 'imported', abs(got['center'][1] - want['yc']) < 1e-6)


def test_tamper():
    origin = _scene()
    a = _mirror(_build('MID_number_01'), origin)
    a.data.vertices[0].co.x += 0.01
    raised_a = False
    try:
        orig.bake_port_readable(a)
    except AssertionError:
        raised_a = True
    a.name = 'tampered_original'
    b = _mirror(_build('MID_number_01'), origin)
    b.data.vertices[0].co.x += 0.01
    raised_a = raised_b = False
    try:
        orig.bake_port_readable(a)
    except AssertionError:
        raised_a = True
    try:
        new.bake_mirror_rotation(b, axis='Z', expected=EXPECTED)
    except ValueError:
        raised_b = True
    R.expect('tamper/original', 'imported', raised_a)
    R.expect('tamper/new', 'imported', raised_b)


if __name__ == '__main__':
    test_bake()
    test_tamper()
    R.report()
    print('save_guard_tripped', _guard.trip_count())