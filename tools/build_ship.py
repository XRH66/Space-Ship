# -*- coding: utf-8 -*-
"""
tools/build_ship.py —— 全船无头合龙与装配验证脚本（D032）

用法：
  blender.exe -b --factory-startup --python tools/build_ship.py -- [选项]

选项：
  --out=<名>            输出名（默认 ship_assembly_v0 -> build/samples/ship_assembly_v0.blend）
  --mid08=epoch1|epoch2|build
                        08 模块来源：epoch1（默认，冻结白模快照）/ epoch2（标杆标准材质）/ build（实时调 mod_B0_mid08.py）
                        注：epoch1/epoch2 快照已归档到 build/epochs/_archive/，由 resolve_asset 自动回落
  --half-side           只保留 +X 右舷，不加对称镜像
  --no-blockout         不叠加 B1 白模大框架参考体（REF_BLOCKOUT）
  --no-bboxes           不叠加 gate/assemblies.json 总成包围框线框（REF_BBOX）
  --render              额外用 Cycles OPTIX 渲染全船 side/top/front/oblique 四视总览图
  --samples=N           渲染采样数（默认 48）
  --res=WxH             渲染分辨率（默认 1600x900）

规范：
  - 脚本前后自动关闭/恢复 use_global_undo（AGENTS.md 防卡死硬规则）
  - 渲染受 build/render.lock 互斥保护（Windows O_CREAT|O_EXCL，最多 2 并发槽位此处取单锁保守护航）
  - 仅审计正式船体对象（不含 REF_* 参考框架），末尾单行输出 DSH_RESULT {json}
"""
import bpy
import bmesh
import importlib.util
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
import spec
from modules import ship_kit as kit
from tools.asset_paths import resolve_asset, guard_output

# ============================================================ 已注册正式构件列表
# 新构件通过单件验收后追加到此表：
#   {"id": "SPD_keel", "path": "modules/mod_B1_spd_keel.py", "centerline": True, "enabled": True}
REGISTERED_MODULES = [
    {"id": "SPD_keel", "path": "modules/mod_B1_spd_keel.py", "batch": "B1", "centerline": True, "enabled": True},
    {"id": "FWD_wedge", "path": "modules/mod_B1_fwd_wedge.py", "batch": "B1", "centerline": True, "enabled": True},
    {"id": "ENG_housing", "path": "modules/mod_B1_eng_housing.py", "batch": "B1", "centerline": False, "enabled": True},
    {"id": "POD_duc", "path": "modules/mod_B5_pod_duc.py", "batch": "B5", "centerline": False, "enabled": True},
    {"id": "CPK_cockpit", "path": "modules/mod_B2_cockpit.py", "batch": "B2", "centerline": True, "enabled": True},
    {"id": "TRS_mid", "path": "modules/mod_B3_trs_mid.py", "batch": "B3", "centerline": False,
     "enabled": os.path.isfile(os.path.join(ROOT, "modules", "mod_B3_trs_mid.py"))},
    {"id": "LDG_fwd", "path": "modules/mod_B6_ldg_fwd.py", "batch": "B6", "centerline": True,
     "enabled": os.path.isfile(os.path.join(ROOT, "modules", "mod_B6_ldg_fwd.py"))},
]

# F2 / D052：左舷文字翻正的「08」真几何件。这些对象不调用普通 apply_mirror_x，
# 而是烘成绕竖轴 (X=0, Y=Yc) 180° 的旋转拷贝（左舷字形与读向同时正过来）。
# 前提：PIVOT_MID_08 只允许平移与绕 X 轴旋转；一旦出现绕 Y/Z 的旋转，烘进网格的左舷字牌
# 会和镜像船体错开，必须重新评估。
PORT_READABLE_GEOM = {"MID_number_01"}

