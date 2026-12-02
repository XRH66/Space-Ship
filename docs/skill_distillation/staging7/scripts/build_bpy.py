# -*- coding: utf-8 -*-
"""build_bpy.py -- turn a ``meshbuild.Collector`` into a Blender object (bpy).

The adapter layer for the pure mesh builder.  Everything that needs Blender
lives here; the collector, the primitives and the section kit stay importable
without ``bpy``.

Material slots: a collector's faces carry opaque *slot keys*.  ``finish``
appends one material per slot actually used, in sorted order, and rewrites each
face's ``material_index`` to the local index.  Pass ``materials`` as a dict
``{slot: Material}`` (any hashable key) or as a list (slot keys are then the
indices).

``seal=True`` fills boundary edges before the bevel: the usual workflow is to
build an open shell and close it once, instead of closing every piece by hand.

``mathutils_triangulator`` is the hole-aware tessellator to inject into
``prims.plate_holes``.  It wraps ``mathutils.geometry.tessellate_polygon``
and returns point triples, so a plate rebuilt through it gets the **same**
triangulation as the source kit did.

Run inside Blender:
  blender -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python build_bpy.py -- --selftest
"""
import math
import os
import sys

# Blender's --python does not add the script directory to sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh
import bpy
from mathutils import Matrix, Vector

from meshbuild import Collector
from prims import prism

__all__ = [
    "add_bevel", "finish", "extrude", "surface_patch",
    "matrix_from", "mathutils_triangulator",
]


def matrix_from(m):
    """16 floats (row-major) or a nested 4x4 -> ``mathutils.Matrix``."""
    if m is None:
        return Matrix.Identity(4)
    if len(m) == 16 and not isinstance(m[0], (list, tuple)):
        f = [float(x) for x in m]
        return Matrix([f[0:4], f[4:8], f[8:12], f[12:16]])
    return Matrix([[float(x) for x in row] for row in m[:4]])


def mathutils_triangulator(loops):
    """Hole-aware tessellator: loops of ``(u, v)`` -> point triples.

    Wraps ``mathutils.geometry.tessellate_polygon``.  Winding does not matter
    to it; the returned points are copies, so the caller may weld them into a
    collector without worrying about shared objects.
    """
    from mathutils.geometry import tessellate_polygon

    vs = [[Vector((float(p[0]), float(p[1]), 0.0)) for p in lp] for lp in loops]
    flat = [v for lp in vs for v in lp]
    out = []
    for tri in tessellate_polygon(vs):
        pts = [flat[q] if isinstance(q, int) else q for q in tri]
        out.append(tuple((p.x, p.y) for p in pts))
    return out


def add_bevel(ob, width, segments=3, angle_deg=40.0):
    """Angle-limited bevel + weighted normals (no-op for a zero width)."""
    if not width or width <= 0:
        return None
    b = ob.modifiers.new('BEVEL', 'BEVEL')
    b.width = float(width)
    b.segments = int(segments)
    b.limit_method = 'ANGLE'
    b.angle_limit = math.radians(angle_deg)
    b.use_clamp_overlap = True
    wn = ob.modifiers.new('WN', 'WEIGHTED_NORMAL')
    wn.keep_sharp = True
    return b


def _resolve_material(materials, slot):
    if isinstance(materials, dict):
        if slot not in materials:
            raise KeyError('no material for slot %r' % (slot,))
        return materials[slot]
    try:
        return materials[int(slot)]
    except (TypeError, ValueError, IndexError):
        raise KeyError('no material for slot %r' % (slot,))


def finish(name, e, collection, materials, bevel=0.0, seal=False, bevel_segments=3, smooth=False):
    """Create a mesh object from a collector.

    Raises when ``from_pydata`` loses or adds polygons (the usual sign of a
    malformed face), instead of shipping a silently broken mesh.
    """
    me = bpy.data.meshes.new(name)
    me.from_pydata(e.v, [], e.f)
    if len(me.polygons) != len(e.f):
        raise RuntimeError('%s: faces %d/%d' % (name, len(me.polygons), len(e.f)))
    used = sorted(set(e.fm), key=lambda s: (type(s).__name__, s))
    for slot in used:
        me.materials.append(_resolve_material(materials, slot))
    loc = {slot: k for k, slot in enumerate(used)}
    for k, poly in enumerate(me.polygons):
        poly.material_index = loc[e.fm[k]]
        poly.use_smooth = bool(smooth)
    me.validate(verbose=False)
    me.update()
    ob = bpy.data.objects.new(name, me)
    collection.objects.link(ob)

    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if seal:
        edges = [ed for ed in bm.edges if len(ed.link_faces) == 1]
        if edges:
            bmesh.ops.holes_fill(bm, edges=edges, sides=0)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()

    if bevel and bevel > 0:
        add_bevel(ob, bevel, segments=bevel_segments)
    return ob


