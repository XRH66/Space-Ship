# -*- coding: utf-8 -*-
'''rigcheck.py -- evidence for an assembly rig: pivot_report, interference sweep.

`pivot_report` rotates one pivot at a time and compares **evaluated** geometry:
descendant vertices are measured in that pivot's local space before and after
(a wrongly parented child, or a mirror pointing at a static object, shows up
as a real error); non-descendants are measured in world space.  Materials
that still read New Geometry Position/Normal are reported as failures unless
named in ``allow_world_materials``.  The optional ``expect`` table declares
which meshes must follow each pivot.  Every pivot is also checked against
``location_declared`` (recorded by ``rigkit.add_pivot``); a missing declaration
is listed in ``pivots_without_location``.

`sweep_interference` samples a travel range, reports angle intervals, accepts
a designed-contact allow list, and can bisect interval ends down to
``resolution_deg / 16``.

Run ``blender -b --factory-startup --python rigcheck.py -- --selftest``.
'''
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy
import numpy as np
from mathutils import Vector

import meshquery
from rigkit import (add_pivot, axis_vector, clear_pivot_rotation, descendant_meshes,
                    make_empty, parent_keep_world, pivot_path, pivot_rotation_matrix,
                    restore_rotation, rotation_state, set_pivot_angle)

def _world_points(ob, deps):
    ev = ob.evaluated_get(deps)
    me = ev.to_mesh()
    try:
        M = np.array(ev.matrix_world, dtype=np.float64)
        co = np.array([v.co[:] for v in me.vertices], dtype=np.float64).reshape(-1, 3)
        if co.size == 0:
            return np.zeros((0, 3), np.float64)
        return co @ M[:3, :3].T + M[:3, 3]
    finally:
        ev.to_mesh_clear()

def _local_points(ob, pivot, deps):
    world = _world_points(ob, deps)
    if world.shape[0] == 0:
        return world
    P = np.array(pivot.matrix_world, dtype=np.float64)
    inv = np.linalg.inv(P)
    hom = np.hstack([world, np.ones((world.shape[0], 1))])
    return (inv @ hom.T).T[:, :3]

def _max_delta(a, b):
    if a.shape != b.shape:
        return 1e9
    if a.shape[0] == 0:
        return 0.0
    return float(np.max(np.linalg.norm(a - b, axis=1)))

def _material_spaces(materials):
    world, obj = set(), set()
    world_links = object_links = 0
    for mat in materials:
        if not mat.use_nodes or not mat.node_tree:
            continue
        for link in mat.node_tree.links:
            src, sock = link.from_node.type, link.from_socket.name
            if src == 'NEW_GEOMETRY' and sock in ('Position', 'Normal'):
                world.add(mat.name)
                world_links += 1
            elif src == 'TEX_COORD' and sock in ('Object', 'Normal'):
                obj.add(mat.name)
                object_links += 1
    return sorted(world), sorted(obj), world_links, object_links

