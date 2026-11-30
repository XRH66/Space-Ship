# -*- coding: utf-8 -*-
"""tools/run_ship_materials.py —— 一键构建、审计、打包、多机位渲染全船标准服役材质版（Milestone #2）与战损标杆版（Milestone #3）"""
import bpy
import json
import math
import os
import sys
import time
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import build_ship
from modules import mat_ship_core
from tools.asset_paths import resolve_asset, guard_output


def _setup_cycles_gpu(scene, samples=64, res=(1600, 900)):
    scene.render.engine = "CYCLES"
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "OPTIX"
    p.get_devices()
    for d in p.devices:
        d.use = (d.type == "OPTIX")
    scene.cycles.device = "GPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPTIX"
    scene.cycles.max_bounces = 8
    scene.cycles.volume_bounces = 2
    scene.cycles.volume_step_rate = 0.5
    scene.render.resolution_x = res[0]
    scene.render.resolution_y = res[1]
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"


def _setup_studio_lights(scene, dark_backdrop=False):
    for ob in list(bpy.data.objects):
        if ob.type in ("LIGHT", "CAMERA"):
            bpy.data.objects.remove(ob, do_unlink=True)
    w = scene.world or bpy.data.worlds.new("World")
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.045, 0.052, 0.068, 1.0) if dark_backdrop else (0.14, 0.15, 0.17, 1.0)
        bg.inputs["Strength"].default_value = 0.65 if dark_backdrop else 0.85

    def _add_sun(name, rot_deg, energy, col=(1.0, 0.98, 0.95)):
        ld = bpy.data.lights.new(name, "SUN")
        ld.energy = energy
        ld.color = col
        ld.angle = math.radians(3.5)
        ob = bpy.data.objects.new(name, ld)
        ob.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        scene.collection.objects.link(ob)

    _add_sun("KeySun", (48, -18, 35), 3.6, (1.0, 0.96, 0.90))
    _add_sun("FillSun", (62, 12, -130), 1.4, (0.78, 0.88, 1.0))
    _add_sun("RimSun", (32, 0, 160), 1.8, (0.85, 0.92, 1.0))


def _render_cam(scene, name, loc, target, lens, out_path):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_end = 500.0
    cam = bpy.data.objects.new(name, cd)
    cam.location = Vector(loc)
    direction = Vector(target) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)


