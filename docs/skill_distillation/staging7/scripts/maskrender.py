# -*- coding: utf-8 -*-
'''maskrender.py -- Workbench flat masks and feature points for silhouette IoU.

Renders three orthographic RGBA views with a flat white material, a
transparent background and a Standard view transform, so the alpha channel is
the silhouette.  The same pass reads evaluated vertices and reports feature
points in world space; those feed ``silhouette_iou.compare`` without a second
geometry pass.

Camera placement, ortho scale, resolution, sensor fit, groups and feature
specs are arguments.  Run
``blender -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python maskrender.py -- --selftest``.
'''
import math
import os
import sys

import bpy
from mathutils import Vector


def setup_workbench(scene, *, single_color=(1.0, 1.0, 1.0), transparent=True,
                    view_transform='Standard'):
    '''Flat, unlit, transparent Workbench: alpha is the silhouette.'''
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.render.film_transparent = bool(transparent)
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.resolution_percentage = 100
    scene.display.shading.light = 'FLAT'
    scene.display.shading.color_type = 'SINGLE'
    scene.display.shading.single_color = single_color
    scene.display.shading.show_shadows = False
    scene.display.shading.show_cavity = False
    scene.view_settings.view_transform = view_transform
    return scene


def add_ortho_camera(scene, name, *, location, ortho_scale, resolution,
                     direction=None, rotation=None, sensor_fit='AUTO'):
    '''Create (or reuse) one orthographic camera and make it active.'''
    data = bpy.data.cameras.get(name) or bpy.data.cameras.new(name)
    cam = bpy.data.objects.get(name)
    if cam is None:
        cam = bpy.data.objects.new(name, data)
        scene.collection.objects.link(cam)
    cam.data = data
    data.type = 'ORTHO'
    data.ortho_scale = float(ortho_scale)
    data.sensor_fit = sensor_fit
    cam.location = Vector(location)
    if rotation is not None:
        cam.rotation_euler = rotation
    elif direction is not None:
        d = Vector(direction).normalized()
        cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    else:
        raise ValueError('view needs direction or rotation')
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = [int(v) for v in resolution]
    return cam


def render_views(scene, views, out_dir, prefix='model'):
    '''views: list of dicts with name/location/ortho_scale/resolution/...'''
    os.makedirs(out_dir, exist_ok=True)
    paths = {}
    for view in views:
        cam = add_ortho_camera(
            scene, view.get('camera', 'MASK_CAM'),
            location=view['location'], ortho_scale=view['ortho_scale'],
            resolution=view['resolution'], direction=view.get('direction'),
            rotation=view.get('rotation'), sensor_fit=view.get('sensor_fit', 'AUTO'))
        scene.camera = cam
        path = os.path.join(out_dir, '%s_%s.png' % (prefix, view['name']))
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        paths[view['name']] = path
    return paths


def evaluated_points(objects):
    '''World-space vertices of the evaluated meshes (modifiers included).'''
    deps = bpy.context.evaluated_depsgraph_get()
    points = []
    for ob in objects:
        if ob.type != 'MESH':
            continue
        ev = ob.evaluated_get(deps)
        me = ev.to_mesh()
        try:
            mw = ev.matrix_world
            points.extend([mw @ v.co for v in me.vertices])
        finally:
            ev.to_mesh_clear()
    return points


def feature_point(points, spec):
    '''One named feature from a point cloud; returns {axis: value}.'''
    if not points:
        return None
    kind = spec['kind']
    axis = int(spec['axis'])
    vals = [float(p[axis]) for p in points]
    out = {i: None for i in range(3)}
    if kind in ('min_tip', 'max_tip'):
        extreme = min(vals) if kind == 'min_tip' else max(vals)
        eps = float(spec.get('eps', 1e-4))
        sel = [p for p in points if abs(float(p[axis]) - extreme) <= eps]
        avg_axis = int(spec.get('avg_axis', (axis + 1) % 3))
        out[axis] = extreme
        out[avg_axis] = sum(float(p[avg_axis]) for p in sel) / len(sel)
    elif kind == 'bbox_center':
        for ax in spec.get('axes', (axis,)):
            ax = int(ax)
            v = [float(p[ax]) for p in points]
            out[ax] = 0.5 * (min(v) + max(v))
    elif kind == 'max_axis':
        out[axis] = max(vals)
    elif kind == 'min_axis':
        out[axis] = min(vals)
    else:
        raise ValueError('unknown feature kind %r' % kind)
    for ax, value in spec.get('fixed', {}).items():
        out[int(ax)] = float(value)
    return out


def feature_points(groups, specs, digits=3):
    '''groups: {name: [objects]}; specs: list of feature dicts.'''
    cache = {name: evaluated_points(objs) for name, objs in groups.items()}
    out = {}
    for spec in specs:
        pts = cache.get(spec['group'], [])
        fp = feature_point(pts, spec)
        if fp is None:
            out[spec['name']] = None
            continue
        out[spec['name']] = {
            'X': None if fp[0] is None else round(fp[0], digits),
            'Y': None if fp[1] is None else round(fp[1], digits),
            'Z': None if fp[2] is None else round(fp[2], digits),
        }
    return out


def _selftest():
    import tempfile
    checks = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    scene = bpy.context.scene
    setup_workbench(scene)
    made = []
    for i, (x, y, z) in enumerate(((0, 0, 0), (3, 0, 0), (0, 4, 0))):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, y, z))
        ob = bpy.context.object
        ob.name = 'part_%d' % i
        made.append(ob)
    views = [
        {'name': 'side', 'location': (20, 0, 0), 'direction': (-1, 0, 0),
         'ortho_scale': 10.0, 'resolution': (320, 240), 'sensor_fit': 'HORIZONTAL'},
        {'name': 'top', 'location': (0, 0, 20), 'rotation': (0.0, 0.0, math.pi / 2.0),
         'ortho_scale': 10.0, 'resolution': (240, 240), 'sensor_fit': 'HORIZONTAL'},
        {'name': 'front', 'location': (0, -20, 0), 'direction': (0, 1, 0),
         'ortho_scale': 10.0, 'resolution': (240, 240), 'sensor_fit': 'VERTICAL'},
    ]
    out_base = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'parity', '_out'))
    if not os.path.isdir(out_base):
        out_base = None
    with tempfile.TemporaryDirectory(dir=out_base) as tmp:
        paths = render_views(scene, views, tmp, prefix='mask')
        check('three files', len(paths) == 3 and all(os.path.getsize(p) > 0 for p in paths.values()))
    groups = {'all': made}
    specs = [
        {'name': 'low', 'group': 'all', 'kind': 'min_tip', 'axis': 2, 'avg_axis': 0},
        {'name': 'box', 'group': 'all', 'kind': 'bbox_center', 'axis': 0, 'axes': (0, 1)},
        {'name': 'high', 'group': 'all', 'kind': 'max_axis', 'axis': 1},
    ]
    fp = feature_points(groups, specs)
    check('tip z', abs(fp['low']['Z'] - (-0.5)) < 1e-3)
    check('bbox y', abs(fp['box']['Y'] - 2.0) < 1e-3)
    check('max y', abs(fp['high']['Y'] - 4.5) < 1e-3)
    check('fixed absent', fp['low']['X'] is not None and fp['low']['Y'] is None)
    ok = sum(1 for _, v in checks if v)
    for name, v in checks:
        if not v:
            print('  FAIL', name)
    print('self-test: %d/%d pass' % (ok, len(checks)))
    return ok == len(checks)


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    if '--selftest' in sys.argv:
        sys.exit(0 if _selftest() else 1)
    print(__doc__)