def pivot_report(root, test_angle=15.0, tol=1e-6, *, expect=None,
                 allow_world_materials=()):
    '''Rotate one pivot at a time and return evidence as a JSON-ready dict.

    ``expect`` maps a pivot name to every mesh that must be in its subtree.
    When omitted, an empty pivot is a failure and static meshes are listed for
    a human.  ``allow_world_materials`` exempts named materials from the
    object-space requirement.
    '''
    pivots = [ob for ob in bpy.data.objects
              if ob.get('is_pivot') and pivot_path(root, ob).split('/')[0] == root.name]
    pivots.sort(key=lambda ob: pivot_path(root, ob))
    states = {p.name: rotation_state(p) for p in pivots}
    all_meshes = [ob for ob in bpy.data.objects if ob.type == 'MESH']
    expected = None if expect is None else {k: set(v) for k, v in expect.items()}
    allowed = set(allow_world_materials)
    records = []
    for pivot in pivots:
        subtree_objs = descendant_meshes(pivot)
        subtree = {ob.name: ob for ob in subtree_objs}
        deps = bpy.context.evaluated_depsgraph_get()
        local_before = {name: _local_points(ob, pivot, deps) for name, ob in subtree.items()}
        world_before = {ob.name: _world_points(ob, deps) for ob in all_meshes if ob.name not in subtree}
        set_pivot_angle(pivot, test_angle)
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        rigid = 0.0
        for name, ob in subtree.items():
            rigid = max(rigid, _max_delta(local_before[name], _local_points(ob, pivot, deps)))
        away = 0.0
        for name, before in world_before.items():
            away = max(away, _max_delta(before, _world_points(bpy.data.objects[name], deps)))
        mats = {m.name: m for ob in subtree_objs for m in ob.data.materials if m}
        world_mats, object_mats, world_links, object_links = _material_spaces(mats.values())
        bad_world = [n for n in world_mats if n not in allowed]
        empty = not subtree
        if expected is None:
            missing, unexpected = [], []
            base_ok = not empty
        else:
            want = expected.get(pivot.name, set())
            missing = sorted(want - set(subtree))
            unexpected = sorted(set(subtree) - want)
            base_ok = True
        range_deg = pivot.get('range_deg')
        declared = pivot.get('location_declared')
        location_known = declared is not None
        location_error = ((pivot.matrix_world.translation - Vector(declared)).length
                          if location_known else None)
        records.append({
            'name': pivot.name,
            'path': pivot_path(root, pivot),
            'axis': list(axis_vector(pivot.get('axis', 'X'))),
            'range_deg': list(range_deg) if range_deg is not None else None,
            'range_known': range_deg is not None,
            'location_declared': list(declared) if location_known else None,
            'location_known': location_known,
            'location_error': location_error,
            'descendants': len(subtree),
            'descendant_meshes': sorted(subtree),
            'rigid_follow_error': rigid,
            'non_descendant_drift': away,
            'empty_pivot': empty,
            'missing': missing,
            'unexpected': unexpected,
            'materials': {'world': world_mats, 'object': object_mats,
                          'world_links': world_links, 'object_links': object_links,
                          'allowed_world': sorted(allowed & set(world_mats))},
            'ok': (rigid <= tol and away <= tol and not bad_world and base_ok
                   and not missing and not unexpected
                   and (not location_known or location_error <= tol)),
        })
        clear_pivot_rotation(pivot)
        bpy.context.view_layer.update()
    for pivot in pivots:
        restore_rotation(pivot, states[pivot.name])
    bpy.context.view_layer.update()
    under = set()
    for pivot in pivots:
        under.update(ob.name for ob in descendant_meshes(pivot))
    static = sorted(ob.name for ob in all_meshes if ob.name not in under)
    no_range = sorted(r['name'] for r in records if not r['range_known'])
    no_location = sorted(r['name'] for r in records if not r['location_known'])
    unknown = sorted(set(expected) - {p.name for p in pivots}) if expected else []
    return {
        'root': root.name,
        'test_angle': float(test_angle),
        'tol': float(tol),
        'pivots': records,
        'static_meshes': static,
        'pivots_without_range': no_range,
        'pivots_without_location': no_location,
        'expect_unknown': unknown,
        'ok': all(r['ok'] for r in records) and not unknown,
    }

def _pair(a, b):
    return tuple(sorted((a, b)))

def _overlap_at(pivot, angle, pair):
    set_pivot_angle(pivot, angle)
    bpy.context.view_layer.update()
    a = bpy.data.objects.get(pair[0])
    b = bpy.data.objects.get(pair[1])
    if a is None or b is None:
        return False
    return bool(meshquery.overlap_pairs([a], [b]))

def _bisect_boundary(pivot, pair, outside, inside, target):
    '''Return the angle on the inside of a false/true edge.'''
    for _ in range(24):
        mid = 0.5 * (outside + inside)
        if _overlap_at(pivot, mid, pair):
            inside = mid
        else:
            outside = mid
        if abs(inside - outside) <= target:
            break
    return inside

