# -*- coding: utf-8 -*-
"""
tools/run_module.py —— 通用构件运行器（B0 起所有构件都用它）

用法:
  blender -b --factory-startup --python tools/run_module.py -- <模块路径> <输出名> [可选]
可选: --samples=N --res=WxH --views=side,top,front,oblique,close --no-render --no-save
做: 清空场景 -> 建集合 -> 调 module.build(ctx) -> 审计(非流形/退化/材质/三角面/包围盒/重叠/可见性)
    -> Cycles(OPTIX) 出图 renders/sample/<名>_<视图>.png -> 存 build/samples/<名>.blend
    -> 打印一行 DSH_RESULT {json}
"""
import bpy, bmesh, sys, os, json, math, importlib.util, random, time
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import spec
from modules import ship_kit as kit
from tools.asset_paths import guard_output

ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if len(ARGV) < 2:
    print("DSH_RESULT " + json.dumps({"ok": False, "error": "usage: ... -- <module.py> <name>"}))
    sys.exit(1)
MOD_PATH = ARGV[0] if os.path.isabs(ARGV[0]) else os.path.join(ROOT, ARGV[0])
OUT_NAME = ARGV[1]
OPT = {}
for a in ARGV[2:]:
    if a.startswith("--"):
        k, _, v = a[2:].partition("=")
        OPT[k] = v if v else True
SAMPLES = int(OPT.get("samples", 128))
RES = OPT.get("res", "1920x1080")
VIEWS = [v for v in str(OPT.get("views", "side,top,front,oblique,close,section")).split(",") if v]
VTRANS = str(OPT.get("view-transform", "Standard"))
LOOK = str(OPT.get("look", "None"))
DO_RENDER = not OPT.get("no-render")
DO_SAVE = not OPT.get("no-save")

RENDERS = os.path.join(ROOT, "renders", "sample")
SAMPLES_DIR = os.path.join(ROOT, "build", "samples")
os.makedirs(RENDERS, exist_ok=True)
os.makedirs(SAMPLES_DIR, exist_ok=True)


# ---------------------------------------------------------------- 场景
def clear_scene():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        for d in list(block):
            if d.users == 0:
                block.remove(d)


# ---------------------------------------------------------------- 审计
def eval_mesh(ob, dg):
    obe = ob.evaluated_get(dg)
    me = obe.to_mesh()
    return obe, me


def mesh_stats(ob, dg):
    obe, me = eval_mesh(ob, dg)
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    nonman = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    degen = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
    tris = sum(max(len(f.verts) - 2, 0) for f in bm.faces)
    nf = len(bm.faces)
    slots = [s.material.name if (s and s.material) else None for s in ob.material_slots]
    assigned = bool(slots) and all((f.material_index < len(slots)) for f in bm.faces)
    vs = [obe.matrix_world @ v.co for v in bm.verts]
    bb = None
    if vs:
        bb = [[min(v[i] for v in vs) for i in range(3)], [max(v[i] for v in vs) for i in range(3)]]
    bm.free()
    obe.to_mesh_clear()
    return dict(name=ob.name, tris=tris, faces=nf, nonmanifold=nonman, degenerate=degen,
                slots=slots, slots_assigned=bool(assigned), bbox=bb)


def mesh_tris(ob, dg, facing_x=0.1):
    "取求值后朝 +X 的面，三角化后作为可见性采样源"
    obe, me = eval_mesh(ob, dg)
    mw = obe.matrix_world
    out = []
    for p in me.polygons:
        n = (mw.to_3x3() @ p.normal)
        if n.x <= facing_x:
            continue
        vs = [mw @ me.vertices[i].co for i in p.vertices]
        for k in range(1, len(vs) - 1):
            out.append((vs[0], vs[k], vs[k + 1]))
    obe.to_mesh_clear()
    return out


def tri_area(t):
    return ((t[1] - t[0]).cross(t[2] - t[0])).length * 0.5


VIS_FAMILY = {"MID_hatch_01": {"MID_hatch_01", "MID_hatch_02"}}


