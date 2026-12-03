# -*- coding: utf-8 -*-
'''rigcheck_selftest.py -- positive and negative probes for rigcheck.

Run directly (``blender -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python rigcheck_selftest.py``) or through
``rigcheck.py --selftest``; both go through ``cli()`` and print the same result.
Kept here so the evidence module stays focused on production checks.
'''
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # 直接跑时也能 import 兄弟模块

import bpy
from mathutils import Vector

import meshquery
from rigkit import (add_pivot, clear_pivot_rotation, make_empty, parent_keep_world,
                    pivot_rotation_matrix, set_pivot_angle)
from rigcheck import pivot_report, sweep_interference

def _clear():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)

def _cube(name, location, size=1.0):
    bpy.ops.mesh.primitive_cube_add(size=size, location=location)
    ob = bpy.context.object
    ob.name = name
    return ob

def _material(name, world):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    if world:
        node = nt.nodes.new('ShaderNodeNewGeometry')
        nt.links.new(node.outputs['Position'], bsdf.inputs['Base Color'])
    else:
        node = nt.nodes.new('ShaderNodeTexCoord')
        nt.links.new(node.outputs['Object'], bsdf.inputs['Base Color'])
    return mat

def _chain():
    root = bpy.data.objects.new('root', None)
    bpy.context.scene.collection.objects.link(root)
    sh = add_pivot('shoulder', (0, 0, 1), 'Z', parent=root, range_deg=(-30, 30))
    el = add_pivot('elbow', (1, 0, 1), 'Z', parent=sh, range_deg=(-40, 40))
    wr = add_pivot('wrist', (2, 0, 1), 'Z', parent=el, range_deg=(-30, 30))
    upper = _cube('upper', (0, 0, 1))
    fore = _cube('fore', (1, 0, 1))
    hand = _cube('hand', (2, 0, 1))
    parent_keep_world(upper, sh)
    parent_keep_world(fore, el)
    parent_keep_world(hand, wr)
    return root, sh, el, wr, upper, fore, hand

