# -*- coding: utf-8 -*-
"""tools/export_detail_anchors.py —— 从 v11 正式模型导出各区域精确 Object-Space 投影锚点与正交线框底图。

供 2.5D 表面工程细节贴图管线（Relief/Col/Decal）精确对齐，绝不修改任何网格。
"""
import json
import os
import bpy
from mathutils import Vector
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX_DIR = os.path.join(ROOT, "build", "textures")
os.makedirs(TEX_DIR, exist_ok=True)


def world_verts_and_top_polys(objs, nz_thresh=0.45):
    """收集对象集合在世界/船体坐标系下的顶点与朝上面片（含 Mirror_X 后的对称双侧）。"""
    deps = bpy.context.evaluated_depsgraph_get()
    polys_xy = []
    xs, ys, zs = [], [], []
    per_obj = {}
    for o in objs:
        eo = o.evaluated_get(deps)
        me = eo.to_mesh()
        M = eo.matrix_world
        ox, oy, oz = [], [], []
        for v in me.vertices:
            p = M @ v.co
            ox.append(p.x); oy.append(p.y); oz.append(p.z)
            xs.append(p.x); ys.append(p.y); zs.append(p.z)
        if ox:
            per_obj[o.name] = {
                "x": [round(min(ox), 3), round(max(ox), 3)],
                "y": [round(min(oy), 3), round(max(oy), 3)],
                "z": [round(min(oz), 3), round(max(oz), 3)],
                "mats": [m.name for m in o.data.materials if m],
            }
        nm = M.to_3x3().inverted().transposed()
        for poly in me.polygons:
            n = (nm @ poly.normal).normalized()
            if n.z >= nz_thresh:
                pts = [(M @ me.vertices[vi].co) for vi in poly.vertices]
                polys_xy.append((o.name, [(p.x, p.y) for p in pts]))
        eo.to_mesh_clear()
    bbox = {
        "x": [round(min(xs), 3), round(max(xs), 3)] if xs else [0, 0],
        "y": [round(min(ys), 3), round(max(ys), 3)] if ys else [0, 0],
        "z": [round(min(zs), 3), round(max(zs), 3)] if zs else [0, 0],
    }
    return bbox, per_obj, polys_xy


def draw_top_guide(polys_xy, y_min, y_max, x_min, x_max, out_path, W=2048, H=1024):
    """绘制正交顶视 (U=Y -> [0..W], V=X -> [0..H]) 真实面片轮廓底图，供自检对齐。"""
    im = Image.new("RGB", (W, H), (18, 20, 24))
    dr = ImageDraw.Draw(im)
    # 1m 网格线
    for ym in range(int(y_min) - 1, int(y_max) + 2):
        u = int((ym - y_min) / (y_max - y_min) * W)
        if 0 <= u < W:
            dr.line([(u, 0), (u, H)], fill=(34, 38, 46), width=1)
    for xm in range(int(x_min) - 1, int(x_max) + 2):
        v = int((1.0 - (xm - x_min) / (x_max - x_min)) * H)
        if 0 <= v < H:
            col = (70, 50, 50) if xm == 0 else (34, 38, 46)
            dr.line([(0, v), (W, v)], fill=col, width=1)

    # 绘制真实面片填充 + 边框
    palette = {}
    cols = [
        (78, 52, 34), (62, 72, 86), (86, 62, 42), (52, 68, 76),
        (72, 58, 48), (58, 62, 78), (82, 48, 38), (48, 72, 64),
    ]
    for name, pts in polys_xy:
        if name not in palette:
            palette[name] = cols[len(palette) % len(cols)]
        px = [
            (
                (y - y_min) / (y_max - y_min) * W,
                (1.0 - (x - x_min) / (x_max - x_min)) * H,
            )
            for (x, y) in pts
        ]
        if len(px) >= 3:
            dr.polygon(px, fill=palette[name], outline=(130, 145, 165))
    im.save(out_path)


def main():
    blend = os.path.join(ROOT, "build", "epochs", "ship_v11_epoch2_damaged.blend")
    bpy.ops.wm.open_mainfile(filepath=blend)

    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    groups = {
        "top_fwd": [o for o in meshes if o.name.startswith("FWD_") and any(m and "Orange" in m.name for m in o.data.materials)],
        "top_spd": [o for o in meshes if o.name.startswith("SPD_")],
        "top_eng_upper": [o for o in meshes if o.name.startswith("ENG_upper") or o.name.startswith("ENG_top")],
        "side_pod_a1a": [o for o in meshes if o.name.startswith("POD_a1a")],
        "side_pod_cargo": [o for o in meshes if o.name.startswith("POD_cargo") or o.name.startswith("POD_waist")],
        "side_eng_pod": [o for o in meshes if o.name.startswith("ENG_pod")],
    }

    anchors = {}
    for gname, objs in groups.items():
        bbox, per_obj, polys_xy = world_verts_and_top_polys(objs)
        anchors[gname] = {
            "count": len(objs),
            "bbox": bbox,
            "objects": per_obj,
        }
        if gname == "top_fwd":
            # 精确投影盒（完整覆盖 FWD_bow_wedge 到 FWD_deck_aft_02，含 0.4m 边距）
            y0, y1 = -23.0, 8.4
            x0, x1 = -6.8, 6.8
            anchors[gname]["proj"] = {"axis": "TOP_XY", "y_min": y0, "y_max": y1, "x_min": x0, "x_max": x1, "tex_w": 4096, "tex_h": 2048}
            draw_top_guide(polys_xy, y0, y1, x0, x1, os.path.join(TEX_DIR, "guide_top_fwd.png"))
        elif gname == "top_spd":
            y0, y1 = -11.5, 22.0
            x0, x1 = -4.2, 4.2
            anchors[gname]["proj"] = {"axis": "TOP_XY", "y_min": y0, "y_max": y1, "x_min": x0, "x_max": x1, "tex_w": 4096, "tex_h": 1024}
            draw_top_guide(polys_xy, y0, y1, x0, x1, os.path.join(TEX_DIR, "guide_top_spd.png"))

    out_json = os.path.join(TEX_DIR, "ship_detail_anchors.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(anchors, f, indent=2, ensure_ascii=False)
    print("ANCHORS_EXPORTED", out_json)
    for k, v in anchors.items():
        print(f"  {k}: {v['count']} objs, bbox={v['bbox']}")


if __name__ == "__main__":
    main()