# 若某总成已有正式模块，从 REF_BLOCKOUT 中剔除对应旧白模代理块（避免视觉遮挡）
REPLACED_BLOCKOUT_OBJS = {
    "MID_08": {"MID_blk_02", "MID_08_blk"},
    "SPD_keel": {"SPD_blk_01"},
    "FWD_wedge": {"FWD_blk_01", "MID_blk_01"},
    "ENG_housing": {"ENG_blk_01", "POD_blk_02", "AUX_blk_01", "AUX_blk_02"},
    "POD_duc": {"POD_blk_01", "DUC_blk_01", "DUC_blk_02"},
    "CPK_cockpit": {"CPK_blk_01", "CPK_blk_02"},
    "TRS_mid": {"TRS_blk_01"},
}


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = {
        "out": "ship_assembly_v0",
        "mid08": "epoch1",
        "half_side": False,
        "with_blockout": True,
        "with_bboxes": True,
        "render": False,
        "samples": 48,
        "res": "1600x900",
    }
    for a in argv:
        if a == "--half-side":
            opt["half_side"] = True
        elif a == "--no-blockout":
            opt["with_blockout"] = False
        elif a == "--no-bboxes":
            opt["with_bboxes"] = False
        elif a == "--render":
            opt["render"] = True
        elif a.startswith("--"):
            k, _, v = a[2:].partition("=")
            if k in ("out", "mid08", "res") and v:
                opt[k] = v
            elif k == "samples" and v:
                opt["samples"] = int(v)
    return opt


def clear_scene():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights, bpy.data.images):
        for d in list(block):
            if d.users == 0:
                block.remove(d)


def apply_mirror_x(ob, centerline=False):
    if ob.type != "MESH":
        return
    if any(m.type == "MIRROR" for m in ob.modifiers):
        return
    if centerline:
        # 剔除对称面 X=0 上的封口内面及其遗留的对角悬空边，避免 Mirror 合并后产生内部非流形面或孤立边
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        cap_faces = [f for f in bm.faces if all(abs(v.co.x) < 1e-4 for v in f.verts)]
        if cap_faces:
            bmesh.ops.delete(bm, geom=cap_faces, context="FACES_ONLY")
            loose_edges = [e for e in bm.edges if len(e.link_faces) == 0]
            if loose_edges:
                bmesh.ops.delete(bm, geom=loose_edges, context="EDGES")
            loose_verts = [v for v in bm.verts if len(v.link_edges) == 0]
            if loose_verts:
                bmesh.ops.delete(bm, geom=loose_verts, context="VERTS")
            bm.to_mesh(ob.data)
        bm.free()
    md = ob.modifiers.new("Mirror_X", "MIRROR")
    md.use_axis = (True, False, False)
    md.use_clip = True
    md.merge_threshold = 0.002
    if centerline:
        md.use_bisect_axis = (True, False, False)
        # 对跨对称面构件，将 Mirror 移到 Bevel/WeightedNormal 之前，避免中轴缝被倒角
        try:
            bpy.context.view_layer.objects.active = ob
            while ob.modifiers.find(md.name) > 0:
                bpy.ops.object.modifier_move_up(modifier=md.name)
        except Exception:
            pass


def ensure_mirror_origin(scene):
    """提前建立世界镜像原点空物体（rig_ship 之后会复用同名对象并挂到 SHIP_ROOT）。"""
    ob = bpy.data.objects.get("MIRROR_ORIGIN_X0")
    if ob is None:
        ob = bpy.data.objects.new("MIRROR_ORIGIN_X0", None)
        ob.empty_display_type = "PLAIN_AXES"
        ob.empty_display_size = 1.0
        scene.collection.objects.link(ob)
    return ob


def apply_mirror_or_bake(ob, centerline=False, scene=None):
    """普通件走 apply_mirror_x；PORT_READABLE_GEOM 件先建镜像再烘焙成旋转拷贝。"""
    apply_mirror_x(ob, centerline=centerline)
    if ob.name not in PORT_READABLE_GEOM:
        return None
    scene = scene or bpy.context.scene
    mirrors = [m for m in ob.modifiers if m.type == "MIRROR"]
    if len(mirrors) != 1:
        raise RuntimeError("%s 期望 1 个 MIRROR 修改器，实际 %d" % (ob.name, len(mirrors)))
    mirrors[0].mirror_object = ensure_mirror_origin(scene)
    from tools.portflip_lib import bake_port_readable
    return bake_port_readable(ob)