def visibility(objs, dg, scene, n=400, seed=20261126):
    rnd = random.Random(seed)
    res = {}
    for ob in objs:
        tris = mesh_tris(ob, dg)
        if not tris:
            res[ob.name] = dict(samples=0, visible=0, ratio=0.0, blocked_by={})
            continue
        areas = [tri_area(t) for t in tris]
        cum = []
        s = 0.0
        for a in areas:
            s += a
            cum.append(s)
        total = s
        vis = 0
        blocked = {}
        for _ in range(n):
            u = rnd.random() * total
            lo, hi = 0, len(cum) - 1
            while lo < hi:
                mid = (lo + hi) // 2
                if cum[mid] < u:
                    lo = mid + 1
                else:
                    hi = mid
            t = tris[lo]
            a = rnd.random(); b = rnd.random()
            if a + b > 1.0: a, b = 1.0 - a, 1.0 - b
            p = t[0] + (t[1] - t[0]) * a + (t[2] - t[0]) * b
            origin = Vector((p.x + 6.0, p.y, p.z))
            hit, loc, nor, idx, hob, mat = scene.ray_cast(dg, origin, Vector((-1.0, 0.0, 0.0)))
            fam = VIS_FAMILY.get(ob.name, {ob.name})
            if hit and hob is not None and hob.name in fam:
                vis += 1
            elif hit and hob is not None:
                blocked[hob.name] = blocked.get(hob.name, 0) + 1
            else:
                blocked["<miss>"] = blocked.get("<miss>", 0) + 1
        res[ob.name] = dict(samples=n, visible=vis, ratio=round(vis / float(n), 4),
                            blocked_by=dict(sorted(blocked.items(), key=lambda kv: -kv[1])[:5]))
    return res


def island_boxes(ob, dg):
    "求值后按连通壳分组的 AABB（紧固件这种'一对象多实例'按件判重叠）"
    obe, me = eval_mesh(ob, dg)
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    seen = set()
    out = []
    mw = obe.matrix_world
    for v in bm.verts:
        if v.index in seen:
            continue
        stack = [v]
        seen.add(v.index)
        pts = []
        while stack:
            cur = stack.pop()
            pts.append(mw @ cur.co)
            for e in cur.link_edges:
                o = e.other_vert(cur)
                if o.index not in seen:
                    seen.add(o.index)
                    stack.append(o)
        out.append([[min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]])
    bm.free()
    obe.to_mesh_clear()
    return out


def aabb_overlap(a, b, eps=0.0):
    if a is None or b is None:
        return False
    return all(a[0][i] < b[1][i] - eps and b[0][i] < a[1][i] - eps for i in range(3))


# ---------------------------------------------------------------- 材质/灯光/相机
MAT_DEF = {
    "M_Armor_Orange":   ((0.665, 0.238, 0.046), 0.15, 0.45),
    "M_Gunmetal_Frame": ((0.058, 0.058, 0.066), 0.80, 0.38),
    "M_Steel_Exposed":  ((0.44, 0.44, 0.46), 1.00, 0.30),
    "M_Decal_Stripe":   ((0.78, 0.77, 0.74), 0.00, 0.55),
}


def ensure_materials():
    for name, (col, met, rough) in MAT_DEF.items():
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.use_nodes = True
        b = kit.find_principled(m.node_tree)
        if b:
            b.inputs["Base Color"].default_value = (col[0], col[1], col[2], 1.0)
            b.inputs["Metallic"].default_value = met
            b.inputs["Roughness"].default_value = rough
        m.diffuse_color = (col[0], col[1], col[2], 1.0)


def setup_render(scene, samples):
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type == "OPTIX")
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 8
    scene.cycles.transmission_bounces = 4
    try:
        scene.cycles.denoising_use_gpu = True
    except Exception:
        pass
    W, H = [int(x) for x in RES.lower().split("x")]
    scene.render.resolution_x = W
    scene.render.resolution_y = H
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = VTRANS
    scene.view_settings.look = LOOK
    scene.view_settings.exposure = 0.0
    w = bpy.data.worlds.get("W_RIG") or bpy.data.worlds.new("W_RIG")
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.35, 0.35, 0.35, 1.0)
    bg.inputs["Strength"].default_value = 1.0
    scene.world = w


def setup_rig(scene, bb):
    coll = bpy.data.collections.new("RIG")
    scene.collection.children.link(coll)
    # 太阳：从前上方 45° 打（-Y 前侧 +X 舷侧 +Z 上方），强度 3
    ld = bpy.data.lights.new("SUN", "SUN")
    ld.energy = 3.0
    ld.angle = math.radians(2.0)
    sun = bpy.data.objects.new("SUN", ld)
    d = Vector((0.45, -0.52, 0.72)).normalized()
    sun.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sun.location = (12.0, -10.0, 14.0)
    coll.objects.link(sun)
    cam = bpy.data.cameras.new("CAM")
    cob = bpy.data.objects.new("CAM", cam)
    coll.objects.link(cob)
    scene.camera = cob
    return cob


def look_at(cob, loc, target, up_hint=None):
    cob.location = loc
    dirv = (Vector(target) - Vector(loc))
    cob.rotation_euler = dirv.to_track_quat("-Z", "Y").to_euler()