def run_edition(mode="textured", samples=64, res=(1600, 900), tag="ship_core6"):
    """mode = 'textured' (Milestone #2) 或 'damaged' (Milestone #3)

    注意：本函数会删除并重建场景内全部灯光与相机，只能用于白模源；
    输出一律写 build/samples/ 与 renders/sample/（带时间戳），不写 build/epochs/。
    """
    t0 = time.time()
    damaged = (mode == "damaged")
    mid08_src = "epoch2"  # 先加载标准 08；战损版替换加载 mid08_epoch2_damaged.blend

    bpy.context.preferences.edit.use_global_undo = False
    try:
        # 严格从已封版冻结白模快照打开（保证 100% 几何冻结，零漂移）
        clay_src = resolve_asset(f"build/epochs/{tag}_epoch1_clay_done.blend")
        bpy.ops.wm.open_mainfile(filepath=clay_src)
        scene = bpy.context.scene

        # 用已封版 MID_08 材质标杆（epoch2_textured 或 epoch2_damaged）替换白模 MID_08（同几何，带 4K SDF 浮雕/贴花）
        old_mid = bpy.data.collections.get("ASM_MID_08")
        if old_mid is not None:
            for ob in list(old_mid.objects):
                bpy.data.objects.remove(ob, do_unlink=True)
            bpy.data.collections.remove(old_mid)
        mid_coll = bpy.data.collections.new("ASM_MID_08")
        scene.collection.children.link(mid_coll)
        mid_fname = "mid08_epoch2_damaged.blend" if damaged else "mid08_epoch2_textured.blend"
        mid_fpath = resolve_asset(f"build/epochs/{mid_fname}")
        with bpy.data.libraries.load(mid_fpath, link=False) as (df, dt):
            dt.objects = [n for n in df.objects if n.startswith("MID_")]
        for ob in dt.objects:
            if ob and ob.type == "MESH":
                mid_coll.objects.link(ob)
                build_ship.apply_mirror_or_bake(ob, centerline=False, scene=scene)

        real_objs = [ob for ob in bpy.data.objects if ob.type == "MESH" and not ob.name.startswith(("REF_", "FX_"))]

        # 严格审计 116 个正式船体网格（材质与喷焰均不得破坏几何）
        audit = build_ship.kit.audit_objects(real_objs)
        if audit["nonmanifold"] != 0 or audit["degenerate"] != 0:
            raise RuntimeError(f"几何门禁失败: {audit}")

        # 应用全船重工材质 + 喷口钛金属热回火 + 双层体积等离子喷焰 + 合成器辉光
        mat_info = mat_ship_core.apply_ship_materials(scene, damaged=damaged, with_plumes=True)

        # 灯光与 Cycles OPTIX 设置（保留/刷新 RIG_SHOWCASE 展示三点布光）
        _setup_cycles_gpu(scene, samples=samples, res=res)
        for ob in list(bpy.data.objects):
            if ob.type in ("LIGHT", "CAMERA"):
                bpy.data.objects.remove(ob, do_unlink=True)
        for c in list(bpy.data.collections):
            if c.name == "RIG_SHOWCASE":
                bpy.data.collections.remove(c)
        build_ship.setup_showcase_lighting(scene)

        # 统一套用绑定级分组 + 世界镜像枢轴（含喷焰同步镜像）
        from tools import rig_ship
        rig_info = rig_ship.apply_ship_rig(scene, verify_symmetry=True)

        # 保存样件 .blend（带时间戳，只写 build/samples/，不碰封版目录）
        stamp = time.strftime("%Y%m%d%H%M")
        out_name = f"{tag}_epoch2_{mode}_{stamp}"
        out_blend = guard_output(os.path.join(ROOT, "build", "samples", f"{out_name}.blend"))
        bpy.ops.wm.save_as_mainfile(filepath=out_blend)

        # 渲染 5 组高清图（全船前 3/4、全船尾 3/4 能量喷射、驾驶舱英雄特写、尾喷口特写、全船侧视总览）
        rdir = os.path.join(ROOT, "renders", "sample")
        os.makedirs(rdir, exist_ok=True)
        cams = [
            ("hero_front34",  (40.0, -44.0, 17.5), (0.0, 0.5, 0.8), 46),
            ("hero_rear34",   (34.0,  46.0, 14.0), (0.0, 6.0, 0.5), 46),
            ("close_cockpit", (12.5, -28.5, 6.2),  (0.0, -18.5, 2.8), 65),
            ("close_nozzles", (19.0,  34.5, 6.8),  (3.5, 20.0, 0.8), 52),
            ("side_full",     (72.0,   1.5, 1.5),  (0.0,  1.5, 1.0), 50),
        ]
        renders = {}
        lock_path = build_ship.acquire_render_lock()
        try:
            for cname, loc, tgt, lens in cams:
                rp = os.path.join(rdir, f"{out_name}_{cname}.png")
                _render_cam(scene, cname, loc, tgt, lens, rp)
                renders[cname] = rp
        finally:
            build_ship.release_render_lock(lock_path)

        print("DSH_RESULT " + json.dumps({
            "ok": True,
            "mode": mode,
            "out_blend": out_blend,
            "audit_real_ship": audit,
            "mat_info": mat_info,
            "renders": renders,
            "elapsed_s": round(time.time() - t0, 2),
        }, ensure_ascii=False))
    finally:
        bpy.context.preferences.edit.use_global_undo = True


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    mode = argv[0] if argv else "textured"
    samples = int(argv[1]) if len(argv) > 1 else 64
    tag = argv[2] if len(argv) > 2 else "ship_core6"
    run_edition(mode=mode, samples=samples, res=(1600, 900), tag=tag)