def load_mid08(scene, source_mode, do_mirror):
    coll = bpy.data.collections.new("ASM_MID_08")
    scene.collection.children.link(coll)
    objs = []
    if source_mode in ("epoch1", "epoch2"):
        fname = "mid08_epoch1_clay_done.blend" if source_mode == "epoch1" else "mid08_epoch2_textured.blend"
        fpath = resolve_asset(f"build/epochs/{fname}")
        with bpy.data.libraries.load(fpath, link=False) as (data_from, data_to):
            data_to.objects = [n for n in data_from.objects if n.startswith("MID_")]
        for ob in data_to.objects:
            if ob is None or ob.type != "MESH":
                continue
            coll.objects.link(ob)
            objs.append(ob)
    elif source_mode == "build":
        mod_path = os.path.join(ROOT, "modules", "mod_B0_mid08.py")
        sp = importlib.util.spec_from_file_location("mod_MID_08", mod_path)
        mod = importlib.util.module_from_spec(sp)
        sys.modules["mod_MID_08"] = mod
        sp.loader.exec_module(mod)
        names = mod.build({"spec": spec, "collection": coll, "side": "R", "batch": "B0"})
        objs = [bpy.data.objects[n] for n in names if n in bpy.data.objects]
    else:
        raise ValueError("未知 --mid08 模式: " + source_mode)

    if do_mirror:
        for ob in objs:
            apply_mirror_or_bake(ob, centerline=False, scene=scene)
    return objs


def load_registered_module(scene, entry, do_mirror):
    mod_id = entry["id"]
    mod_path = entry["path"] if os.path.isabs(entry["path"]) else os.path.join(ROOT, entry["path"])
    coll = bpy.data.collections.new("ASM_" + mod_id)
    scene.collection.children.link(coll)
    sp = importlib.util.spec_from_file_location("mod_" + mod_id, mod_path)
    mod = importlib.util.module_from_spec(sp)
    sys.modules["mod_" + mod_id] = mod
    sp.loader.exec_module(mod)
    names = mod.build({"spec": spec, "collection": coll, "side": "R", "batch": entry.get("batch", "B1")})
    objs = [bpy.data.objects[n] for n in names if n in bpy.data.objects]
    if do_mirror:
        for ob in objs:
            apply_mirror_or_bake(ob, centerline=bool(entry.get("centerline", False)), scene=scene)
    return objs


def load_ref_blockout(scene, skip_names):
    """挂载 B1 白模体块作为半透明/线框位置参照（不进最终资产，见 D015）。"""
    mod_path = os.path.join(ROOT, "modules", "mod_B1_blockout.py")
    if not os.path.isfile(mod_path):
        return []
    coll = bpy.data.collections.new("REF_BLOCKOUT")
    scene.collection.children.link(coll)
    sp = importlib.util.spec_from_file_location("mod_B1_blockout", mod_path)
    mod = importlib.util.module_from_spec(sp)
    sys.modules["mod_B1_blockout"] = mod
    sp.loader.exec_module(mod)
    names = mod.build({"spec": spec, "collection": coll, "side": "R", "batch": "B1"})

    # 统一换为淡灰半透明参考材质，并在视口以 WIRE/SOLID 清晰区分正式件
    ghost = bpy.data.materials.get("M_Ref_Blockout") or bpy.data.materials.new("M_Ref_Blockout")
    ghost.use_nodes = True
    bsdf = kit.find_principled(ghost.node_tree)
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.38, 0.42, 0.48, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.85
        if "Alpha" in bsdf.inputs:
            bsdf.inputs["Alpha"].default_value = 0.25
    ghost.diffuse_color = (0.38, 0.42, 0.48, 0.25)

    kept = []
    for n in names:
        ob = bpy.data.objects.get(n)
        if ob is None:
            continue
        if n in skip_names:
            bpy.data.objects.remove(ob, do_unlink=True)
            continue
        ob.data.materials.clear()
        ob.data.materials.append(ghost)
        ob.display_type = "WIRE"
        kept.append(ob)
    return kept