def render_views(cob, bb, out_base, views, scene, is_mid08=False):
    cam = cob.data
    lo, hi = bb[0], bb[1]
    cx = 0.5 * (lo[0] + hi[0]); cy = 0.5 * (lo[1] + hi[1]); cz = 0.5 * (lo[2] + hi[2])
    ys = hi[1] - lo[1]; zs = hi[2] - lo[2]; xs = hi[0] - lo[0]
    span = max(xs, ys, zs, 2.0)
    files = {}
    for v in views:
        if v == "side":
            cam.type = "ORTHO"; cam.ortho_scale = max(ys + 1.6, zs * 1.9 + 1.2); cam.sensor_fit = "HORIZONTAL"
            cam.shift_x = 0; cam.shift_y = 0
            look_at(cob, (hi[0] + max(30.0, span * 2.0), cy, cz), (hi[0], cy, cz))
        elif v == "top":
            cam.type = "ORTHO"; cam.ortho_scale = max(ys + 1.6, xs * 2.2 + 1.2); cam.sensor_fit = "HORIZONTAL"
            cob.location = (cx, cy, hi[2] + max(30.0, span * 2.0))
            cob.rotation_euler = (0.0, 0.0, math.radians(90.0))
        elif v == "front":
            cam.type = "ORTHO"; cam.sensor_fit = "VERTICAL"
            cam.ortho_scale = max(zs + 1.4, xs * 0.9 + 1.0)
            cob.location = (cx, lo[1] - max(30.0, span * 2.0), cz)
            cob.rotation_euler = (math.radians(90.0), 0.0, 0.0)
        elif v == "oblique":
            cam.type = "PERSP"; cam.lens = 40.0
            c = Vector((cx, cy, cz)); d = Vector((0.62, -0.62, 0.46)).normalized()
            dist = 26.0 if is_mid08 else max(16.0, span * 1.25)
            look_at(cob, c + d * dist, (cx, cy, cz))
        elif v == "close":
            cam.type = "PERSP"; cam.lens = 35.0
            if is_mid08:
                look_at(cob, (hi[0] + 6.9, -0.2, hi[2] + 2.3), (hi[0] - 0.1, 2.5, 2.9))
            else:
                c = Vector((cx, cy, cz)); d = Vector((0.55, 0.55, 0.45)).normalized()
                look_at(cob, c + d * max(12.0, span * 0.85), (cx, cy, cz))
        else:
            continue
        path = "%s_%s.png" % (out_base, v)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        files[v] = path
    return files




# ---------------------------------------------------------------- 截面/亮度自测
SEC_BODY = ("MID_armor_up_01", "MID_armor_shoulder_01", "MID_armor_mid_01",
            "MID_armor_band_01", "MID_armor_band_02", "MID_armor_front_01", "MID_frame_01")


def _hull(pts):
    "凸包（单调链）"
    pts = sorted(set(pts))
    if len(pts) < 3:
        return pts

    def cr(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lo = []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 1e-12:
            lo.pop()
        lo.append(p)
    up = []
    for p in reversed(pts):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 1e-12:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def section_metrics(dg, ycut):
    "中段 Y 处截面: 外轮廓顶点数与三段倾角（度）"
    pts = []
    for nm in SEC_BODY:
        ob = bpy.data.objects.get(nm)
        if ob is None:
            continue
        obe = ob.evaluated_get(dg)
        me = obe.to_mesh()
        bm = bmesh.new()
        bm.from_mesh(me)
        geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=(0.0, ycut, 0.0),
                               plane_no=(0.0, 1.0, 0.0))
        for v in bm.verts:
            if abs(v.co.y - ycut) < 1e-5:
                pts.append((round(v.co.x, 4), round(v.co.z, 4)))
        bm.free()
        obe.to_mesh_clear()
    hull = _hull(pts)
    edges = []
    n = len(hull)
    for i in range(n):
        a = hull[i]
        b = hull[(i + 1) % n]
        dx = b[0] - a[0]
        dz = b[1] - a[1]
        L = math.hypot(dx, dz)
        ang = math.degrees(math.atan2(abs(dx), abs(dz)))
        edges.append((round(ang, 2), round(L, 3), round(0.5 * (a[1] + b[1]), 3), round(0.5 * (a[0] + b[0]), 3)))
    M = spec.MID08
    ysh = M["shoulder_z"]
    ylw = M["lower_z"]
    vert = max([e for e in edges if e[0] < 3.0 and e[1] > 0.8 and e[3] > 8.5], default=None, key=lambda e: e[1])
    sh = max([e for e in edges if 8.0 < e[0] < 45.0 and e[2] > ysh and e[3] > 7.0], default=None, key=lambda e: e[1])
    lo = max([e for e in edges if 8.0 < e[0] < 45.0 and e[2] < ylw and e[3] > 7.0], default=None, key=lambda e: e[1])
    return {
        "y": round(ycut, 3),
        "verts": n,
        "hull": [[round(x, 3), round(z, 3)] for x, z in hull],
        "tilt_vertical": vert[0] if vert else None,
        "tilt_shoulder": sh[0] if sh else None,
        "tilt_lower": lo[0] if lo else None,
        "edges": edges,
        "spec": {"vertical": 0.0, "shoulder": M["shoulder_tilt"], "lower": M["lower_tilt"]},
        "dev": {
            "vertical": None if not vert else round(vert[0], 2),
            "shoulder": None if not sh else round(sh[0] - M["shoulder_tilt"], 2),
            "lower": None if not lo else round(lo[0] - M["lower_tilt"], 2),
        },
    }


