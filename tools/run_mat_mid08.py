# -*- coding: utf-8 -*-
"""材质首轮：在 clay 快照副本上应用成因分层材质，冻结几何，渲染并验收。

用法：blender.exe -b --factory-startup --python tools/run_mat_mid08.py -- mid08_m1
"""
import bpy, bmesh, hashlib, json, math, os, shutil, sys, time
import numpy as np
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "modules"))
import spec
import mat_B0_mid08 as MATS
from tools.asset_paths import resolve_asset, guard_output

SRC = resolve_asset("build/epochs/mid08_epoch1_clay_done.blend")
OUTDIR = os.path.join(ROOT, "renders", "sample")
LOCK = os.path.join(ROOT, "build", "render.lock")
EXPECT = {"objects": 51, "meshes": 49, "tris": 13398, "nonmanifold": 0, "degenerate": 0}
MAT_NAMES = ["M_Orange", "M_Gunmetal", "M_Black", "M_White", "M_LabelGrey", "M_RedLamp"]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def acquire_lock(timeout=600.0):
    t0 = time.time()
    while True:
        try:
            fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_RDWR)
            return fd
        except FileExistsError:
            if time.time() - t0 > timeout:
                raise RuntimeError("render.lock 抢占超时")
            time.sleep(1.0)


def release_lock(fd):
    try:
        os.close(fd)
    except Exception:
        pass
    try:
        os.remove(LOCK)
    except Exception:
        pass


def _lin2srgb(l):
    return 12.92 * l if l <= 0.0031308 else 1.055 * (l ** (1.0 / 2.4)) - 0.055


def look_at(cob, loc, target):
    from mathutils import Vector as V
    cob.location = loc
    cob.rotation_euler = (V(target) - V(loc)).to_track_quat("-Z", "Y").to_euler()


def bands_measure(scene, cob, path, y_c=2.0, half=0.14):
    "side 正交图三段平均亮度（0-255），与 run_module 同口径"
    from bpy_extras.object_utils import world_to_camera_view
    M = spec.MID08
    bands = {"shoulder": (M["shoulder_z"] + 0.30, M["z_top"] - 0.55),
             "vertical": (-1.30, -0.10),
             "lower": (M["z_bot"] + 0.37, M["lower_z"] - 0.34)}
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
                v = co.y * H
                iu, iv = int(u), int(v)
                if 2 <= iu < W - 2 and 2 <= iv < H - 2:
                    vals.append(float(lum[iv - 2:iv + 3, iu - 2:iu + 3].mean()))
        out[k] = round(_lin2srgb(sum(vals) / len(vals)) * 255.0, 1) if vals else None
    return out


def compare_image(scene, cam, side_png, out_cmp, out_ov, names, dg):
    "参考侧视窗口并排 + 青色轮廓叠图（与 run_module.compare_image 同逻辑）"
    from bpy_extras.object_utils import world_to_camera_view
    x0, x1, y0, y1 = 398, 672, 480, 660
    ref = bpy.data.images.load(os.path.join(ROOT, "spaceship_3view.jpg"))
    Wr, Hr = ref.size
    rp = np.array(ref.pixels[:], dtype=np.float32).reshape(Hr, Wr, 4)
    rref = rp[Hr - y1:Hr - y0, x0:x1].copy()
    img = bpy.data.images.load(side_png)
    Wm, Hm = img.size
    mp = np.array(img.pixels[:], dtype=np.float32).reshape(Hm, Wm, 4)
    yw0 = spec.y_of(spec.t_of_px(x0)); yw1 = spec.y_of(spec.t_of_px(x1))
    zw0 = spec.z_of_px(y1); zw1 = spec.z_of_px(y0)
    us = []; vs = []
    for (yy, zz) in ((yw0, zw0), (yw0, zw1), (yw1, zw0), (yw1, zw1)):
        q = world_to_camera_view(scene, cam, Vector((spec.MID08["x_out"], yy, zz)))
        us.append(q.x * Wm); vs.append(q.y * Hm)
    u0 = max(0, int(round(min(us)))); u1 = min(Wm, int(round(max(us))))
    v0 = max(0, int(round(min(vs)))); v1 = min(Hm, int(round(max(vs))))
    rmod = mp[v0:v1, u0:u1].copy()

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


