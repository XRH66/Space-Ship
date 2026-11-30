# -*- coding: utf-8 -*-
"""tools/run_mat_mid08_damaged.py —— 自包含战损材质运行器（在 mid08_epoch2_textured.blend 副本上作业）

用法：
  blender.exe -b --factory-startup --python tools/run_mat_mid08_damaged.py -- mid08_m5_damaged
"""
import os
import sys
import json
import math
import time
import shutil
import hashlib
import numpy as np
import bpy
import bmesh
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "modules"))

import spec
import mat_B0_mid08_damaged as MAT_DMG
from tools.asset_paths import resolve_asset, guard_output

SRC_EPOCH2 = resolve_asset("build/epochs/mid08_epoch2_textured.blend")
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
            return os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_RDWR)
        except FileExistsError:
            if time.time() - t0 > timeout:
                raise RuntimeError("render.lock 超时")
            time.sleep(1.0)


def release_lock(fd):
    for fn in (lambda: os.close(fd), lambda: os.remove(LOCK)):
        try:
            fn()
        except Exception:
            pass


def look_at(cob, loc, target):
    cob.location = loc
    cob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def setup_cycles(scene, samples=128, res=(1920, 1080)):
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
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0


def audit_geometry():
    dg = bpy.context.evaluated_depsgraph_get()
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    tris = nonman = degen = 0
    empty_slots = []
    lo = [1e9, 1e9, 1e9]
    hi = [-1e9, -1e9, -1e9]
    for o in meshes:
        obe = o.evaluated_get(dg)
        me = obe.to_mesh()
        bm = bmesh.new()
        bm.from_mesh(me)
        nonman += sum(1 for e in bm.edges if len(e.link_faces) != 2)
        degen += sum(1 for f in bm.faces if f.calc_area() < 1e-6)
        tris += sum(max(len(f.verts) - 2, 0) for f in bm.faces)
        slots = [s.material.name if (s and s.material) else None for s in o.material_slots]
        if not (slots and all(f.material_index < len(slots) and slots[f.material_index] for f in bm.faces)):
            empty_slots.append(o.name)
        mw = obe.matrix_world
        for v in bm.verts:
            p = mw @ v.co
            for i in range(3):
                lo[i] = min(lo[i], p[i])
                hi[i] = max(hi[i], p[i])
        bm.free()
        obe.to_mesh_clear()
    return {"objects": len(bpy.data.objects), "meshes": len(meshes), "tris": tris,
            "nonmanifold": nonman, "degenerate": degen, "empty_slots": empty_slots}, [lo, hi]


def audit_materials():
    out = {}
    for nm in MAT_NAMES:
        m = bpy.data.materials.get(nm)
        ok = bool(m and m.use_nodes and m.node_tree)
        if ok:
            nt = m.node_tree
            out_n = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
            ok = bool(out_n and out_n.inputs["Surface"].is_linked and len(nt.nodes) >= 2)
        out[nm] = ok
    return out