def _lin2srgb(l):
    if l <= 0.0031308:
        return 12.92 * l
    return 1.055 * (l ** (1.0 / 2.4)) - 0.055


def bands_measure(scene, cob, path, y_c=2.0, half=0.14):
    "side 正交图三段平均亮度（0-255）；取样列避开纹/字/舱罩"
    from bpy_extras.object_utils import world_to_camera_view
    M = spec.MID08
    ysh, ylw = M["shoulder_z"], M["lower_z"]
    zt, zb = M["z_top"], M["z_bot"]
    bands = {
        "shoulder": (ysh + 0.30, zt - 0.55),
        "vertical": (-1.30, -0.10),
        "lower": (zb + 0.37, ylw - 0.34),
    }
    img = bpy.data.images.load(path)
    W, H = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(H, W, 4)
    lum = 0.2126 * px[:, :, 0] + 0.7152 * px[:, :, 1] + 0.0722 * px[:, :, 2]
    out = {}
    for k, (z0, z1) in bands.items():
        vals = []
        for fz in (0.08, 0.30, 0.50, 0.70, 0.92):
            for fy in (0.1, 0.5, 0.9):
                co = world_to_camera_view(scene, cob, Vector((M["x_out"], y_c - half + 2 * half * fy,
                                                             z0 + (z1 - z0) * fz)))
                u = co.x * W
                v = co.y * H     # Blender 像素自下而上
                iu, iv = int(u), int(v)
                if 2 <= iu < W - 2 and 2 <= iv < H - 2:
                    vals.append(float(lum[iv - 2:iv + 3, iu - 2:iu + 3].mean()))
        if vals:
            m = sum(vals) / len(vals)
            out[k] = round(_lin2srgb(m) * 255.0, 1)
        else:
            out[k] = None
    return out


def cut_and_render_section(cob, bb, path, scene, ycut):
    "在 ycut 处 bisect 并封口，正交相机朝 +Y 出截面图（破坏性，只在出图阶段做）"
    for ob in list(bpy.data.objects):
        if ob.type != "MESH":
            continue
        me = ob.data
        bm = bmesh.new()
        bm.from_mesh(me)
        geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=(0.0, ycut, 0.0),
                               plane_no=(0.0, 1.0, 0.0), clear_inner=True)
        be = [e for e in bm.edges if len(e.link_faces) == 1]
        if be:
            bmesh.ops.holes_fill(bm, edges=be, sides=0)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for f in bm.faces:
            f.smooth = False
        bm.to_mesh(me)
        bm.free()
    lo, hi = bb[0], bb[1]
    cam = cob.data
    cam.type = "ORTHO"
    cam.sensor_fit = "VERTICAL"
    cam.ortho_scale = (hi[2] - lo[2]) + 1.2
    cam.clip_start = 0.01
    cam.clip_end = 8.03
    cx = 0.5 * (lo[0] + hi[0])
    cz = 0.5 * (lo[2] + hi[2])
    look_at(cob, (cx, ycut - 8.0, cz), (cx, ycut, cz))
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path




def corner90(ob, dg):
    "外轮廓（YZ 投影凸包）里 90° 凸角数量与位置"
    obe = ob.evaluated_get(dg)
    me = obe.to_mesh()
    pts = [(round(v.co.y, 5), round(v.co.z, 5)) for v in me.vertices]
    obe.to_mesh_clear()
    h = _hull(pts)
    n = len(h)
    cnt = 0
    det = []
    for i in range(n):
        a = h[i - 1]
        b = h[i]
        c = h[(i + 1) % n]
        v1 = (a[0] - b[0], a[1] - b[1])
        v2 = (c[0] - b[0], c[1] - b[1])
        L1 = math.hypot(v1[0], v1[1])
        L2 = math.hypot(v2[0], v2[1])
        if L1 < 1e-9 or L2 < 1e-9:
            continue
        cs = max(-1.0, min(1.0, (v1[0] * v2[0] + v1[1] * v2[1]) / (L1 * L2)))
        ang = math.degrees(math.acos(cs))
        if abs(ang - 90.0) < 2.0:
            cnt += 1
            det.append([round(b[0], 2), round(b[1], 2), round(ang, 1)])
    return cnt, det, n