def load_ref_bboxes(scene, do_mirror):
    """从 gate/assemblies.json 建各总成包围框线框，用于空间基准核对（D015）。"""
    gate_path = os.path.join(ROOT, "gate", "assemblies.json")
    if not os.path.isfile(gate_path):
        return []
    with open(gate_path, encoding="utf-8") as f:
        data = json.load(f)
    coll = bpy.data.collections.new("REF_BBOX")
    scene.collection.children.link(coll)
    created = []
    for asm in data.get("assemblies", []):
        w = asm.get("world") or {}
        tt = w.get("t")
        zz = w.get("z")
        xx = w.get("x")
        if not tt or not zz or not xx:
            continue
        y0, y1 = spec.y_of(tt[0]), spec.y_of(tt[1])
        z0, z1 = float(zz[0]), float(zz[1])
        x0 = -float(xx[1]) if (do_mirror and float(xx[0]) <= 1e-4) else float(xx[0])
        x1 = float(xx[1])
        verts = [
            (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
            (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
        ]
        edges = [
            (0, 1), (1, 2), (2, 3), (3, 0),
            (4, 5), (5, 6), (6, 7), (7, 4),
            (0, 4), (1, 5), (2, 6), (3, 7),
        ]
        me = bpy.data.meshes.new("BBOX_" + asm["id"])
        me.from_pydata(verts, edges, [])
        me.update()
        ob = bpy.data.objects.new("BBOX_" + asm["id"], me)
        ob.display_type = "WIRE"
        ob.hide_render = True
        coll.objects.link(ob)
        created.append(ob)
    return created


def acquire_render_lock(timeout_s=120.0):
    lock_path = os.path.join(ROOT, "build", "render.lock")
    os.makedirs(os.path.dirname(lock_path), exist_ok=True)
    t0 = time.time()
    while True:
        try:
            fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_RDWR)
            os.write(fd, ("%d %s\n" % (os.getpid(), time.strftime("%Y-%m-%d %H:%M:%S"))).encode("utf-8"))
            os.close(fd)
            return lock_path
        except FileExistsError:
            if time.time() - t0 > timeout_s:
                raise TimeoutError("等待渲染互斥锁超时: " + lock_path)
            time.sleep(0.5)


def release_render_lock(lock_path):
    try:
        if lock_path and os.path.exists(lock_path):
            os.remove(lock_path)
    except OSError:
        pass


def setup_showcase_lighting(scene):
    """在合龙 .blend 中持久化一套工业展示级三点布光 + 深灰渐变环境（RIG_SHOWCASE，不计入正式船体审计）。"""
    # 1. 色彩管理与 Cycles GPU 预设（GUI 切到 Rendered / Material Preview 即出展示质感）
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = (d.type == "OPTIX")
        scene.render.engine = "CYCLES"
        scene.cycles.device = "GPU"
        scene.cycles.use_denoising = True
    except Exception:
        pass
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0

    # 2. 低反射深灰蓝展厅环境（突出橙甲与深炭金属高光层次，不发灰）
    world = bpy.data.worlds.get("W_SHOWCASE") or bpy.data.worlds.new("W_SHOWCASE")
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    n_out = nt.nodes.new("ShaderNodeOutputWorld")
    n_bg = nt.nodes.new("ShaderNodeBackground")
    n_ramp = nt.nodes.new("ShaderNodeValToRGB")
    n_sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    n_tc = nt.nodes.new("ShaderNodeTexCoord")
    n_ramp.color_ramp.elements[0].position = 0.0
    n_ramp.color_ramp.elements[0].color = (0.045, 0.052, 0.068, 1.0)
    n_ramp.color_ramp.elements[1].position = 0.65
    n_ramp.color_ramp.elements[1].color = (0.14, 0.16, 0.20, 1.0)
    n_bg.inputs["Strength"].default_value = 0.85
    nt.links.new(n_tc.outputs["Generated"], n_sep.inputs["Vector"])
    nt.links.new(n_sep.outputs["Z"], n_ramp.inputs["Fac"])
    nt.links.new(n_ramp.outputs["Color"], n_bg.inputs["Color"])
    nt.links.new(n_bg.outputs["Background"], n_out.inputs["Surface"])
    scene.world = world

    rig = bpy.data.collections.new("RIG_SHOWCASE")
    scene.collection.children.link(rig)

    def aim(ob, loc, target):
        ob.location = loc
        ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    # 3. 主光（前上右舷暖白太阳，锐利勾勒三级折脊、27°/20° 折面与管线阴影）
    d_key = bpy.data.lights.new("LIGHT_SHOWCASE_KEY", "SUN")
    d_key.energy = 3.8
    d_key.color = (1.0, 0.96, 0.90)
    d_key.angle = math.radians(2.5)
    l_key = bpy.data.objects.new("LIGHT_SHOWCASE_KEY", d_key)
    aim(l_key, (28.0, -32.0, 34.0), (0.0, 0.0, 1.5))
    rig.objects.link(l_key)

    # 4. 轮廓光（后上左舷冷青大面光，拉出脊柱高台、引擎罩与 08 装甲金属亮边）
    d_rim = bpy.data.lights.new("LIGHT_SHOWCASE_RIM", "AREA")
    d_rim.energy = 16000.0
    d_rim.color = (0.72, 0.86, 1.0)
    d_rim.shape = "RECTANGLE"
    d_rim.size = 20.0
    d_rim.size_y = 12.0
    l_rim = bpy.data.objects.new("LIGHT_SHOWCASE_RIM", d_rim)
    aim(l_rim, (-28.0, 26.0, 18.0), (0.0, 2.0, 2.0))
    rig.objects.link(l_rim)

    # 5. 补光（前下左舷柔和大面光，托起下颌 FWD_aux_pod 百叶、露空桁架与腹部细节不死黑）
    d_fill = bpy.data.lights.new("LIGHT_SHOWCASE_FILL", "AREA")
    d_fill.energy = 5500.0
    d_fill.color = (0.86, 0.91, 1.0)
    d_fill.shape = "RECTANGLE"
    d_fill.size = 24.0
    d_fill.size_y = 14.0
    l_fill = bpy.data.objects.new("LIGHT_SHOWCASE_FILL", d_fill)
    aim(l_fill, (-26.0, -24.0, -6.0), (0.0, -2.0, 0.5))
    rig.objects.link(l_fill)

    # 6. 英雄 3/4 展示相机
    cd = bpy.data.cameras.new("CAM_SHOWCASE")
    cd.lens = 45.0
    cd.clip_end = 500.0
    cam = bpy.data.objects.new("CAM_SHOWCASE", cd)
    aim(cam, (30.0, -32.0, 15.5), (0.0, -1.0, 1.5))
    rig.objects.link(cam)
    scene.camera = cam
    return rig


def render_assembly_views(scene, out_name, samples, res_str):
    out_dir = os.path.join(ROOT, "renders", "assembly")
    os.makedirs(out_dir, exist_ok=True)

    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type == "OPTIX")
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 6
    try:
        scene.cycles.denoising_use_gpu = True
    except Exception:
        pass

    W, H = [int(x) for x in res_str.lower().split("x")]
    scene.render.resolution_x = W
    scene.render.resolution_y = H
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"

    world = bpy.data.worlds.get("W_ASM") or bpy.data.worlds.new("W_ASM")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.36, 0.37, 0.39, 1.0)
        bg.inputs["Strength"].default_value = 1.0
    scene.world = world

    rig = bpy.data.collections.new("RIG_ASM")
    scene.collection.children.link(rig)
    ld = bpy.data.lights.new("SUN_ASM", "SUN")
    ld.energy = 3.0
    ld.angle = math.radians(2.0)
    sun = bpy.data.objects.new("SUN_ASM", ld)
    sun.rotation_euler = (-Vector((0.45, -0.52, 0.72)).normalized()).to_track_quat("-Z", "Y").to_euler()
    rig.objects.link(sun)

    cam_d = bpy.data.cameras.new("CAM_ASM")
    cam = bpy.data.objects.new("CAM_ASM", cam_d)
    rig.objects.link(cam)
    scene.camera = cam

    def look_at(loc, target):
        cam.location = loc
        cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    cz = 0.5 * (spec.Z_BOTTOM + spec.Z_TOP)
    files = {}
    views = [
        ("side",    "ORTHO", 52.0, "HORIZONTAL", (40.0, 0.0, cz), (0.0, 0.0, cz)),
        ("top",     "ORTHO", 52.0, "HORIZONTAL", None, None),
        ("front",   "ORTHO", 22.0, "VERTICAL",   None, None),
        ("oblique", "PERSP", 42.0, "AUTO",       (34.0, -34.0, 20.0), (0.0, 0.0, cz)),
    ]
    lock_path = acquire_render_lock()
    try:
        for vname, ctype, scale_or_lens, sfit, loc, tgt in views:
            cam_d.type = ctype
            cam_d.sensor_fit = sfit
            if ctype == "ORTHO":
                cam_d.ortho_scale = scale_or_lens
            else:
                cam_d.lens = scale_or_lens
            if vname == "top":
                cam.location = (0.0, 0.0, 45.0)
                cam.rotation_euler = (0.0, 0.0, math.radians(90.0))
            elif vname == "front":
                cam.location = (0.0, -45.0, cz)
                cam.rotation_euler = (math.radians(90.0), 0.0, 0.0)
            else:
                look_at(loc, tgt)
            p = os.path.join(out_dir, "%s_%s.png" % (out_name, vname))
            scene.render.filepath = p
            bpy.ops.render.render(write_still=True)
            files[vname] = p
    finally:
        release_render_lock(lock_path)

    # 清理渲染临时灯光相机，保持落盘 .blend 干净
    for ob in list(rig.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.collections.remove(rig)
    return files


def main():
    t0 = time.time()
    opt = parse_args()
    prev_undo = bpy.context.preferences.edit.use_global_undo
    bpy.context.preferences.edit.use_global_undo = False
    try:
        clear_scene()
        scene = bpy.context.scene
        do_mirror = not opt["half_side"]

        real_objs = []
        loaded_ids = []
        mod_objs = {}

        # 1. 挂载冻结基准 08 模块
        mid_objs = load_mid08(scene, opt["mid08"], do_mirror)
        real_objs.extend(mid_objs)
        loaded_ids.append("MID_08")
        mod_objs["MID_08"] = mid_objs

        # 2. 挂载其余已注册正式模块
        for entry in REGISTERED_MODULES:
            if not entry.get("enabled", True):
                continue
            objs = load_registered_module(scene, entry, do_mirror)
            real_objs.extend(objs)
            loaded_ids.append(entry["id"])
            mod_objs[entry["id"]] = objs

        # 3. 可选挂载 B1 白模参照与 assemblies.json 包围框
        ref_blockout_cnt = 0
        if opt["with_blockout"]:
            skip = set()
            for lid in loaded_ids:
                skip |= REPLACED_BLOCKOUT_OBJS.get(lid, set())
            ref_blockout_cnt = len(load_ref_blockout(scene, skip))

        ref_bbox_cnt = 0
        if opt["with_bboxes"]:
            ref_bbox_cnt = len(load_ref_bboxes(scene, do_mirror))

        # 4. 仅审计正式船体对象（Mirror 后求值态）+ D040 跨模块网格级 BVH 干涉检查（含白名单）
        audit = kit.audit_objects(real_objs)
        wl = {tuple(sorted(p)) for p in getattr(spec, "MASKS", {}).get("bvh_whitelist", [])}
        bvh_unexpected = []
        bvh_whitelisted = []
        mids = list(mod_objs.keys())
        for i in range(len(mids)):
            for j in range(i + 1, len(mids)):
                a, b = mids[i], mids[j]
                hits = kit.bvh_overlap_pairs(mod_objs[a], mod_objs[b])
                if not hits:
                    continue
                rec = {"pair": [a, b], "hit_count": len(hits), "sample": hits[:3]}
                if tuple(sorted((a, b))) in wl:
                    bvh_whitelisted.append(rec)
                else:
                    bvh_unexpected.append(rec)

        # 5. 可选渲染全船 4 视
        renders = {}
        if opt["render"]:
            renders = render_assembly_views(scene, opt["out"], opt["samples"], opt["res"])

        # 5b. 挂载持久化展示级三点布光（RIG_SHOWCASE），后续每次合龙默认自带
        setup_showcase_lighting(scene)

        # 5c. 重构为全船绑定级分组 + 世界镜像枢轴（SHIP_ROOT / MIRROR_ORIGIN_X0 / PIVOT_*）
        if do_mirror:
            from tools import rig_ship
            rig_ship.apply_ship_rig(scene, verify_symmetry=False)

        # 6. 落盘 build/samples/<out>.blend
        out_dir = os.path.join(ROOT, "build", "samples")
        os.makedirs(out_dir, exist_ok=True)
        out_blend = guard_output(os.path.join(out_dir, opt["out"] + ".blend"))
        bpy.ops.wm.save_as_mainfile(filepath=out_blend)

        res = {
            "ok": (audit["nonmanifold"] == 0 and audit["degenerate"] == 0 and not audit["bad_slots"]),
            "out_blend": out_blend,
            "loaded_modules": loaded_ids,
            "mid08_source": opt["mid08"],
            "mirrored_x": do_mirror,
            "ref_blockout_objects": ref_blockout_cnt,
            "ref_bbox_objects": ref_bbox_cnt,
            "audit_real_ship": audit,
            "bvh_unexpected": bvh_unexpected,
            "bvh_whitelisted": bvh_whitelisted,
            "renders": renders,
            "elapsed_s": round(time.time() - t0, 2),
        }
        print("DSH_RESULT " + json.dumps(res, ensure_ascii=False))
    finally:
        bpy.context.preferences.edit.use_global_undo = prev_undo


if __name__ == "__main__":
    main()
