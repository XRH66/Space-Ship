# -*- coding: utf-8 -*-
"""tools/export_detail_anchors.py —— 从 v11 正式模型导出全船 5 大区域精确 Object-Space 投影锚点与顶/侧正交线框底图。

坐标系统一规则（与 mat_ship_core._inject_ortho_detail_layer 1:1 严格对齐）：
- TOP_XY（右手系俯视，+Z 朝向观察者，船头 -Y 在左，船尾 +Y 在右）：
  * u_px = (y - y_min) / (y_max - y_min) * W      <-> Blender U = mr(wy, y_min, y_max, 0.0, 1.0)
  * v_px = (x - x_min) / (x_max - x_min) * H      <-> Blender V = mr(wx, x_min, x_max, 1.0, 0.0)
    （即 -X 左舷在图上方 v_px=0 / V=1，+X 右舷在图下方 v_px=H / V=0）
- SIDE_YZ（右舷侧视，+X 朝向观察者，船头 -Y 在左，船尾 +Y 在右，+Z 朝上）：
  * u_px = (y - y_min) / (y_max - y_min) * W      <-> Blender U = mr(wy, y_min, y_max, 0.0, 1.0)
  * v_px = (1.0 - (z - z_min) / (z_max - z_min)) * H <-> Blender V = mr(wz, z_min, z_max, 0.0, 1.0)
"""
import json
import os
import bpy
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX_DIR = os.path.join(ROOT, "build", "textures")
os.makedirs(TEX_DIR, exist_ok=True)


def collect_polys(objs, mode="TOP_XY"):
    deps = bpy.context.evaluated_depsgraph_get()
    polys = []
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
            pts = [(M @ me.vertices[vi].co) for vi in poly.vertices]
            if mode == "TOP_XY":
                if n.z >= 0.40:
                    polys.append((o.name, [(p.x, p.y) for p in pts]))
            else:  # SIDE_YZ (+X 右舷外立面，含正视外侧与微小斜坡)
                if n.x >= 0.45 and sum(p.x for p in pts) / len(pts) > 0.0:
                    polys.append((o.name, [(p.y, p.z) for p in pts]))
        eo.to_mesh_clear()
    bbox = {
        "x": [round(min(xs), 3), round(max(xs), 3)] if xs else [0, 0],
        "y": [round(min(ys), 3), round(max(ys), 3)] if ys else [0, 0],
        "z": [round(min(zs), 3), round(max(zs), 3)] if zs else [0, 0],
    }
    return bbox, per_obj, polys


def draw_guide(polys, mode, bounds, out_path, W=2048, H=1024):
    im = Image.new("RGB", (W, H), (18, 20, 24))
    dr = ImageDraw.Draw(im)
    y0, y1, b0, b1 = bounds

    # 1m 网格线
    for ym in range(int(y0) - 1, int(y1) + 2):
        u = int((ym - y0) / (y1 - y0) * W)
        if 0 <= u < W:
            dr.line([(u, 0), (u, H)], fill=(34, 38, 46), width=1)
    for bm in range(int(b0) - 1, int(b1) + 2):
        if mode == "TOP_XY":
            v = int((bm - b0) / (b1 - b0) * H)
        else:
            v = int((1.0 - (bm - b0) / (b1 - b0)) * H)
        if 0 <= v < H:
            col = (74, 48, 48) if bm == 0 else (34, 38, 46)
            dr.line([(0, v), (W, v)], fill=col, width=1)

    palette = {}
    cols = [
        (78, 52, 34), (62, 72, 86), (86, 62, 42), (52, 68, 76),
        (72, 58, 48), (58, 62, 78), (82, 48, 38), (48, 72, 64),
    ]
    for name, pts in polys:
        if name not in palette:
            palette[name] = cols[len(palette) % len(cols)]
        if mode == "TOP_XY":
            px = [((y - y0) / (y1 - y0) * W, (x - b0) / (b1 - b0) * H) for (x, y) in pts]
        else:
            px = [((y - y0) / (y1 - y0) * W, (1.0 - (z - b0) / (b1 - b0)) * H) for (y, z) in pts]
        if len(px) >= 3:
            dr.polygon(px, fill=palette[name], outline=(135, 150, 170))
    im.save(out_path)


def main():
    blend = os.path.join(ROOT, "build", "epochs", "ship_v11_epoch2_damaged.blend")
    bpy.ops.wm.open_mainfile(filepath=blend)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]

    specs = {
        "top_fwd": {
            "mode": "TOP_XY",
            "objs": [o for o in meshes if o.name.startswith("FWD_") and any(m and "Orange" in m.name for m in o.data.materials)],
            "bounds": (-23.0, 8.4, -6.8, 6.8),
            "tex": (4096, 2048),
            "guide": (2048, 1024),
        },
        "top_spd": {
            "mode": "TOP_XY",
            "objs": [o for o in meshes if o.name.startswith("SPD_")],
            "bounds": (-11.5, 22.0, -4.2, 4.2),
            "tex": (4096, 1024),
            "guide": (2048, 512),
        },
        "side_fwd_pod": {
            "mode": "SIDE_YZ",
            "objs": [o for o in meshes if o.name.startswith(("FWD_cheek", "FWD_deck_fwd", "FWD_deck_aft", "POD_a1a"))],
            "bounds": (-17.5, -5.0, -3.5, 5.2),
            "tex": (4096, 2816),
            "guide": (2048, 1408),
        },
        "side_cargo": {
            "mode": "SIDE_YZ",
            "objs": [o for o in meshes if o.name.startswith(("POD_cargo", "POD_waist_upper"))],
            "bounds": (-10.0, 1.6, -4.5, 3.4),
            "tex": (4096, 2816),
            "guide": (2048, 1408),
        },
        "side_eng": {
            "mode": "SIDE_YZ",
            "objs": [o for o in meshes if o.name.startswith(("ENG_upper", "ENG_pod"))],
            "bounds": (10.2, 23.2, -3.5, 7.0),
            "tex": (4096, 3328),
            "guide": (2048, 1664),
        },
    }

    anchors = {}
    for gname, cfg in specs.items():
        bbox, per_obj, polys = collect_polys(cfg["objs"], mode=cfg["mode"])
        y0, y1, b0, b1 = cfg["bounds"]
        gw, gh = cfg["guide"]
        gpath = os.path.join(TEX_DIR, f"guide_{gname}.png")
        draw_guide(polys, cfg["mode"], cfg["bounds"], gpath, W=gw, H=gh)
        anchors[gname] = {
            "mode": cfg["mode"],
            "count": len(cfg["objs"]),
            "bbox": bbox,
            "proj": {
                "axis": cfg["mode"],
                "y_min": y0, "y_max": y1,
                ("x_min" if cfg["mode"] == "TOP_XY" else "z_min"): b0,
                ("x_max" if cfg["mode"] == "TOP_XY" else "z_max"): b1,
                "tex_w": cfg["tex"][0], "tex_h": cfg["tex"][1],
            },
            "objects": per_obj,
        }

    out_json = os.path.join(TEX_DIR, "ship_detail_anchors.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(anchors, f, indent=2, ensure_ascii=False)
    print("ANCHORS_5_EXPORTED", out_json)
    for k, v in anchors.items():
        print(f"  {k} ({v['mode']}): {v['count']} objs, bbox={v['bbox']}, proj={v['proj']}")


if __name__ == "__main__":
    main()