def model_proj(names, dg):
    "所有对象求值网格的 (y,z) 投影点"
    pts = []
    for nm in names:
        ob = bpy.data.objects.get(nm)
        if ob is None:
            continue
        obe = ob.evaluated_get(dg)
        me = obe.to_mesh()
        pts.extend([(v.co.y, v.co.z) for v in me.vertices])
        for f in me.polygons:
            vs = [me.vertices[i].co for i in f.vertices]
            if len(vs) < 3:
                continue
            n = len(vs)
            c = f.center
            for i in range(n):
                a = vs[i]
                b = vs[(i + 1) % n]
                pts.append((a.y, a.z))
                pts.append((0.5 * (a.y + b.y), 0.5 * (a.z + b.z)))
                pts.append((0.6 * a.y + 0.4 * c.y, 0.6 * a.z + 0.4 * c.z))
        obe.to_mesh_clear()
    return pts


def outline_check(pts):
    "D014 外轮廓 8 点逐点误差（最近顶点距离，px）"
    out = []
    for px, py in spec.MID08["outline_px"]:
        wy = spec.y_of(spec.t_of_px(px))
        wz = spec.z_of_px(py)
        d = min(math.hypot(a - wy, b - wz) for a, b in pts) if pts else 9.9
        out.append([px, py, round(d, 3), round(d / spec.M_PER_PX, 2)])
    return out


def steps_check(pts):
    "front_steps 每段中点 z 处模型前缘 Y 与 spec 差"
    out = []
    for p0, p1, px in spec.MID08["front_steps_px"]:
        zm = 0.5 * (spec.z_of_px(p0) + spec.z_of_px(p1))
        ye = spec.y_of(spec.t_of_px(px))
        cand = [a for (a, b) in pts if abs(b - zm) < 0.25 and a < 0.0]
        ym = min(cand) if cand else None
        out.append([round(zm, 3), round(ye, 3), None if ym is None else round(ym, 3),
                    None if ym is None else round(ym - ye, 3)])
    return out


def model_outline(pts, zlo, zhi, n=48):
    "由点云取侧视轮廓折线（前缘/顶/后缘/底）"
    pl = []
    for k in range(n + 1):
        z = zlo + (zhi - zlo) * k / n
        cand = [y for (y, zz) in pts if abs(zz - z) < (zhi - zlo) / n * 0.75]
        if cand:
            pl.append((min(cand), z))
    for k in range(n + 1):
        y = -4.4 + 11.9 * k / n
        cand = [z for (yy, z) in pts if abs(yy - y) < 11.9 / n * 0.75]
        if cand:
            pl.append((y, max(cand)))
    for k in range(n, -1, -1):
        z = zlo + (zhi - zlo) * k / n
        cand = [y for (y, zz) in pts if abs(zz - z) < (zhi - zlo) / n * 0.75]
        if cand:
            pl.append((max(cand), z))
    for k in range(n, -1, -1):
        y = -4.4 + 11.9 * k / n
        cand = [z for (yy, z) in pts if abs(yy - y) < 11.9 / n * 0.75]
        if cand:
            pl.append((y, min(cand)))
    return pl