def mesh_stats(ob, dg):
    obe = ob.evaluated_get(dg)
    me = obe.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    nm = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    dg_ = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
    tris = sum(max(len(f.verts) - 2, 0) for f in bm.faces)
    vs = [obe.matrix_world @ v.co for v in bm.verts]
    bm.free()
    obe.to_mesh_clear()
    return tris, nm, dg_, vs


def setup_cycles(scene, samples=128, res=(1920, 1080)):
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "OPTIX"
    p.get_devices()
    for d in p.devices:
        d.use = (d.type == "OPTIX")
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    try:
        scene.cycles.denoising_use_gpu = True
    except Exception:
        pass
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    name = args[0] if args else "mid08_m1"
    out_blend = guard_output(os.path.join(ROOT, "build", "samples", name + ".blend"))
    RES = {"ok": True, "name": name, "warnings": []}
    R = RES

    sha_before = sha256(SRC)
    R["sha256_before"] = sha_before
    shutil.copy2(SRC, out_blend)
    R["out_blend"] = out_blend
    bpy.ops.wm.open_mainfile(filepath=out_blend)

    bpy.context.preferences.edit.use_global_undo = False
    try:
        t_mat = time.time()
        stats = MATS.apply_materials()
        R["mat_seconds"] = round(time.time() - t_mat, 2)
    finally:
        bpy.context.preferences.edit.use_global_undo = True
    R["materials"] = stats

    dg = bpy.context.evaluated_depsgraph_get()
    objs = list(bpy.data.objects)
    meshes = [o for o in objs if o.type == "MESH"]
    tris = nm = dg_ = 0
    all_vs = []
    empty_slots = []
    for ob in meshes:
        t, n, dd, vs = mesh_stats(ob, dg)
        tris += t
        nm += n
        dg_ += dd
        all_vs += vs
        if not ob.data.materials or any(m is None for m in ob.data.materials):
            empty_slots.append(ob.name)
    R["geometry"] = {"objects": len(objs), "meshes": len(meshes), "tris": tris,
                     "nonmanifold": nm, "degenerate": dg_, "empty_slots": empty_slots}
    ok_geo = (len(objs) == EXPECT["objects"] and len(meshes) == EXPECT["meshes"]
              and tris == EXPECT["tris"] and nm == 0 and dg_ == 0 and not empty_slots)
    R["geometry_ok"] = ok_geo

    mat_ok = {}
    for nmx in MAT_NAMES:
        m = bpy.data.materials.get(nmx)
        if m is None:
            mat_ok[nmx] = False
            continue
        nt = m.node_tree
        bsdf = None
        out = None
        for n in nt.nodes:
            if n.type == "BSDF_PRINCIPLED":
                bsdf = n
            if n.type == "OUTPUT_MATERIAL":
                out = n
        linked = False
        if bsdf is not None and out is not None:
            for l in nt.links:
                if l.from_node == bsdf and l.to_node == out and l.to_socket.name == "Surface":
                    linked = True
        cnt = len(nt.nodes)
        node_ok = (cnt >= 2) if nmx == "M_RedLamp" else (cnt > 3)
        mat_ok[nmx] = bool(m.use_nodes and node_ok and linked)
    R["materials_ok"] = mat_ok
    if not ok_geo or not all(mat_ok.values()):
        R["ok"] = False
        print("DSH_RESULT " + json.dumps(R, ensure_ascii=False))
        raise SystemExit(1)

    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    R["saved"] = True

    # ---------------- 渲染 ----------------
    scene = bpy.context.scene
    lo = [min(v[i] for v in all_vs) for i in range(3)]
    hi = [max(v[i] for v in all_vs) for i in range(3)]
    cx = 0.5 * (lo[0] + hi[0]); cy = 0.5 * (lo[1] + hi[1]); cz = 0.5 * (lo[2] + hi[2])
    ys = hi[1] - lo[1]
    R["bb"] = [lo, hi]

    cam = bpy.data.objects.get("CAM")
    sun = bpy.data.objects.get("SUN")
    if cam is None:
        cd = bpy.data.cameras.new("CAM")
        cam = bpy.data.objects.new("CAM", cd)
        scene.collection.objects.link(cam)
    scene.camera = cam

    fd = acquire_lock()
    t0 = time.time()
    files = {}
    try:
        setup_cycles(scene, 128, (1920, 1080))
        # --- side 正交（文件内既有 SUN / world）---
        cam.data.type = "ORTHO"
        cam.data.sensor_fit = "HORIZONTAL"
        cam.data.ortho_scale = ys + 1.6
        cam.data.lens = 50.0
        look_at(cam, (hi[0] + 30.0, cy, cz), (hi[0], cy, cz))
        scene.render.filepath = os.path.join(OUTDIR, name + "_side.png")
        bpy.ops.render.render(write_still=True)
        files["side"] = scene.render.filepath
        R["bands_measure"] = bands_measure(scene, cam, files["side"])
        cmp_files = compare_image(scene, cam, files["side"],
                                     os.path.join(OUTDIR, name + "_compare.png"),
                                     os.path.join(OUTDIR, name + "_overlay.png"),
                                     [o.name for o in meshes], dg)
        files["compare"] = cmp_files[0]
        files["overlay"] = cmp_files[1]
        # --- oblique（run_module 同机位）---
        cam.data.type = "PERSP"
        cam.data.lens = 40.0
        d = Vector((0.62, -0.62, 0.46)).normalized()
        look_at(cam, Vector((cx, cy, cz)) + d * 26.0, (cx, cy, cz))
        scene.render.filepath = os.path.join(OUTDIR, name + "_oblique.png")
        bpy.ops.render.render(write_still=True)
        files["oblique"] = scene.render.filepath
        # --- 4 张侧光近景（临时改光，不存盘）---
        old_world_strength = None
        w = scene.world
        if w and w.use_nodes:
            bg = w.node_tree.nodes.get("Background")
            if bg:
                old_world_strength = bg.inputs["Strength"].default_value
                bg.inputs["Strength"].default_value = 0.45
        old_sun = None
        if sun is not None:
            old_sun = (tuple(sun.rotation_euler), sun.data.energy, sun.data.angle)
            sd = Vector((0.35, -0.78, 0.52)).normalized()
            sun.rotation_euler = (-sd).to_track_quat("-Z", "Y").to_euler()
            sun.data.energy = 3.5
            sun.data.angle = math.radians(1.5)
        setup_cycles(scene, 128, (1280, 720))
        shots = [("close_raise", 45.0, (11.8, -2.5, 4.4), (8.4, -0.8, 3.2)),
                 ("close_08", 45.0, (11.9, 3.3, -0.2), (8.8, 4.4, -0.6)),
                 ("close_hatch", 45.0, (11.6, 4.1, 2.9), (8.5, 5.4, 2.2)),
                 ("close_neck", 42.0, (12.2, 6.8, 2.6), (8.4, 8.3, 1.3))]
        for (tag, lens, loc, tgt) in shots:
            cam.data.type = "PERSP"
            cam.data.lens = lens
            look_at(cam, loc, tgt)
            scene.render.filepath = os.path.join(OUTDIR, name + "_" + tag + ".png")
            bpy.ops.render.render(write_still=True)
            files[tag] = scene.render.filepath
        # 还原灯光
        if old_sun is not None:
            sun.rotation_euler = old_sun[0]
            sun.data.energy = old_sun[1]
            sun.data.angle = old_sun[2]
        if old_world_strength is not None:
            w.node_tree.nodes.get("Background").inputs["Strength"].default_value = old_world_strength
    finally:
        release_lock(fd)
    R["render_seconds"] = round(time.time() - t0, 1)
    R["files"] = files
    sha_after = sha256(SRC)
    R["sha256_after"] = sha_after
    R["sha256_ok"] = (sha_before == sha_after)
    if not R["sha256_ok"]:
        R["ok"] = False
    print("DSH_RESULT " + json.dumps(R, ensure_ascii=False))


main()