def selftest():
    '''Build positive and negative rigs; returns named checks.'''
    checks = {}

    def check(name, cond):
        checks[name] = bool(cond)

    _clear()
    root, sh, el, wr, upper, fore, hand = _chain()
    expect = {'shoulder': ['upper', 'fore', 'hand'],
              'elbow': ['fore', 'hand'], 'wrist': ['hand']}
    ok_mat = _material('MAT_OK', world=False)
    hand.data.materials.append(ok_mat)
    rep = pivot_report(root, 10.0, expect=expect)
    check('positive/chain_ok', rep['ok'])
    check('positive/chain_local', rep['pivots'][1]['rigid_follow_error'] < 1e-6)
    check('positive/ranges', rep['pivots_without_range'] == [])

    _clear()
    root = bpy.data.objects.new('root', None)
    bpy.context.scene.collection.objects.link(root)
    sh2 = add_pivot('P_shoulder', (0, 0, 0.5), 'Y', parent=root, range_deg=(-45, 45))
    el2 = add_pivot('P_elbow', (0, 0, 1.0), 'Y', parent=sh2, range_deg=(0, 90))
    wr2 = add_pivot('P_wrist', (0, 0, 1.8), 'Y', parent=el2, range_deg=(-30, 30))
    forearm = _cube('P_forearm', (0.5, 0, 1.0))
    hand2 = _cube('P_hand', (0, 0, 1.8))
    parent_keep_world(forearm, el2)
    parent_keep_world(hand2, wr2)
    want = {'P_shoulder': (0, 0, 0.5), 'P_elbow': (0, 0, 1.0), 'P_wrist': (0, 0, 1.8)}
    locs = {p.name: [float(v) for v in p.matrix_world.translation] for p in (sh2, el2, wr2)}
    declared_locs = {p.name: [round(float(v), 6) for v in p['location_declared']] for p in (sh2, el2, wr2)}
    check('positive/locations', all((Vector(locs[n]) - Vector(want[n])).length <= 1e-6 for n in want))
    check('positive/locations_declared', all(abs(locs[n][i] - want[n][i]) <= 1e-6 for n in want for i in range(3)))
    elbow_before = el2.matrix_world.translation.copy()
    tip_before = forearm.matrix_world.translation.copy()
    rot = pivot_rotation_matrix(el2, 30.0)
    set_pivot_angle(el2, 30.0)
    bpy.context.view_layer.update()
    check('positive/rotation_center', (el2.matrix_world.translation - elbow_before).length <= 1e-9)
    check('positive/rotation_tip', (forearm.matrix_world.translation - (rot @ tip_before)).length <= 1e-6)
    clear_pivot_rotation(el2)
    bpy.context.view_layer.update()
    el2.location.z += 0.2
    moved = pivot_report(root, 10.0)
    er = [p for p in moved['pivots'] if p['name'] == 'P_elbow'][0]
    check('negative/location_moved', not moved['ok'] and er['location_error'] is not None and er['location_error'] > 1e-6)
    el2.location.z -= 0.2

    _clear()
    root = make_empty('root_new', (0, 0, 0), bpy.context.scene.collection)
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    fresh = bpy.context.object
    fresh.name = 'fresh'
    fresh.location = (1, 2, 3)
    parent_keep_world(fresh, root)
    check('positive/new_object_parent', (fresh.matrix_world.translation - Vector((1, 2, 3))).length <= 1e-9)

    _clear()
    root = bpy.data.objects.new('root', None)
    bpy.context.scene.collection.objects.link(root)
    hinge = add_pivot('hinge', (0, 0, 0), 'Y', parent=root, range_deg=(0, 60))
    rod = _cube('rod', (1, 0, 0))
    rod.scale = (1.0, 0.1, 0.1)
    parent_keep_world(rod, hinge)
    stop = _cube('stop', (1.2, 0, -0.7))
    stop.scale = (0.3, 0.2, 0.3)
    set_pivot_angle(hinge, 35.0)
    bpy.context.view_layer.update()
    check('positive/sweep_setup_hits', bool(meshquery.overlap_pairs([rod], [stop])))
    clear_pivot_rotation(hinge)
    bpy.context.view_layer.update()
    ref = sweep_interference(hinge, 0, 60, 12, refine=True)
    brute = sweep_interference(hinge, 0, 60, 2400, refine=False)
    first_ref = ref['intervals'][0]['lo_deg'] if ref['intervals'] else None
    first_brute = brute['intervals'][0]['lo_deg'] if brute['intervals'] else None
    check('positive/sweep_refine', first_ref is not None and first_brute is not None
          and abs(first_ref - first_brute) <= ref['resolution_deg'] / 16.0 + brute['resolution_deg'])

    _clear()
    root, sh, el, wr, upper, fore, hand = _chain()
    fore.parent = root
    fore.matrix_parent_inverse = root.matrix_world.inverted()
    hand.parent = root
    hand.matrix_parent_inverse = root.matrix_world.inverted()
    bad = pivot_report(root, 10.0, expect={'elbow': ['fore']})
    elbow = [p for p in bad['pivots'] if p['name'] == 'elbow'][0]
    check('negative/wrong_parent', not bad['ok'] and 'fore' in elbow['missing'])
    bad2 = pivot_report(root, 10.0)
    elbow2 = [p for p in bad2['pivots'] if p['name'] == 'elbow'][0]
    check('negative/wrong_parent_empty', not bad2['ok'] and elbow2['empty_pivot'])

    _clear()
    root = bpy.data.objects.new('root', None)
    bpy.context.scene.collection.objects.link(root)
    pivot = add_pivot('pivot', (0, 0, 0), 'Z', parent=root, range_deg=(0, 60))
    arm = _cube('arm', (1, 0, 0))
    parent_keep_world(arm, pivot)
    static = bpy.data.objects.new('static_mirror', None)
    bpy.context.scene.collection.objects.link(static)
    static.location = (5, 0, 0)
    md = arm.modifiers.new('Mirror_X', 'MIRROR')
    md.use_axis = (True, False, False)
    md.mirror_object = static
    mir = pivot_report(root, 30.0)
    check('negative/external_mirror',
          not mir['ok'] and mir['pivots'][0]['rigid_follow_error'] > 1e-3)

    _clear()
    root = bpy.data.objects.new('root', None)
    bpy.context.scene.collection.objects.link(root)
    pivot = add_pivot('pivot', (0, 0, 0), 'Z', parent=root, range_deg=(0, 60))
    arm = _cube('arm', (1, 0, 0))
    parent_keep_world(arm, pivot)
    arm.data.materials.append(_material('MAT_WORLD', world=True))
    wm = pivot_report(root, 10.0)
    p0 = wm['pivots'][0]
    check('negative/world_material',
          not wm['ok'] and 'MAT_WORLD' in p0['materials']['world'])
    wm_ok = pivot_report(root, 10.0, allow_world_materials=('MAT_WORLD',))
    check('positive/world_material_allowed', wm_ok['ok'])

    _clear()
    root = bpy.data.objects.new('root', None)
    bpy.context.scene.collection.objects.link(root)
    hinge = add_pivot('hinge', (0, 0, 0), 'Z', parent=root, range_deg=(0, 60))
    pin = _cube('pin', (0, 0, 0), size=0.6)
    hole = _cube('hole', (0, 0, 0), size=0.8)
    parent_keep_world(pin, hinge)
    hit = sweep_interference(hinge, 0, 60, 12, refine=False)
    allowed = sweep_interference(hinge, 0, 60, 12, allow=[('pin', 'hole')], refine=False)
    check('negative/designed_contact', hit['hits'] >= 1)
    check('positive/designed_contact_allowed',
          allowed['hits'] == 0 and bool(allowed['allowed_contacts']))
    refined = sweep_interference(hinge, 0, 60, 12, refine=True)
    check('positive/refine_runs', refined['hits'] >= 1 and abs(refined['resolution_deg'] - 5.0) < 1e-9)

    _clear()
    root = bpy.data.objects.new('root', None)
    bpy.context.scene.collection.objects.link(root)
    hinge = add_pivot('hinge', (0, 0, 0), 'Z', parent=root, range_deg=(0, 60))
    arm = _cube('arm', (1, 0, 0), size=0.4)
    far = _cube('far', (5, 0, 0), size=0.4)
    parent_keep_world(arm, hinge)
    clean = sweep_interference(hinge, steps=12, refine=False)
    check('positive/no_interference', clean['hits'] == 0)
    check('positive/range_fallback', abs(clean['lo_deg']) < 1e-9 and abs(clean['hi_deg'] - 60.0) < 1e-9)

    neg = {'wrong_parent': checks['negative/wrong_parent'],
           'external_mirror': checks['negative/external_mirror'],
           'world_material': checks['negative/world_material'],
           'designed_contact': checks['negative/designed_contact']}
    return {'checks': checks, 'negative': neg,
            'measurements': {'chain_locations': declared_locs,
                             'sweep_first_contact': {'refined': first_ref, 'brute': first_brute,
                                                     'resolution': ref['resolution_deg']}}}


def cli():
    '''CLI 入口：直接跑与经 rigcheck.py --selftest 都走这里，输出与退出码一致。'''
    result = selftest()
    checks = result['checks']
    ok = sum(1 for v in checks.values() if v)
    for name, value in checks.items():
        if not value:
            print('  FAIL', name)
    print('self-test: %d/%d pass' % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    sys.exit(cli())