def compare_image(scene, cam, side_png, out_cmp, out_ov, names, dg):
    "参考侧视局部(398-672,480-660) 与模型同窗口并排 + 模型轮廓青色叠到参考"
    import numpy as np
    from bpy_extras.object_utils import world_to_camera_view
    x0, x1, y0, y1 = 398, 672, 480, 660
    ref = bpy.data.images.load(os.path.join(ROOT, "spaceship_3view.jpg"))
    Wr, Hr = ref.size
    rp = np.array(ref.pixels[:], dtype=np.float32).reshape(Hr, Wr, 4)
    rref = rp[Hr - y1:Hr - y0, x0:x1].copy()
    img = bpy.data.images.load(side_png)
    Wm, Hm = img.size
    mp = np.array(img.pixels[:], dtype=np.float32).reshape(Hm, Wm, 4)
    yw0 = spec.y_of(spec.t_of_px(x0))
    yw1 = spec.y_of(spec.t_of_px(x1))
    zw0 = spec.z_of_px(y1)
    zw1 = spec.z_of_px(y0)
    uv = {}
    for (yy, zz) in ((yw0, zw0), (yw0, zw1), (yw1, zw0), (yw1, zw1)):
        p = world_to_camera_view(scene, cam, Vector((8.8, yy, zz)))
        uv[(yy, zz)] = (p.x * Wm, p.y * Hm)
    us = [v[0] for v in uv.values()]
    vs = [v[1] for v in uv.values()]
    u0 = max(0, int(round(min(us))))
    u1 = min(Wm, int(round(max(us))))
    v0 = max(0, int(round(min(vs))))
    v1 = min(Hm, int(round(max(vs))))
    rmod = mp[v0:v1, u0:u1].copy()

    def up(a, f=4):
        return np.repeat(np.repeat(a, f, axis=0), f, axis=1)

    def fit(a, w, h):
        out = np.ones((h, w, 4), dtype=np.float32)
        ay = np.linspace(0, a.shape[0] - 1, h).astype(int)
        ax = np.linspace(0, a.shape[1] - 1, w).astype(int)
        out[:, :, :] = a[ay][:, ax]
        return out

    TH, TW = 180 * 4, 274 * 4
    L = fit(rref, TW, TH)
    R = fit(rmod, TW, TH)
    gap = 10
    cmp = np.ones((TH, TW * 2 + gap, 4), dtype=np.float32)
    cmp[:, :TW] = L
    cmp[:, TW + gap:] = R
    im2 = bpy.data.images.new("cmp", width=cmp.shape[1], height=TH, alpha=True)
    im2.pixels = cmp.ravel().tolist()
    im2.filepath_raw = out_cmp
    im2.file_format = "PNG"
    im2.save()
    # overlay: 参考局部 + 青色 2px 模型轮廓（由模型侧视渲染掩膜取边界，避免点云乱线）
    ov = L.copy()
    bg = R[2, 2]
    m = (np.abs(R[:, :, :3] - bg[None, None, :3]).sum(axis=2) > 0.06)
    oh, ow = m.shape
    for X in range(ow):
        col = np.nonzero(m[:, X])[0]
        if len(col):
            for Y in (col[0], col[-1]):
                ov[max(0, Y - 1):Y + 2, X] = (0.0, 1.0, 1.0, 1.0)
    for Y in range(oh):
        row = np.nonzero(m[Y, :])[0]
        if len(row):
            for X in (row[0], row[-1]):
                ov[Y, max(0, X - 1):X + 2] = (0.0, 1.0, 1.0, 1.0)
    im3 = bpy.data.images.new("ov", width=ow, height=oh, alpha=True)
    im3.pixels = ov.ravel().tolist()
    im3.filepath_raw = out_ov
    im3.file_format = "PNG"
    im3.save()
    return [out_cmp, out_ov]




def dark_ratio(scene, cam, side_png, y0, y1, z0, z1):
    "世界窗口内深色（亮度<60）像素占比（线性像素转 sRGB 亮度）"
    import numpy as np
    from bpy_extras.object_utils import world_to_camera_view
    img = bpy.data.images.load(side_png)
    W, H = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(H, W, 4)
    uv = {}
    for (yy, zz) in ((y0, z0), (y0, z1), (y1, z0), (y1, z1)):
        p = world_to_camera_view(scene, cam, Vector((8.8, yy, zz)))
        uv[(yy, zz)] = (p.x * W, p.y * H)
    us = [v[0] for v in uv.values()]
    vs = [v[1] for v in uv.values()]
    u0, u1 = max(0, int(round(min(us)))), min(W, int(round(max(us))))
    v0, v1 = max(0, int(round(min(vs)))), min(H, int(round(max(vs))))
    sub = px[v0:v1, u0:u1, :3]
    srgb = np.where(sub <= 0.0031308, sub * 12.92, 1.055 * np.power(np.clip(sub, 1e-6, None), 1 / 2.4) - 0.055)
    lum = (0.2126 * srgb[:, :, 0] + 0.7152 * srgb[:, :, 1] + 0.0722 * srgb[:, :, 2]) * 255.0
    return float((lum < 60.0).mean()), int((u1 - u0) * (v1 - v0))


# ---------------------------------------------------------------- 主流程
def main():
    t0 = time.time()
    prev_undo = bpy.context.preferences.edit.use_global_undo
    bpy.context.preferences.edit.use_global_undo = False
    try:
        _run_main(t0)
    finally:
        bpy.context.preferences.edit.use_global_undo = prev_undo