def make_compare(scene, cam, side_png, out_cmp):
    from bpy_extras.object_utils import world_to_camera_view
    x0, x1, y0, y1 = 398, 672, 480, 660
    ref = bpy.data.images.load(os.path.join(ROOT, "spaceship_3view.jpg"))
    Wr, Hr = ref.size
    rp = np.array(ref.pixels[:], dtype=np.float32).reshape(Hr, Wr, 4)
    rref = rp[Hr - y1:Hr - y0, x0:x1].copy()
    img = bpy.data.images.load(side_png)
    Wm, Hm = img.size
    mp = np.array(img.pixels[:], dtype=np.float32).reshape(Hm, Wm, 4)
    yw0, yw1 = spec.y_of(spec.t_of_px(x0)), spec.y_of(spec.t_of_px(x1))
    zw0, zw1 = spec.z_of_px(y1), spec.z_of_px(y0)
    pts = [world_to_camera_view(scene, cam, Vector((8.8, yy, zz))) for yy in (yw0, yw1) for zz in (zw0, zw1)]
    u0 = max(0, int(round(min(p.x * Wm for p in pts))))
    u1 = min(Wm, int(round(max(p.x * Wm for p in pts))))
    v0 = max(0, int(round(min(p.y * Hm for p in pts))))
    v1 = min(Hm, int(round(max(p.y * Hm for p in pts))))
    rmod = mp[v0:v1, u0:u1].copy()

    def fit(a, w, h):
        ay = np.linspace(0, a.shape[0] - 1, h).astype(int)
        ax = np.linspace(0, a.shape[1] - 1, w).astype(int)
        return a[ay][:, ax]

    TH, TW, gap = 180 * 4, 274 * 4, 10
    cmp_arr = np.ones((TH, TW * 2 + gap, 4), dtype=np.float32)
    cmp_arr[:, :TW] = fit(rref, TW, TH)
    cmp_arr[:, TW + gap:] = fit(rmod, TW, TH)
    im = bpy.data.images.new("cmp_dmg", width=cmp_arr.shape[1], height=TH, alpha=True)
    im.pixels = cmp_arr.ravel().tolist()
    im.filepath_raw = out_cmp
    im.file_format = "PNG"
    im.save()


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    name = argv[0] if argv else "mid08_m5_damaged"
    out_blend = guard_output(os.path.join(ROOT, "build", "samples", f"{name}.blend"))

    sha_before = sha256(SRC_EPOCH2)
    shutil.copy2(SRC_EPOCH2, out_blend)
    bpy.ops.wm.open_mainfile(filepath=out_blend)

    undo_prev = bpy.context.preferences.edit.use_global_undo
    bpy.context.preferences.edit.use_global_undo = False
    try:
        t0 = time.time()
        mat_stats = MAT_DMG.apply_materials()
        mat_sec = round(time.time() - t0, 2)

        geom, bb = audit_geometry()
        geom_ok = (
            geom["objects"] == EXPECT["objects"]
            and geom["meshes"] == EXPECT["meshes"]
            and geom["tris"] == EXPECT["tris"]
            and geom["nonmanifold"] == 0
            and geom["degenerate"] == 0
            and not geom["empty_slots"]
        )
        mats_ok = audit_materials()
        if not (geom_ok and all(mats_ok.values())):
            raise RuntimeError(f"校验失败: geom={geom}, mats_ok={mats_ok}")

        bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    finally:
        bpy.context.preferences.edit.use_global_undo = undo_prev

    os.makedirs(OUTDIR, exist_ok=True)
    fd = acquire_lock()
    try:
        t_r = time.time()
        scene = bpy.context.scene
        setup_cycles(scene, samples=128, res=(1920, 1080))
        cob = bpy.data.objects["CAM"]
        sun = bpy.data.objects["SUN"]
        scene.camera = cob

        lo, hi = bb[0], bb[1]
        cx, cy, cz = 0.5 * (lo[0] + hi[0]), 0.5 * (lo[1] + hi[1]), 0.5 * (lo[2] + hi[2])
        ys = hi[1] - lo[1]
        files = {}

        # 1. side + compare
        cob.data.type = "ORTHO"
        cob.data.sensor_fit = "HORIZONTAL"
        cob.data.ortho_scale = ys + 1.6
        look_at(cob, (hi[0] + 30.0, cy, cz), (hi[0], cy, cz))
        p_side = os.path.join(OUTDIR, f"{name}_side.png")
        scene.render.filepath = p_side
        bpy.ops.render.render(write_still=True)
        files["side"] = p_side
        p_cmp = os.path.join(OUTDIR, f"{name}_compare.png")
        make_compare(scene, cob, p_side, p_cmp)
        files["compare"] = p_cmp

        # 2. oblique
        cob.data.type = "PERSP"
        cob.data.lens = 40.0
        d_ob = Vector((0.62, -0.62, 0.46)).normalized()
        look_at(cob, Vector((cx, cy, cz)) + d_ob * 26.0, (cx, cy, cz))
        p_ob = os.path.join(OUTDIR, f"{name}_oblique.png")
        scene.render.filepath = p_ob
        bpy.ops.render.render(write_still=True)
        files["oblique"] = p_ob

        # 3. 侧光战损 4 焦点特写
        scene.render.resolution_x, scene.render.resolution_y = 1280, 720
        d_sun = Vector((0.35, -0.78, 0.52)).normalized()
        sun.rotation_euler = (-d_sun).to_track_quat("-Z", "Y").to_euler()
        sun.data.energy = 3.5
        sun.data.angle = math.radians(1.5)
        if scene.world and scene.world.use_nodes:
            bg = scene.world.node_tree.nodes.get("Background")
            if bg:
                bg.inputs["Strength"].default_value = 0.45

        shots = [
            ("close_scorch", 45.0, (12.2, -1.6, 0.2),  (8.8, -0.5, -0.2)),  # 焦点1：迎流单向掠射 + 立体嵌入式盖板 + 微管线检修槽
            ("close_raise",  45.0, (11.8, -2.6, 4.4),  (8.4, -1.6, 3.1)),   # 焦点2：叠板压筋槽 + 锯齿弹片簇
            ("close_patch",  45.0, (12.0, 4.2, -1.9),  (8.5, 5.1, -2.5)),   # 焦点3：band_02 右移后鱼鳞焊 REP-04 补丁
            ("close_neck",   42.0, (12.0, 6.8, 1.8),   (8.4, 8.2, 0.8)),    # 焦点4：连接颈管线 + 湿亮油渍 + 端盖立体盖板
        ]
        for tag, lens, loc, tgt in shots:
            cob.data.type = "PERSP"
            cob.data.lens = lens
            look_at(cob, loc, tgt)
            p_shot = os.path.join(OUTDIR, f"{name}_{tag}.png")
            scene.render.filepath = p_shot
            bpy.ops.render.render(write_still=True)
            files[tag] = p_shot

        render_sec = round(time.time() - t_r, 1)
    finally:
        release_lock(fd)

    sha_after = sha256(SRC_EPOCH2)
    res = {
        "ok": geom_ok and all(mats_ok.values()) and (sha_before == sha_after),
        "name": name,
        "out_blend": out_blend,
        "mat_seconds": mat_sec,
        "render_seconds": render_sec,
        "materials": mat_stats,
        "geometry": geom,
        "sha256_ok": sha_before == sha_after,
        "files": files,
    }
    print("DSH_RESULT " + json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()
