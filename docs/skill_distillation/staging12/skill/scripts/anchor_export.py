# -*- coding: utf-8 -*-
'''anchor_export.py -- evaluated mesh -> anchors, filtered 2D polygons, 1:1 guide.

The A step of a detail-map pass: measure the model, not the reference.  For
every object it records the world bbox and material names; for every face
whose world normal passes a threshold it records the projected polygon.  A
guide image draws those polygons on a 1 m grid in the same pixel frame as the
texture, so a painted map can be laid over it.

Projection axis, normal axis / threshold, face-side cutoff, world bounds,
texture and guide sizes and the palette are all arguments.  Run
``blender -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python anchor_export.py -- --selftest``.
'''
import json
import os
import sys

import bpy
from PIL import Image, ImageDraw


class Projection:
    '''One orthographic view: which axes become u/v and which normal passes.

    ``point_axes`` picks the two world axes written to the polygon (u, v).
    ``normal_axis`` / ``normal_min`` filter faces.  ``center_axis`` /
    ``center_min`` optionally keep only faces on one side of the asset.
    '''

    def __init__(self, *, name, point_axes, normal_axis, normal_min, bounds,
                 guide_size, texture_size, v_flip, center_axis=None,
                 center_min=None, palette=None, digits=3, uv_order=(0, 1)):
        self.name = str(name)
        self.point_axes = (int(point_axes[0]), int(point_axes[1]))
        self.normal_axis = int(normal_axis)
        self.normal_min = float(normal_min)
        self.bounds = tuple(float(v) for v in bounds)
        self.guide_size = (int(guide_size[0]), int(guide_size[1]))
        self.texture_size = (int(texture_size[0]), int(texture_size[1]))
        self.v_flip = bool(v_flip)
        self.center_axis = None if center_axis is None else int(center_axis)
        self.center_min = None if center_min is None else float(center_min)
        self.palette = list(palette) if palette else [
            (78, 52, 34), (62, 72, 86), (86, 62, 42), (52, 68, 76),
            (72, 58, 48), (58, 62, 78), (82, 48, 38), (48, 72, 64),
        ]
        self.digits = int(digits)
        self.uv_order = (int(uv_order[0]), int(uv_order[1]))
        if len(self.bounds) != 4 or len(self.point_axes) != 2:
            raise ValueError('bounds must be 4 values and point_axes 2')

    def project(self, point):
        u = point[self.uv_order[0]]
        v = point[self.uv_order[1]]
        b0, b1, c0, c1 = self.bounds
        w, h = self.guide_size
        tu = (u - b0) / (b1 - b0)
        tv = (v - c0) / (c1 - c0)
        if self.v_flip:
            tv = 1.0 - tv
        return tu * w, tv * h


def collect_polys(objs, projection):
    '''Evaluate objects and return (bbox, per_object, [(name, pts2d), ...]).'''
    deps = bpy.context.evaluated_depsgraph_get()
    polys = []
    xs, ys, zs = [], [], []
    per_obj = {}
    for ob in objs:
        eo = ob.evaluated_get(deps)
        me = eo.to_mesh()
        matrix = eo.matrix_world
        ox, oy, oz = [], [], []
        for v in me.vertices:
            p = matrix @ v.co
            ox.append(p.x)
            oy.append(p.y)
            oz.append(p.z)
            xs.append(p.x)
            ys.append(p.y)
            zs.append(p.z)
        if ox:
            per_obj[ob.name] = {
                'x': [round(min(ox), projection.digits), round(max(ox), projection.digits)],
                'y': [round(min(oy), projection.digits), round(max(oy), projection.digits)],
                'z': [round(min(oz), projection.digits), round(max(oz), projection.digits)],
                'mats': [m.name for m in ob.data.materials if m],
            }
        normal_matrix = matrix.to_3x3().inverted().transposed()
        for poly in me.polygons:
            n = (normal_matrix @ poly.normal).normalized()
            pts = [matrix @ me.vertices[vi].co for vi in poly.vertices]
            if n[projection.normal_axis] < projection.normal_min:
                continue
            if projection.center_axis is not None:
                center = sum(p[projection.center_axis] for p in pts) / len(pts)
                if center <= projection.center_min:
                    continue
            polys.append((ob.name, [(p[projection.point_axes[0]], p[projection.point_axes[1]]) for p in pts]))
        eo.to_mesh_clear()
    bbox = {
        'x': [round(min(xs), projection.digits), round(max(xs), projection.digits)] if xs else [0, 0],
        'y': [round(min(ys), projection.digits), round(max(ys), projection.digits)] if ys else [0, 0],
        'z': [round(min(zs), projection.digits), round(max(zs), projection.digits)] if zs else [0, 0],
    }
    return bbox, per_obj, polys