def _run_main(t0):
    is_mid08 = ("mid08" in OUT_NAME.lower()) or ("mid08" in os.path.basename(MOD_PATH).lower())
    clear_scene()
    ensure_materials()
    scene = bpy.context.scene
    coll = bpy.data.collections.new("COL_" + OUT_NAME)
    scene.collection.children.link(coll)
    ctx = {"spec": spec, "collection": coll, "side": "R", "batch": "B0" if is_mid08 else "B1"}

    spec_mod = importlib.util.spec_from_file_location("mod_" + OUT_NAME, MOD_PATH)
    mod = importlib.util.module_from_spec(spec_mod)
    sys.modules["mod_" + OUT_NAME] = mod
    spec_mod.loader.exec_module(mod)
    names = mod.build(ctx)
    bpy.context.view_layer.update()
    objs = [bpy.data.objects[n] for n in names]

    dg = bpy.context.evaluated_depsgraph_get()
    stats = [mesh_stats(ob, dg) for ob in objs]
    tot_tris = sum(s["tris"] for s in stats)
    tot_nm = sum(s["nonmanifold"] for s in stats)
    tot_dg = sum(s["degenerate"] for s in stats)
    bad_slots = [s["name"] for s in stats if not s["slots_assigned"]]
    bbox = None
    for s in stats:
        if s["bbox"] is None:
            continue
        if bbox is None:
            bbox = [[v for v in s["bbox"][0]], [v for v in s["bbox"][1]]]
        else:
            for i in range(3):
                bbox[0][i] = min(bbox[0][i], s["bbox"][0][i])
                bbox[1][i] = max(bbox[1][i], s["bbox"][1][i])

    # 主体（不含凸起件/标识/紧固件/吊环/端盖/连接颈）包围盒
    body = [s["name"] for s in stats if s["name"] in
            ("MID_frame_01", "MID_armor_up_01", "MID_armor_shoulder_01", "MID_armor_mid_01",
             "MID_armor_band_01", "MID_armor_band_02", "MID_armor_front_01")]
    bbody = None
    for s in stats:
        if s["name"] not in body or s["bbox"] is None:
            continue
        if bbody is None:
            bbody = [[v for v in s["bbox"][0]], [v for v in s["bbox"][1]]]
        else:
            for i in range(3):
                bbody[0][i] = min(bbody[0][i], s["bbox"][0][i])
                bbody[1][i] = max(bbody[1][i], s["bbox"][1][i])

    M = spec.MID08
    exp = {
        "y_len": spec.y_of(spec.t_of_px(616.5)) - spec.y_of(spec.t_of_px(404)),
        "z_h": M["z_top"] - M["z_bot"],
        "x_out": M["x_out"],
        "y0": spec.y_of(spec.t_of_px(404)), "y1": spec.y_of(spec.t_of_px(616.5)),
        "z_top": M["z_top"], "z_bot": M["z_bot"],
    }
    bbcheck = {}
    if bbody:
        bbcheck = {
            "y_len": round((bbody[1][1] - bbody[0][1]) - exp["y_len"], 4),
            "z_h": round((bbody[1][2] - bbody[0][2]) - exp["z_h"], 4),
            "x_out": round(bbody[1][0] - exp["x_out"], 4),
            "y0": round(bbody[0][1] - exp["y0"], 4),
            "z_top": round(bbody[1][2] - exp["z_top"], 4),
        }

    ab = {s["name"]: s["bbox"] for s in stats}
    keys = ["MID_stripe_01", "MID_number_01", "MID_hatch_01", "MID_fastener_01",
            "MID_lockpt_01", "MID_label_01"]
    pboxes = {}
    for nm in keys:
        if nm in bpy.data.objects:
            pboxes[nm] = island_boxes(bpy.data.objects[nm], dg)
    overlaps = []
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            a, b = keys[i], keys[j]
            if a not in pboxes or b not in pboxes:
                continue
            if any(aabb_overlap(pa, pb) for pa in pboxes[a] for pb in pboxes[b]):
                overlaps.append([a, b])
    overlaps_obj = []
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            a, b = keys[i], keys[j]
            if aabb_overlap(ab.get(a), ab.get(b)):
                overlaps_obj.append([a, b])

    vis = {}
    for nm in ("MID_stripe_01", "MID_number_01", "MID_hatch_01", "MID_raise_01"):
        if nm in bpy.data.objects:
            vis[nm] = visibility([bpy.data.objects[nm]], dg, scene, n=400)

    sb_min = None
    so = bpy.data.objects.get("MID_stripe_01")
    if so is not None:
        soe = so.evaluated_get(dg)
        sme = soe.to_mesh()
        sb_min = min(v.co.y for v in sme.vertices)
        soe.to_mesh_clear()

    dark_top = []
    for ob in bpy.data.objects:
        if ob.type != "MESH":
            continue
        oe = ob.evaluated_get(dg)
        me3 = oe.to_mesh()
        cnt = 0
        bb = None
        for f in me3.polygons:
            if f.normal.z > 0.5 and f.center.z > spec.MID08["z_top"] - 0.5:
                mi = f.material_index
                nmt = ""
                if me3.materials and mi < len(me3.materials) and me3.materials[mi]:
                    nmt = me3.materials[mi].name
                if any(k in nmt for k in ("Gunmetal", "Frame", "Steel")) or nmt == "":
                    cnt += 1
                    c = f.center
                    if bb is None:
                        bb = [c[0], c[1], c[2], c[0], c[1], c[2]]
                    else:
                        bb = [min(bb[0], c[0]), min(bb[1], c[1]), min(bb[2], c[2]),
                              max(bb[3], c[0]), max(bb[4], c[1]), max(bb[5], c[2])]
        oe.to_mesh_clear()
        if cnt:
            dark_top.append([ob.name, cnt, [round(v, 2) for v in bb]])
    c90 = {}
    for nm in names:
        ob = bpy.data.objects.get(nm)
        if ob is not None:
            c90[nm] = corner90(ob, dg)

    proj = model_proj(names, dg) if is_mid08 else []
    oc = outline_check(proj) if is_mid08 else []
    stc = steps_check(proj) if is_mid08 else []

    ycut = 0.5 * (spec.y_of(spec.MID08["t0"]) + spec.y_of(spec.MID08["t1"])) if is_mid08 else (
        0.5 * (bbox[0][1] + bbox[1][1]) if bbox else 0.0
    )
    secm = section_metrics(dg, ycut) if is_mid08 else None

    files = {}
    bands = {}
    dr = None
    cob = None
    if DO_RENDER:
        setup_render(scene, SAMPLES)
        cob = setup_rig(scene, bbox)
        bpy.context.view_layer.update()
        files = render_views(cob, bbox, os.path.join(RENDERS, OUT_NAME),
                             [v for v in VIEWS if v != "section"], scene, is_mid08=is_mid08)
        if is_mid08 and "side" in files:
            cam = cob.data
            lo, hi = bbox[0], bbox[1]
            cam.type = "ORTHO"
            cam.ortho_scale = (hi[1] - lo[1]) + 1.6
            cam.sensor_fit = "HORIZONTAL"
            cam.shift_x = 0
            cam.shift_y = 0
            look_at(cob, (hi[0] + 30.0, 0.5 * (lo[1] + hi[1]), 0.5 * (lo[2] + hi[2])),
                    (hi[0], 0.5 * (lo[1] + hi[1]), 0.5 * (lo[2] + hi[2])))
            bpy.context.view_layer.update()
            bands = bands_measure(scene, cob, files["side"])
            _yf = spec.y_of(spec.t_of_px(413))
            _zc = spec.MID08["lower_z"]
            dr = dark_ratio(scene, cob, files["side"], _yf, _yf + 1.5, _zc - 0.6, _zc + 0.3)
            cmp2 = compare_image(scene, cob, files["side"],
                                 os.path.join(RENDERS, OUT_NAME + "_compare.png"),
                                 os.path.join(RENDERS, OUT_NAME + "_overlay.png"),
                                 body, dg)
            files["compare"], files["overlay"] = cmp2[0], cmp2[1]

    blend = None
    if DO_SAVE:
        blend = guard_output(os.path.join(SAMPLES_DIR, OUT_NAME + ".blend"))
        bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True)

    if DO_RENDER and "section" in VIEWS:
        files["section"] = cut_and_render_section(
            cob, bbox, os.path.join(RENDERS, OUT_NAME + "_section.png"), scene, ycut)

    res = {
        "ok": True,
        "name": OUT_NAME,
        "module": os.path.relpath(MOD_PATH, ROOT),
        "objects": names,
        "object_count": len(names),
        "triangles": tot_tris,
        "nonmanifold": tot_nm,
        "degenerate": tot_dg,
        "bad_material_slots": bad_slots,
        "per_object": [{k: s[k] for k in ("name", "tris", "nonmanifold", "degenerate", "slots", "slots_assigned")} for s in stats],
        "bbox": bbox,
        "body_bbox": bbody,
        "bbox_expected": exp,
        "bbox_delta": bbcheck,
        "overlaps": overlaps,
        "overlaps_object_bbox": overlaps_obj,
        "visibility": vis,
        "section": secm,
        "corners90": c90,
        "stripe_y0": sb_min,
        "dark_ratio_front": dr,
        "dark_top_faces": dark_top,
        "outline": oc,
        "steps": stc,
        "bands": bands,
        "renders": files,
        "blend": blend,
        "samples": SAMPLES,
        "seconds": round(time.time() - t0, 1),
    }
    print("DSH_RESULT " + json.dumps(res, ensure_ascii=False))


main()