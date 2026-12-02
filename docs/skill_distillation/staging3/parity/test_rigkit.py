# -*- coding: utf-8 -*-
'''Parity: rigkit vs rig_ship helpers (Blender).'''
import importlib
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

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

import rigkit as new

orig = importlib.import_module('tools.rig_ship')
R = Result('rigkit')


def _clear():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)


def _joined(name):
    made = []
    for x in (-3.0, 0.0, 3.0):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, 0.0, 0.0))
        made.append(bpy.context.object)
    for ob in made:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = made[1]
    bpy.ops.object.join()
    joined = bpy.context.object
    joined.name = name
    return joined


def test_split():
    _clear()
    a = _joined('split_a')
    b = _joined('split_b')
    mat = bpy.data.materials.new('SPLIT_MAT')
    for ob in (a, b):
        ob.data.materials.append(mat)
    cls = lambda cx, cy, cz, xb, yb, zb: 'left' if cx < -1 else ('mid' if cx < 1 else 'right')
    got = new.split_mesh_by_islands(a, cls)
    want = orig._split_mesh_by_islands(b, cls)
    R.expect('split/keys', 'imported', sorted(got) == sorted(want))
    ga = sorted((k, len(o.data.vertices), len(o.data.polygons), [m.name for m in o.data.materials])
                for k, o in got.items())
    gb = sorted((k, len(o.data.vertices), len(o.data.polygons), [m.name for m in o.data.materials])
                for k, o in want.items())
    R.expect('split/geometry', 'imported', ga == gb, str((ga, gb)))


def test_parent():
    _clear()
    pivot = bpy.data.objects.new('pivot', None)
    bpy.context.scene.collection.objects.link(pivot)
    pivot.location = (1.0, 2.0, 3.0)
    pivot.rotation_euler = (0.3, 0.4, 0.5)
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(2.0, 1.0, 0.0))
    a = bpy.context.object
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(2.0, 1.0, 0.0))
    b = bpy.context.object
    bpy.context.view_layer.update()
    orig._parent_keep_world(a, pivot)
    new.parent_keep_world(b, pivot)
    before = a.matrix_world.copy()
    R.points('parent/matrix', 'imported',
             [list(a.matrix_world[i]) for i in range(4)],
             [list(b.matrix_world[i]) for i in range(4)], 1e-6)
    R.points('parent/world', 'imported',
             [list(before @ Vector(c)) for c in ((0, 0, 0), (1, 0, 0))],
             [list(b.matrix_world @ Vector(c)) for c in ((0, 0, 0), (1, 0, 0))], 1e-6)


def test_mirror_setup():
    _clear()
    scene = bpy.context.scene
    col_o = orig._ensure_col(scene.collection, 'ORIG_RIG')
    root_o = orig._make_empty('root_o', (0.0, 0.0, 0.0), col_o, display='CUBE', size=2.2)
    origin_o = orig._make_empty('mirror_o', (0.0, 0.0, 0.0), col_o, parent=root_o, size=1.0)
    origin_o.lock_location = (True, True, True)
    origin_o.lock_rotation = (True, True, True)
    origin_o.lock_scale = (True, True, True)
    root_n, origin_n = new.setup_mirror_origin(scene, 'root_n', 'mirror_n', 'NEW_RIG')
    R.expect('mirror/root_parent', 'imported', origin_o.parent == root_o and origin_n.parent == root_n)
    R.expect('mirror/locks', 'imported',
             tuple(origin_o.lock_location) == tuple(origin_n.lock_location)
             and tuple(origin_o.lock_rotation) == tuple(origin_n.lock_rotation))
    objs = []
    for name in ('FX_plume_L_1', 'FX_plume_R_1'):
        bpy.ops.mesh.primitive_cube_add(size=1.0)
        ob = bpy.context.object
        ob.name = name
        if '_R_' in name:
            md = ob.modifiers.new('Mirror_X', 'MIRROR')
            md.use_axis = (True, False, False)
        objs.append(ob)
    for ob in list(objs):
        if '_L_' in ob.name:
            bpy.data.objects.remove(ob, do_unlink=True)
    for ob in list(bpy.data.objects):
        if ob.name.startswith('FX_plume_') and '_R_' in ob.name:
            md = next((m for m in ob.modifiers if m.type == 'MIRROR'), None)
            md.mirror_object = origin_o
    removed = new.remove_duplicate_side(list(bpy.data.objects), lambda ob: '_L_' in ob.name)
    bound = new.bind_mirror([o for o in bpy.data.objects if o.type == 'MESH'], origin_n, 'X')
    R.expect('mirror/removed', 'imported', removed == 0)
    R.expect('mirror/bound', 'imported', bound == 1)
    right = bpy.data.objects.get('FX_plume_R_1')
    R.expect('mirror/target', 'imported', right is not None and right.modifiers[0].mirror_object == origin_n)


def test_symmetry():
    _clear()
    scene = bpy.context.scene
    origin = bpy.data.objects.new('mirror0', None)
    scene.collection.objects.link(origin)
    pivot = bpy.data.objects.new('pivot', None)
    scene.collection.objects.link(pivot)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(2.0, 0.0, 0.0))
    ob = bpy.context.object
    md = ob.modifiers.new('Mirror_X', 'MIRROR')
    md.use_axis = (True, False, False)
    md.mirror_object = origin
    new.parent_keep_world(ob, pivot)
    pivot.rotation_euler = (0.0, 0.0, math.radians(10.0))
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    xs = [(ev.matrix_world @ v.co).x for v in me.vertices]
    ev.to_mesh_clear()
    want = abs(min(xs) + max(xs))
    got = new.symmetry_error(ob, 0)
    R.expect('symmetry/error', 'copy', abs(got - want) < 1e-9, '%.3e vs %.3e' % (got, want))


def _materials(prefix):
    out = []
    for kind in ('position', 'normal', 'object'):
        mat = bpy.data.materials.new('%s_%s' % (prefix, kind))
        mat.use_nodes = True
        nt = mat.node_tree
        bsdf = nt.nodes.get('Principled BSDF')
        if kind == 'object':
            tc = nt.nodes.new('ShaderNodeTexCoord')
            nt.links.new(tc.outputs['Object'], bsdf.inputs['Base Color'])
        else:
            geo = nt.nodes.new('ShaderNodeNewGeometry')
            sock = 'Position' if kind == 'position' else 'Normal'
            target = 'Base Color' if kind == 'position' else 'Normal'
            nt.links.new(geo.outputs[sock], bsdf.inputs[target])
        out.append(mat)
    return out


def _signature(mats):
    sig = {}
    for mat in mats:
        nt = mat.node_tree
        sig[mat.name.split('_', 1)[1]] = sorted(
            (link.from_node.type, link.from_socket.name, link.to_socket.name) for link in nt.links)
    return sig


def test_materials():
    _clear()
    a = _materials('A')
    patched_a = orig._lock_materials_to_object_space()
    sig_a = _signature(a)
    for mat in a:
        bpy.data.materials.remove(mat)
    b = _materials('B')
    patched_b = new.lock_materials_to_object_space(b)
    sig_b = _signature(b)
    R.expect('materials/count', 'imported', patched_a == patched_b, '%d vs %d' % (patched_a, patched_b))
    R.expect('materials/links', 'imported', sig_a == sig_b, str((sig_a, sig_b)))


if __name__ == '__main__':
    test_split()
    test_parent()
    test_mirror_setup()
    test_symmetry()
    test_materials()
    R.report()
    print('save_guard_tripped', _guard.trip_count())