def draw_guide(polys, projection, out_path=None):
    '''Render the filtered polygons over a 1 m grid; returns the image.'''
    w, h = projection.guide_size
    im = Image.new('RGB', (w, h), (18, 20, 24))
    dr = ImageDraw.Draw(im)
    y0, y1, b0, b1 = projection.bounds
    for mark in range(int(y0) - 1, int(y1) + 2):
        u = int((mark - y0) / (y1 - y0) * w)
        if 0 <= u < w:
            dr.line([(u, 0), (u, h)], fill=(34, 38, 46), width=1)
    for mark in range(int(b0) - 1, int(b1) + 2):
        t = (mark - b0) / (b1 - b0)
        v = int((1.0 - t if projection.v_flip else t) * h)
        if 0 <= v < h:
            col = (74, 48, 48) if mark == 0 else (34, 38, 46)
            dr.line([(0, v), (w, v)], fill=col, width=1)
    palette = {}
    for name, pts in polys:
        if name not in palette:
            palette[name] = projection.palette[len(palette) % len(projection.palette)]
        px = [projection.project((i, j)) for i, j in pts]
        if len(px) >= 3:
            dr.polygon(px, fill=palette[name], outline=(135, 150, 170))
    if out_path:
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        im.save(out_path)
    return im


def build_anchor_document(groups, tex_dir=None):
    '''groups: {name: {'objs': [...], 'projection': Projection}} -> JSON doc.'''
    doc = {}
    for name, cfg in groups.items():
        projection = cfg['projection']
        bbox, per_obj, polys = collect_polys(cfg['objs'], projection)
        if tex_dir is not None:
            draw_guide(polys, projection, os.path.join(tex_dir, 'guide_%s.png' % name))
        y0, y1, b0, b1 = projection.bounds
        doc[name] = {
            'mode': projection.name,
            'count': len(cfg['objs']),
            'bbox': bbox,
            'proj': {
                'axis': projection.name,
                'u_min': y0, 'u_max': y1, 'v_min': b0, 'v_max': b1,
                'v_flip': projection.v_flip,
                'tex_w': projection.texture_size[0],
                'tex_h': projection.texture_size[1],
            },
            'objects': per_obj,
        }
    return doc


def save_anchor_document(doc, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(doc, f, indent=2, ensure_ascii=False)
    return path


def _selftest():
    import math
    import tempfile
    checks = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    scene = bpy.context.scene
    made = []
    for i, (x, y, z) in enumerate(((0, 0, 0), (4, 0, 0), (0, 4, 0))):
        bpy.ops.mesh.primitive_cube_add(size=2.0, location=(x, y, z))
        ob = bpy.context.object
        ob.name = 'probe_%d' % i
        made.append(ob)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    tip = bpy.context.object
    tip.name = 'tilted'
    tip.rotation_euler = (math.radians(35.0), 0.0, 0.0)
    made.append(tip)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-3, 0, 0))
    neg = bpy.context.object
    neg.name = 'probe_neg'
    made.append(neg)
    top = Projection(name='TOP', point_axes=(0, 1), normal_axis=2, normal_min=0.40,
                     bounds=(-4, 8, -4, 8), guide_size=(160, 160),
                     texture_size=(320, 320), v_flip=False, uv_order=(1, 0))
    bbox, per_obj, polys = collect_polys(made, top)
    check('top bbox', bbox['x'][0] <= -1.0 and bbox['x'][1] >= 5.0)
    check('per object', len(per_obj) == 5 and 'probe_0' in per_obj)
    check('top faces', len(polys) >= 4)
    side = Projection(name='SIDE', point_axes=(1, 2), normal_axis=0, normal_min=0.45,
                      bounds=(-4, 8, -4, 8), guide_size=(160, 160),
                      texture_size=(320, 320), v_flip=True, center_axis=0, center_min=0.0)
    _, _, side_polys = collect_polys(made, side)
    names = {n for n, _ in side_polys}
    check('side filter', 'probe_1' in names and 'tilted' in names and 'probe_neg' not in names)
    img = draw_guide(polys, top)
    check('guide size', img.size == (160, 160))
    out_base = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'parity', '_out'))
    if not os.path.isdir(out_base):
        out_base = None
    with tempfile.TemporaryDirectory(dir=out_base) as tmp:
        path = os.path.join(tmp, 'g.png')
        draw_guide(polys, top, path)
        check('guide saved', os.path.isfile(path) and os.path.getsize(path) > 0)
        doc = build_anchor_document({'top': {'objs': made, 'projection': top}}, tmp)
        check('document keys', 'top' in doc and doc['top']['count'] == 5)
        save_anchor_document(doc, os.path.join(tmp, 'a.json'))
        check('document saved', os.path.getsize(os.path.join(tmp, 'a.json')) > 0)
    for ob in made:
        bpy.data.objects.remove(ob, do_unlink=True)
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
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for tok in args:
        if tok.startswith('--') and tok != '--selftest':
            print('不认识的参数：%s（anchor_export 只认 --selftest）' % tok, file=sys.stderr)
            raise SystemExit(2)
    if '--selftest' in args:
        sys.exit(0 if _selftest() else 1)
    print(__doc__)