def sweep_interference(pivot, lo_deg=None, hi_deg=None, steps=24, *,
                       allow=(), refine=True):
    '''Sample travel, report interfering intervals, honour designed contacts.

    ``lo_deg`` / ``hi_deg`` fall back to the pivot's ``range_deg``.  Pairs in
    ``allow`` are moved to ``allowed_contacts`` instead of ``intervals``; with
    ``refine`` the remaining interval ends are bisected to resolution/16.
    '''
    steps = int(steps)
    if steps < 1:
        raise ValueError('steps must be >= 1')
    if lo_deg is None or hi_deg is None:
        declared = pivot.get('range_deg')
        if lo_deg is not None or hi_deg is not None or declared is None or len(declared) != 2:
            raise ValueError('lo_deg/hi_deg omitted and pivot has no usable range_deg')
        lo_deg, hi_deg = float(declared[0]), float(declared[1])
    lo, hi = float(lo_deg), float(hi_deg)
    if lo > hi:
        lo, hi = hi, lo
    allowed = {_pair(*p) for p in allow}
    moving = descendant_meshes(pivot)
    moving_names = {ob.name for ob in moving}
    others = [ob for ob in bpy.data.objects if ob.type == 'MESH' and ob.name not in moving_names]
    state = rotation_state(pivot)
    samples = []
    for i in range(steps + 1):
        angle = lo + (hi - lo) * i / float(steps)
        set_pivot_angle(pivot, angle)
        bpy.context.view_layer.update()
        hits = {_pair(a, b) for a, b, _ in meshquery.overlap_pairs(moving, others)}
        samples.append((angle, hits))
    resolution = (hi - lo) / float(steps)
    tracks = {}
    for idx, (_, hits) in enumerate(samples):
        for pair in hits:
            tracks.setdefault(pair, []).append(idx)
    intervals, allowed_contacts = [], []
    for pair, idxs in tracks.items():
        runs = []
        run = [idxs[0]]
        for idx in idxs[1:]:
            if idx == run[-1] + 1:
                run.append(idx)
            else:
                runs.append(run)
                run = [idx]
        runs.append(run)
        for run in runs:
            rec = {'pair': list(pair), 'lo_deg': samples[run[0]][0], 'hi_deg': samples[run[-1]][0],
                   'i0': run[0], 'i1': run[-1]}
            (allowed_contacts if pair in allowed else intervals).append(rec)
    if refine:
        target = resolution / 16.0
        for rec in intervals:
            pair = tuple(rec['pair'])
            if rec['i0'] > 0:
                rec['lo_deg'] = _bisect_boundary(pivot, pair, samples[rec['i0'] - 1][0],
                                                 samples[rec['i0']][0], target)
            if rec['i1'] < len(samples) - 1:
                rec['hi_deg'] = _bisect_boundary(pivot, pair, samples[rec['i1'] + 1][0],
                                                 samples[rec['i1']][0], target)
    clear_pivot_rotation(pivot)
    restore_rotation(pivot, state)
    bpy.context.view_layer.update()
    for rec in intervals + allowed_contacts:
        rec.pop('i0', None)
        rec.pop('i1', None)
    intervals.sort(key=lambda r: (r['lo_deg'], r['pair']))
    allowed_contacts.sort(key=lambda r: (r['lo_deg'], r['pair']))
    return {'pivot': pivot.name, 'lo_deg': lo, 'hi_deg': hi, 'steps': steps,
            'resolution_deg': resolution, 'refined': bool(refine),
            'intervals': intervals, 'allowed_contacts': allowed_contacts,
            'hits': len(intervals), 'allowed_hits': len(allowed_contacts),
            'ok': not intervals}


if __name__ == '__main__':
    if '--selftest' in sys.argv:
        from rigcheck_selftest import selftest
        result = selftest()
        checks = result['checks']
        ok = sum(1 for v in checks.values() if v)
        for name, value in checks.items():
            if not value:
                print('  FAIL', name)
        print('self-test: %d/%d pass' % (ok, len(checks)))
        sys.exit(0 if ok == len(checks) else 1)
    print(__doc__)