def extrude(name, collection, poly2d, axis, a0, a1, slot, materials,
            bevel=0.0, seal=True, bevel_segments=3):
    """A single closed prism, dropped straight into the scene."""
    e = Collector()
    prism(e, poly2d, axis, a0, a1, slot)
    return finish(name, e, collection, materials, bevel=bevel, seal=seal,
                  bevel_segments=bevel_segments)


def surface_patch(section, name, collection, facets, s0, s1, v0, v1, d0, d1, slot, materials,
                  bevel=0.0, seal=True, bevel_segments=3):
    """Shell built from a section: offset the facet chain twice, extrude along the axis."""
    from poly2d import dedupe_poly          # 闭多边形去重
    from polyline import offset_path        # 开路径偏移（miter），在 polyline 里

    path = section.path_of(facets, v0, v1)
    a = offset_path(path, d0)
    b = offset_path(path, d1)
    e = Collector()
    prism(e, dedupe_poly(a + b[::-1]), section.axis, s0, s1, slot)
    return finish(name, e, collection, materials, bevel=bevel, seal=seal,
                  bevel_segments=bevel_segments)


def _selftest():
    ok = 0
    bad = []

    def check(name, cond, detail=''):
        nonlocal ok
        if cond:
            ok += 1
            print('  ok   %s %s' % (name, detail))
        else:
            bad.append(name)
            print('  FAIL %s %s' % (name, detail))

    scene = bpy.context.scene
    col = bpy.data.collections.new('SELFTEST_COL')
    scene.collection.children.link(col)
    mats = {}
    for key, rgba in (('a', (1.0, 0.2, 0.2, 1.0)), ('b', (0.2, 1.0, 0.2, 1.0))):
        m = bpy.data.materials.new('MAT_' + key)
        m.use_nodes = True
        bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        bsdf.inputs['Base Color'].default_value = rgba
        mats[key] = m

    e = Collector()
    from meshbuild import box
    box(e, 0.0, 1.0, 0.0, 2.0, 0.0, 3.0, 'a')
    ob = finish('SELFTEST_BOX', e, col, mats)
    check('box object', ob is not None and ob.type == 'MESH')
    check('box verts/faces', len(ob.data.vertices) == 8 and len(ob.data.polygons) == 6,
          '%d/%d' % (len(ob.data.vertices), len(ob.data.polygons)))
    check('box material slots', [m.name for m in ob.data.materials] == ['MAT_a'],
          str([m.name for m in ob.data.materials]))
    check('box all slot 0', all(p.material_index == 0 for p in ob.data.polygons))
    check('box flat shaded', all(not p.use_smooth for p in ob.data.polygons))
    bbox = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    check('box bounds', abs(max(v.z for v in bbox) - 3.0) < 1e-9)

    e2 = Collector()
    box(e2, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 'b')
    box(e2, 0.5, 1.5, 0.0, 1.0, 0.0, 1.0, 'a')
    ob2 = finish('SELFTEST_TWO_SLOTS', e2, col, mats)
    check('slot reorder', [m.name for m in ob2.data.materials] == ['MAT_a', 'MAT_b'],
          str([m.name for m in ob2.data.materials]))
    idx = sorted(set(p.material_index for p in ob2.data.polygons))
    check('slot indices', idx == [0, 1], str(idx))

    ob3 = extrude('SELFTEST_PRISM', col, [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0)], 'x',
                  -0.5, 0.5, 'a', mats, bevel=0.01, seal=True)
    check('extrude verts', len(ob3.data.vertices) == 6, str(len(ob3.data.vertices)))
    bevel_mod = next((m for m in ob3.modifiers if m.type == 'BEVEL'), None)
    check('extrude bevel', bevel_mod is not None and abs(bevel_mod.width - 0.01) < 1e-6
          and bevel_mod.segments == 3 and bevel_mod.limit_method == 'ANGLE', str(bevel_mod))
    check('extrude weighted normal', any(m.type == 'WEIGHTED_NORMAL' for m in ob3.modifiers))

    # a box missing its lid: five faces, four boundary edges, seal adds the sixth
    open_box = Collector()
    b0 = [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (1.0, 1.0, 0.0), (0.0, 1.0, 0.0)]
    t0 = [(0.0, 0.0, 1.0), (1.0, 0.0, 1.0), (1.0, 1.0, 1.0), (0.0, 1.0, 1.0)]
    open_box.face(b0[::-1], 'a')
    for i in range(4):
        j = (i + 1) % 4
        open_box.quad(b0[i], b0[j], t0[j], t0[i], 'a')
    legacy = bpy.context.preferences.edit.use_global_undo
    bpy.context.preferences.edit.use_global_undo = False
    try:
        sealed = finish('SELFTEST_SEAL', open_box, col, mats, seal=True)
        check('seal closes shell', len(sealed.data.polygons) == 6, str(len(sealed.data.polygons)))
        bm = bmesh.new()
        bm.from_mesh(sealed.data)
        check('seal leaves no boundary', sum(1 for ed in bm.edges if len(ed.link_faces) == 1) == 0)
        bm.free()
    finally:
        bpy.context.preferences.edit.use_global_undo = legacy

    loops = [[(0.0, 0.0), (4.0, 0.0), (4.0, 2.0), (0.0, 2.0)],
             [(1.0, 0.5), (2.0, 0.5), (2.0, 1.5), (1.0, 1.5)]]
    tris = mathutils_triangulator(loops)
    area = 0.0
    for (a, b, c) in tris:
        area += abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) * 0.5
    check('triangulator covers', abs(area - 7.0) < 1e-9, '%.6f' % area)
    check('triangulator spacing', all(abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) > 1e-12
                                       for (a, b, c) in tris))

    m = matrix_from((1, 0, 0, 2, 0, 1, 0, 3, 0, 0, 1, 4, 0, 0, 0, 1))
    check('matrix_from', tuple(m.translation) == (2.0, 3.0, 4.0), str(tuple(m.translation)))

    # surface_patch：把截面上的一条面链偏移 d0 / d1 两次夹成薄壳，再沿轴挤出。
    # 用一个最小截面（矩形，取一条直的上边）→ 路径是直段、没有斜接，厚度是解析值 d1 - d0。
    try:
        from sectionkit import ConstantSection
        sec = ConstantSection([(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)],
                              {'top': (1, 2)}, axis='y')
        D0, D1, S0, S1 = 0.02, 0.05, 0.0, 0.4
        patch = surface_patch(sec, 'SELFTEST_PATCH', col, ['top'], S0, S1, None, None,
                              D0, D1, 'a', mats)
        check('surface_patch object', patch is not None and patch.type == 'MESH')
        bmp = bmesh.new()
        bmp.from_mesh(patch.data)
        check('surface_patch sealed',
              sum(1 for ed in bmp.edges if len(ed.link_faces) == 1) == 0,
              '%d boundary edges' % sum(1 for ed in bmp.edges if len(ed.link_faces) == 1))
        bmp.free()
        pb = [patch.matrix_world @ Vector(c) for c in patch.bound_box]
        ext = (max(v.x for v in pb) - min(v.x for v in pb),
               max(v.y for v in pb) - min(v.y for v in pb),
               max(v.z for v in pb) - min(v.z for v in pb))
        # 容差 2e-6：Collector 把顶点按 1e-6 归并（vid() 里 round(..., 6)），
        # 断言比这更严只会量到归并误差，量不到几何。
        check('surface_patch thickness = d1-d0', abs(ext[2] - (D1 - D0)) < 2e-6,
              '%.6f vs %.6f' % (ext[2], D1 - D0))
        check('surface_patch facet length / axis span',
              abs(ext[0] - 1.0) < 2e-6 and abs(ext[1] - (S1 - S0)) < 2e-6,
              '%.6f x %.6f' % (ext[0], ext[1]))
    except Exception as exc:                       # import 断了也要算 FAIL，不要炸掉整轮自检
        check('surface_patch runs', False, '%s: %s' % (type(exc).__name__, exc))

    total = ok + len(bad)
    print('[self-test] build_bpy: %d/%d pass' % (ok, total))
    if bad:
        print('[self-test] failing: ' + ', '.join(bad))
    return ok, len(bad)


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    if '--selftest' in sys.argv:
        p, f = _selftest()
        sys.exit(0 if f == 0 else 1)
    print(__doc__)