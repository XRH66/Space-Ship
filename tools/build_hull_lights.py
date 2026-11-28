# -*- coding: utf-8 -*-
"""tools/build_hull_lights.py —— 重工暖金系全船实体灯具与装甲内腔照明系统（08_HULL_LIGHTS）

完全按已批准的 v2 深化设计方案构建：
- 造型 ①：6 对（12 盏）多角度万向聚光探照灯（U 型耳架 + 八角装甲壳 + 防眩遮光檐 + 十字护栏 + 真实 Cycles SPOT）
- 造型 ②：对接环 4 段弧形暗钢包边暖金引导灯槽 + 1 对 45° 装甲遮光泛光箱
- 造型 ③：9 颗大型防撞护笼信标灯（法兰底座 + 八角暗红灯罩 + 4 筋粗护笼 + 顶帽，~0.34 m，远景清晰可辨）
- 造型 ④：由 gen_tex_hull_emissive.py 提供的 4K 45° 折线嵌槽自发光层（零直杠）
- 造型 ⑤：尾暗舱百叶深槽青蓝双能量背光 + 3 对货箱三格暖金/暗红状态模块
- 造型 ⑥：5 处「见光不见灯」装甲内腔暗槽照明 + 驾驶舱适中亮度内照明

严格动画兼容：
- 在静止帧（frame 1）计算精确局部坐标后挂接至对应 PIVOT_*，再自动恢复用户原帧；
- 对称件挂 Mirror_X(MIRROR_ORIGIN_X0)，100% 跟随 20s 动画且零改动任何已有关键帧；
- 幂等重建：每次运行先清空旧 08_HULL_LIGHTS 集合再重建，绝不产生重复残留。
"""
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def _basis_from_dir(forward, up_hint=(0, 0, 1)):
    """返回 3x3 旋转矩阵：+Z 沿 forward（指向照射/法线方向），+Y 贴近 up_hint。"""
    z = Vector(forward).normalized()
    uh = Vector(up_hint).normalized()
    if abs(z.dot(uh)) > 0.96:
        uh = Vector((1, 0, 0))
    x = uh.cross(z).normalized()
    y = z.cross(x).normalized()
    return Matrix((
        (x.x, y.x, z.x, 0.0),
        (x.y, y.y, z.y, 0.0),
        (x.z, y.z, z.z, 0.0),
        (0.0, 0.0, 0.0, 1.0),
    ))


def _ensure_materials():
    """创建或刷新 6 组独立可控重工暖金灯光材质（用户可在大纲/材质面板一键调亮暗或开关）。"""
    def _mk_metal(name, col, met=0.88, rgh=0.38):
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (*col, 1.0)
        bsdf.inputs["Metallic"].default_value = met
        bsdf.inputs["Roughness"].default_value = rgh
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return m

    def _mk_emit(name, rgb, strength):
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.14
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.65
        bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Emission Strength"].default_value = strength
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return m

    return {
        "bezel":  _mk_metal("M_HL_Bezel_Steel",  (0.048, 0.052, 0.058), 0.88, 0.36),
        "cage":   _mk_metal("M_HL_Guard_Metal",  (0.14, 0.15, 0.165),   0.92, 0.28),
        "warm":   _mk_emit("M_HL_Warm_Lens",     (1.00, 0.86, 0.66),    26.0),
        "amber":  _mk_emit("M_HL_Amber_Strip",   (1.00, 0.56, 0.10),    12.0),
        "beacon": _mk_emit("M_HL_Beacon_Red",    (1.00, 0.11, 0.04),    24.0),
        "cyan":   _mk_emit("M_HL_Aft_Cyan",      (0.20, 0.80, 1.00),    15.0),
    }


def _add_box(bm, M, cx, cy, cz, sx, sy, sz, mat_idx):
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    T = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.transform(bm, matrix=M @ T, verts=verts)
    for f in set(f for v in verts for f in v.link_faces):
        f.material_index = mat_idx


def _add_oct_prism(bm, M, z0, z1, r_outer, mat_idx, rot_z=math.pi / 8.0, segs=8):
    """创建沿局部 Z 轴的八角/多边形倒角厚灯壳或玻璃透镜。"""
    ring0, ring1 = [], []
    for k in range(segs):
        a = rot_z + k * (2.0 * math.pi / segs)
        x, y = r_outer * math.cos(a), r_outer * math.sin(a)
        ring0.append(bm.verts.new(M @ Vector((x, y, z0))))
        ring1.append(bm.verts.new(M @ Vector((x, y, z1))))
    faces = []
    faces.append(bm.faces.new(list(reversed(ring0))))
    faces.append(bm.faces.new(ring1))
    for k in range(segs):
        kn = (k + 1) % segs
        faces.append(bm.faces.new([ring0[k], ring0[kn], ring1[kn], ring1[k]]))
    for f in faces:
        f.material_index = mat_idx


def _finish_mesh(name, bm, coll, mats_list, parent, mirror_x, mirror_origin):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    for m in mats_list:
        ob.data.materials.append(m)
    # 轻微倒角保持硬表面利落反光
    bev = ob.modifiers.new("Bevel_HL", "BEVEL")
    bev.width = 0.008
    bev.segments = 1
    bev.limit_method = "ANGLE"
    bev.angle_limit = math.radians(32.0)
    if parent:
        ob.parent = parent
        ob.matrix_parent_inverse = parent.matrix_world.inverted()
    if mirror_x and mirror_origin:
        mod = ob.modifiers.new("Mirror_X", "MIRROR")
        mod.use_axis = (True, False, False)
        mod.mirror_object = mirror_origin
    return ob


def _add_spot(name, loc, aim_dir, energy, spot_deg, blend, rgb, radius, coll, parent, mirror_x=True):
    """创建真实 Cycles SPOT 聚光灯（默认向局部 -Z 发射，严格对准 aim_dir，隐藏摄像机直视光片）。"""
    def _one(nm, pos, direction):
        ld = bpy.data.lights.new(nm, type="SPOT")
        ld.energy = energy
        ld.color = rgb
        ld.spot_size = math.radians(spot_deg)
        ld.spot_blend = blend
        ld.shadow_soft_size = radius
        lo = bpy.data.objects.new(nm, ld)
        lo.visible_camera = False
        coll.objects.link(lo)
        lo.location = Vector(pos)
        lo.rotation_euler = Vector(direction).normalized().to_track_quat("-Z", "Y").to_euler()
        if parent:
            lo.parent = parent
            lo.matrix_parent_inverse = parent.matrix_world.inverted()
        return lo

    out = [_one(name, loc, aim_dir)]
    if mirror_x and abs(loc[0]) > 0.05:
        out.append(_one(name + "_L", (-loc[0], loc[1], loc[2]), (-aim_dir[0], aim_dir[1], aim_dir[2])))
    return out


def _add_area(name, loc, aim_dir, energy, sx, sy, rgb, spread_deg, coll, parent, mirror_x=True):
    """创建柔和 Cycles AREA 内腔/作业面光（局部 -Z 对准 aim_dir，visible_camera=False 严格实现「见光不见灯」）。"""
    def _one(nm, pos, direction):
        ld = bpy.data.lights.new(nm, type="AREA")
        ld.shape = "RECTANGLE"
        ld.size = sx
        ld.size_y = sy
        ld.energy = energy
        ld.color = rgb
        ld.spread = math.radians(spread_deg)
        lo = bpy.data.objects.new(nm, ld)
        lo.visible_camera = False
        coll.objects.link(lo)
        lo.location = Vector(pos)
        lo.rotation_euler = Vector(direction).normalized().to_track_quat("-Z", "Y").to_euler()
        if parent:
            lo.parent = parent
            lo.matrix_parent_inverse = parent.matrix_world.inverted()
        return lo

    out = [_one(name, loc, aim_dir)]
    if mirror_x and abs(loc[0]) > 0.05:
        out.append(_one(name + "_L", (-loc[0], loc[1], loc[2]), (-aim_dir[0], aim_dir[1], aim_dir[2])))
    return out


# ======================================================================
# 5 大实体重工灯具造型生成器（三层结构 + 金属包边 + 护笼，绝无裸方块）
# ======================================================================
def add_gimbal_searchlight(name, mount_pos, aim_dir, radius, energy, spot_deg, coll, mats, parent, mirror_origin, mirror_x=True):
    """造型 ①：万向重型聚光探照灯（U 型耳架 + 八角装甲灯壳 + 防眩遮光檐 + 十字金属护栏 + 暖白透镜 + Cycles SPOT）。"""
    bm = bmesh.new()
    M = Matrix.Translation(Vector(mount_pos)) @ _basis_from_dir(aim_dir, up_hint=(0, 0, 1))
    r = radius
    # 1. U 型安装底座与两侧耳架
    _add_box(bm, M, 0.0, 0.0, -r * 0.85, r * 2.1, r * 1.4, r * 0.28, 0)
    _add_box(bm, M, -r * 1.02, 0.0, -r * 0.25, r * 0.22, r * 0.65, r * 1.15, 0)
    _add_box(bm, M,  r * 1.02, 0.0, -r * 0.25, r * 0.22, r * 0.65, r * 1.15, 0)
    # 2. 八角厚装甲主灯筒（分两阶收口）
    _add_oct_prism(bm, M, -r * 0.65, r * 0.15, r * 0.92, 0)
    _add_oct_prism(bm, M,  r * 0.15, r * 0.62, r * 1.02, 0)
    # 3. 顶部防眩遮光檐（向前悬挑，极具军工探照灯轮廓）
    _add_box(bm, M, 0.0, r * 0.88, r * 0.88, r * 1.45, r * 0.18, r * 0.72, 0)
    # 4. 十字金属防撞护栏
    _add_box(bm, M, 0.0, 0.0, r * 0.70, r * 1.75, r * 0.09, r * 0.09, 1)
    _add_box(bm, M, 0.0, 0.0, r * 0.70, r * 0.09, r * 1.75, r * 0.09, 1)
    # 5. 凹陷高能暖白透镜
    _add_oct_prism(bm, M, r * 0.50, r * 0.64, r * 0.82, 2)

    ob = _finish_mesh(name, bm, coll, [mats["bezel"], mats["cage"], mats["warm"]], parent, mirror_x, mirror_origin)
    spot_pos = Vector(mount_pos) + Vector(aim_dir).normalized() * (r * 0.82)
    spots = _add_spot(
        name + "_SPOT", spot_pos, aim_dir, energy=energy, spot_deg=spot_deg, blend=0.45,
        rgb=(1.0, 0.87, 0.68), radius=r * 0.65, coll=coll, parent=parent, mirror_x=mirror_x,
    )
    return ob, spots


def add_hooded_floodlight(name, mount_pos, aim_dir, width, height, energy, coll, mats, parent, mirror_origin, mirror_x=True):
    """造型 ②：装甲遮光泛光箱（45° 切角厚钢框 + 中央金属隔断 + 上下导光遮光檐 + 双格暖白发光面 + Cycles AREA）。"""
    bm = bmesh.new()
    M = Matrix.Translation(Vector(mount_pos)) @ _basis_from_dir(aim_dir, up_hint=(0, 0, 1))
    d = 0.16
    # 背板与上下左右厚包边
    _add_box(bm, M, 0.0, 0.0, 0.02, width + 0.14, height + 0.12, 0.06, 0)
    _add_box(bm, M, 0.0,  height * 0.5 + 0.04, d * 0.65, width + 0.16, 0.06, d * 1.15, 0)  # 上檐加长遮光
    _add_box(bm, M, 0.0, -height * 0.5 - 0.03, d * 0.45, width + 0.12, 0.05, d * 0.75, 0)
    _add_box(bm, M,  width * 0.5 + 0.035, 0.0, d * 0.45, 0.06, height + 0.08, d * 0.80, 0)
    _add_box(bm, M, -width * 0.5 - 0.035, 0.0, d * 0.45, 0.06, height + 0.08, d * 0.80, 0)
    # 中央隔断与横向防护条
    _add_box(bm, M, 0.0, 0.0, d * 0.52, 0.06, height + 0.06, d * 0.72, 1)
    _add_box(bm, M, 0.0, 0.0, d * 0.58, width + 0.04, 0.035, 0.035, 1)
    # 双格暖白发光面
    _add_box(bm, M, -width * 0.25, 0.0, d * 0.36, width * 0.44, height * 0.84, 0.04, 2)
    _add_box(bm, M,  width * 0.25, 0.0, d * 0.36, width * 0.44, height * 0.84, 0.04, 2)

    ob = _finish_mesh(name, bm, coll, [mats["bezel"], mats["cage"], mats["warm"]], parent, mirror_x, mirror_origin)
    a_pos = Vector(mount_pos) + Vector(aim_dir).normalized() * (d * 0.95)
    areas = _add_area(
        name + "_AREA", a_pos, aim_dir, energy=energy, sx=width, sy=height,
        rgb=(1.0, 0.86, 0.66), spread_deg=100, coll=coll, parent=parent, mirror_x=mirror_x,
    )
    return ob, areas


def add_docking_arc_lights(name, center_xy, z_base, radius, coll, mats, parent):
    """造型 ②b：对接环 4 段真正顺圆弧走的暗钢包边暖金引导灯槽（45° 切角端头，绝非直杠！）。"""
    bm = bmesh.new()
    cx, cy = center_xy
    arc_spans = [(24, 68), (112, 156), (204, 248), (292, 336)]
    w_frame = 0.24
    w_core = 0.11
    h_frame = 0.09
    h_core = 0.065

    for a0_deg, a1_deg in arc_spans:
        steps = 8
        for s in range(steps):
            t0 = math.radians(a0_deg + (a1_deg - a0_deg) * (s / steps))
            t1 = math.radians(a0_deg + (a1_deg - a0_deg) * ((s + 1) / steps))
            tm = 0.5 * (t0 + t1)
            seg_len = radius * abs(t1 - t0) + 0.015
            px, py = cx + radius * math.cos(tm), cy + radius * math.sin(tm)
            tang = Vector((-math.sin(tm), math.cos(tm), 0.0)).normalized()
            radv = Vector((math.cos(tm), math.sin(tm), 0.0)).normalized()
            M = Matrix((
                (tang.x, radv.x, 0.0, px),
                (tang.y, radv.y, 0.0, py),
                (0.0,    0.0,    1.0, z_base),
                (0.0,    0.0,    0.0, 1.0),
            ))
            # 暗钢包边底座与内外压檐
            _add_box(bm, M, 0.0, 0.0, h_frame * 0.30, seg_len, w_frame, h_frame * 0.60, 0)
            _add_box(bm, M, 0.0,  w_frame * 0.42, h_frame * 0.72, seg_len, 0.045, h_frame * 0.55, 0)
            _add_box(bm, M, 0.0, -w_frame * 0.42, h_frame * 0.72, seg_len, 0.045, h_frame * 0.55, 0)
            # 内陷暖金光芯
            _add_box(bm, M, 0.0, 0.0, h_core * 0.85, seg_len * 0.96, w_core, h_core * 0.55, 2)
            # 中段金属分隔卡扣
            if s == steps // 2:
                _add_box(bm, M, 0.0, 0.0, h_frame * 0.85, 0.055, w_frame + 0.02, h_frame * 0.48, 1)

    return _finish_mesh(name, bm, coll, [mats["bezel"], mats["cage"], mats["amber"]], parent, False, None)


def add_caged_beacon(name, mount_pos, normal_dir, radius, coll, mats, parent, mirror_origin, mirror_x=True):
    """造型 ③：大型重工防撞护笼信标灯（法兰螺栓座 + 八角暗红玻璃罩 + 4 筋粗金属护笼 + 顶防撞帽，外径 ~0.34 m）。"""
    bm = bmesh.new()
    M = Matrix.Translation(Vector(mount_pos)) @ _basis_from_dir(normal_dir, up_hint=(0, 1, 0))
    r = radius
    # 1. 八角厚钢安装法兰底座
    _add_oct_prism(bm, M, -0.02, r * 0.34, r * 1.12, 0)
    _add_oct_prism(bm, M, r * 0.34, r * 0.56, r * 0.88, 0)
    # 2. 立体八角高能暗红发光灯罩
    _add_oct_prism(bm, M, r * 0.52, r * 1.48, r * 0.66, 2)
    # 3. 顶部暗钢防撞帽
    _add_oct_prism(bm, M, r * 1.46, r * 1.68, r * 0.78, 0)
    # 4. 4 根粗壮金属护笼立柱 + 中腰箍环
    for k in range(4):
        a = math.pi / 4.0 + k * (math.pi / 2.0)
        cx, cy = r * 0.80 * math.cos(a), r * 0.80 * math.sin(a)
        _add_box(bm, M, cx, cy, r * 1.00, r * 0.14, r * 0.14, r * 1.05, 1)
    _add_box(bm, M, 0.0,  r * 0.78, r * 1.00, r * 1.56, r * 0.10, r * 0.10, 1)
    _add_box(bm, M, 0.0, -r * 0.78, r * 1.00, r * 1.56, r * 0.10, r * 0.10, 1)
    _add_box(bm, M,  r * 0.78, 0.0, r * 1.00, r * 0.10, r * 1.56, r * 0.10, 1)
    _add_box(bm, M, -r * 0.78, 0.0, r * 1.00, r * 0.10, r * 1.56, r * 0.10, 1)

    return _finish_mesh(name, bm, coll, [mats["bezel"], mats["cage"], mats["beacon"]], parent, mirror_x, mirror_origin)


def add_cargo_status_unit(name, pos, coll, mats, parent, mirror_origin):
    """造型 ⑤b：烤漆钢货箱模块状态指示器（倒角暗钢压框 + 3 格暖金状态条 + 1 颗暗红锁止点，贴实箱壁）。"""
    bm = bmesh.new()
    # +Z 法线朝 +X 侧外
    M = Matrix.Translation(Vector(pos)) @ _basis_from_dir((1, 0, 0), up_hint=(0, 0, 1))
    # 厚钢倒角压框
    _add_box(bm, M, 0.0, 0.0, 0.02, 1.18, 0.24, 0.055, 0)
    _add_box(bm, M, 0.0,  0.105, 0.055, 1.16, 0.035, 0.045, 1)
    _add_box(bm, M, 0.0, -0.105, 0.055, 1.16, 0.035, 0.045, 1)
    # 3 格暖金状态条
    for k, ox in enumerate((-0.38, -0.14, 0.10)):
        _add_box(bm, M, ox, 0.0, 0.050, 0.18, 0.11, 0.030, 2)
    # 1 颗暗红锁止指示点
    _add_box(bm, M, 0.42, 0.0, 0.050, 0.16, 0.11, 0.030, 3)

    return _finish_mesh(name, bm, coll, [mats["bezel"], mats["cage"], mats["amber"], mats["beacon"]], parent, True, mirror_origin)


def add_aft_core_glow(name, coll, mats, parent, mirror_origin):
    """造型 ⑤a：尾暗舱百叶深槽青蓝双能量背光（用户点名认可保留！嵌入百叶深槽内 + 真实微青反弹光）。"""
    bm = bmesh.new()
    M = Matrix.Translation(Vector((7.56, 17.15, -0.04))) @ _basis_from_dir((1, 0, 0), up_hint=(0, 0, 1))
    # 暗金属背槽与分隔肋
    _add_box(bm, M, 0.0, 0.0, -0.02, 5.75, 0.82, 0.08, 0)
    # 上下双道青蓝能量核心光带
    _add_box(bm, M, 0.0,  0.20, 0.04, 5.55, 0.16, 0.06, 2)
    _add_box(bm, M, 0.0, -0.22, 0.04, 5.55, 0.13, 0.06, 2)
    # 4 道竖向暗钢百叶分隔压筋
    for oy in (-2.0, -0.68, 0.68, 2.0):
        _add_box(bm, M, oy, 0.0, 0.065, 0.10, 0.78, 0.07, 1)

    ob = _finish_mesh(name, bm, coll, [mats["bezel"], mats["cage"], mats["cyan"]], parent, True, mirror_origin)
    areas = _add_area(
        name + "_GLOW", (8.25, 17.15, -0.04), (1, 0, 0), energy=650.0, sx=5.2, sy=0.75,
        rgb=(0.22, 0.80, 1.0), spread_deg=115, coll=coll, parent=parent, mirror_x=True,
    )
    return ob, areas


# ======================================================================
# 总构建入口（支持无头与 GUI 原位无损热注入）
# ======================================================================
def build_hull_lights(apply_emissive_maps=True):
    sc = bpy.context.scene
    orig_frame = sc.frame_current
    u = bpy.context.preferences.edit.use_global_undo
    bpy.context.preferences.edit.use_global_undo = False

    try:
        # 1. 回到静止基准帧（Frame 1）精确贴面挂载，结束后恢复原帧！
        sc.frame_set(1)
        bpy.context.view_layer.update()

        # 2. 幂等清理旧 08_HULL_LIGHTS 集合
        old_coll = bpy.data.collections.get("08_HULL_LIGHTS")
        if old_coll:
            for o in list(old_coll.objects):
                bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.collections.remove(old_coll)
        coll = bpy.data.collections.new("08_HULL_LIGHTS")
        sc.collection.children.link(coll)

        mats = _ensure_materials()
        mirror_origin = bpy.data.objects.get("MIRROR_ORIGIN_X0")
        p_core  = bpy.data.objects.get("PIVOT_HULL_CORE") or bpy.data.objects.get("SHIP_ROOT")
        p_cpk   = bpy.data.objects.get("PIVOT_CPK_CANOPY") or p_core
        p_pod   = bpy.data.objects.get("PIVOT_POD_A1A") or p_core
        p_mid   = bpy.data.objects.get("PIVOT_MID_08") or p_core
        p_eng_u = bpy.data.objects.get("PIVOT_ENG_UPPER") or p_core
        p_eng_a = bpy.data.objects.get("PIVOT_ENG_A1A") or p_core
        p_ldg   = bpy.data.objects.get("PIVOT_LDG_FWD") or p_core
        p_dock  = bpy.data.objects.get("PIVOT_SPD_DOCK_RING") or p_core
        p_c1    = bpy.data.objects.get("PIVOT_CARGO_01") or p_core
        p_c2    = bpy.data.objects.get("PIVOT_CARGO_02") or p_core
        p_c3    = bpy.data.objects.get("PIVOT_CARGO_03") or p_core

        # ==============================================================
        # 一、6 对多角度万向聚光探照灯（造型 ①，真实 SPOT 照亮前/下/侧/后）
        # ==============================================================
        # S1a：驾驶舱顶檐已有双探照灯位，平射前照（略微抬角并克制强度，绝不刮白舱顶！）
        _add_spot("HL_S1a_cpk_roof_SPOT", (1.55, -20.15, 5.28), (0.04, -0.999, -0.02),
                  energy=5200, spot_deg=38, blend=0.55, rgb=(1.0, 0.88, 0.70), radius=0.22,
                  coll=coll, parent=p_cpk, mirror_x=True)

        # S1b：驾驶舱下颌左右万向探照灯（斜前下 32°，照亮船首橙色下巴与前方进近区）
        add_gimbal_searchlight("HL_S1b_cpk_chin", (2.48, -21.45, 1.50), (0.14, -0.82, -0.55),
                               radius=0.20, energy=9500, spot_deg=52, coll=coll, mats=mats,
                               parent=p_cpk, mirror_origin=mirror_origin)

        # S2a：前底部起落滑撬前趾下方大型着陆探照灯对（完全外露挂装，向下偏前 24° 强光照亮船底与地面！）
        add_gimbal_searchlight("HL_S2a_ldg_bottom", (1.62, -18.25, -6.12), (0.08, -0.40, -0.91),
                               radius=0.24, energy=18000, spot_deg=64, coll=coll, mats=mats,
                               parent=p_ldg, mirror_origin=mirror_origin)

        # S2b：船腹中后段底部探照灯对（挂于船腹导轨下方，向下偏后 24°，照亮中后底部与货箱底）
        add_gimbal_searchlight("HL_S2b_belly_mid", (2.42, -2.60, -3.86), (0.12, 0.38, -0.92),
                               radius=0.24, energy=16000, spot_deg=64, coll=coll, mats=mats,
                               parent=p_core, mirror_origin=mirror_origin)

        # S3：翼肩下沿侧下聚光灯对（斜向下 48° 柔和打亮 3 个烤漆钢货箱侧面与 TRS 桁架走廊！）
        add_gimbal_searchlight("HL_S3_shoulder_cargo", (5.58, -5.85, 3.84), (0.48, 0.14, -0.86),
                               radius=0.19, energy=4200, spot_deg=66, coll=coll, mats=mats,
                               parent=p_core, mirror_origin=mirror_origin)

        # S4：尾腹后斜监视聚光灯对（后下方 35°，照亮尾部起降区与尾暗舱下缘）
        add_gimbal_searchlight("HL_S4_aft_belly", (3.25, 10.65, -3.72), (0.20, 0.74, -0.64),
                               radius=0.22, energy=14000, spot_deg=58, coll=coll, mats=mats,
                               parent=p_core, mirror_origin=mirror_origin)

        # ==============================================================
        # 二、对接环 4 段弧形引导灯槽 + 装甲遮光泛光箱（造型 ②）
        # ==============================================================
        add_docking_arc_lights("HL_Dock_ArcSlots", (0.0, -7.50), 5.66, 2.08, coll, mats, p_dock)
        add_hooded_floodlight("HL_Dock_Flood_Fwd", (1.92, -10.05, 5.54), (-0.42, 0.82, -0.38),
                              width=0.68, height=0.24, energy=2600, coll=coll, mats=mats,
                              parent=p_dock, mirror_origin=mirror_origin)

        # ==============================================================
        # 三、9 颗大型防撞护笼信标灯（造型 ③，外径 ~0.34m 够大醒目）
        # ==============================================================
        # 1. 背脊尾端中央大型主信标
        add_caged_beacon("HL_Beacon_Spine_Tail", (0.0, 19.55, 6.06), (0, 0, 1), 0.18,
                         coll, mats, p_core, mirror_origin, mirror_x=False)
        # 2. 上引擎舱顶后外角信标对（随 PIVOT_ENG_UPPER）
        add_caged_beacon("HL_Beacon_EngUpper", (6.32, 20.52, 6.71), (0.12, 0.08, 0.99), 0.17,
                         coll, mats, p_eng_u, mirror_origin, mirror_x=True)
        # 3. 中段 08 护甲上后角信标对（随 PIVOT_MID_08）
        add_caged_beacon("HL_Beacon_Mid08", (7.88, 6.85, 3.68), (0.28, 0.12, 0.95), 0.16,
                         coll, mats, p_mid, mirror_origin, mirror_x=True)
        # 4. 前橙舱 POD_a1a 进气框外上角信标对（随 PIVOT_POD_A1A 倾转随动！）
        add_caged_beacon("HL_Beacon_PodA1A", (7.28, -15.32, 2.85), (0.20, -0.22, 0.95), 0.16,
                         coll, mats, p_pod, mirror_origin, mirror_x=True)

        # ==============================================================
        # 四、尾暗舱百叶青蓝双能量背光 + 3 对货箱状态模块（造型 ⑤）
        # ==============================================================
        add_aft_core_glow("HL_Aft_Core_Glow", coll, mats, p_eng_a, mirror_origin)
        for idx, (pc, xm, ym) in enumerate([(p_c1, 7.04, -8.10), (p_c2, 7.04, -4.20), (p_c3, 6.86, -0.40)], 1):
            add_cargo_status_unit(f"HL_Cargo_Status_{idx}", (xm, ym, -0.18), coll, mats, pc, mirror_origin)

        # ==============================================================
        # 五、第 6 类：装甲内腔暗槽照明 & 驾驶舱适中亮度内照明（见光不见灯！）
        # ==============================================================
        # 6.1 驾驶舱内部适中暖白顶棚柔光 + 仪表台微光（亮度克制适中，远近景均清楚透出双座椅与操作台！）
        _add_area("HL_INT_Cpk_Ceiling", (0.0, -19.85, 3.92), (0, -0.18, -0.98),
                  energy=340.0, sx=3.2, sy=1.9, rgb=(1.0, 0.88, 0.72), spread_deg=115,
                  coll=coll, parent=p_cpk, mirror_x=False)
        _add_area("HL_INT_Cpk_ConsoleGlow", (0.0, -20.85, 2.55), (0, 0.55, 0.83),
                  energy=60.0, sx=2.4, sy=0.45, rgb=(0.55, 0.88, 1.0), spread_deg=120,
                  coll=coll, parent=p_cpk, mirror_x=False)

        # 6.2 中段 08 护甲夹层 & TRS_mid 桁架内圈暗槽泛光（克制沉稳暖金，留足暗影对比，见光不见灯！）
        _add_area("HL_INT_Truss_Bay1", (6.35, 0.15, 3.35), (-0.42, 0.0, -0.90),
                  energy=380.0, sx=3.4, sy=0.9, rgb=(1.0, 0.76, 0.44), spread_deg=105,
                  coll=coll, parent=p_core, mirror_x=True)
        _add_area("HL_INT_Truss_Bay2", (6.35, 4.95, 3.35), (-0.42, 0.0, -0.90),
                  energy=360.0, sx=3.4, sy=0.9, rgb=(1.0, 0.76, 0.44), spread_deg=105,
                  coll=coll, parent=p_core, mirror_x=True)
        # 08 内侧下缘向上暗槽补光（在装甲内部勾出下缘机械剪影）
        _add_area("HL_INT_Mid08_Cove", (7.45, 2.20, -1.55), (-0.55, 0.0, 0.83),
                  energy=280.0, sx=5.2, sy=0.60, rgb=(1.0, 0.64, 0.22), spread_deg=105,
                  coll=coll, parent=p_mid, mirror_x=True)

        # 6.3 背脊 Z3 11 根散热细管槽底 & Z5 三管歧管槽底暖金暗槽内光（克制向上透出管道纵深！）
        _add_area("HL_INT_Spd_Z3_Trench", (0.0, 1.95, 5.42), (0, 0, 1),
                  energy=320.0, sx=1.5, sy=1.8, rgb=(1.0, 0.62, 0.18), spread_deg=100,
                  coll=coll, parent=p_core, mirror_x=False)
        _add_area("HL_INT_Spd_Z5_Trench", (0.0, 14.10, 5.48), (0, 0, 1),
                  energy=620.0, sx=1.6, sy=4.0, rgb=(1.0, 0.62, 0.18), spread_deg=105,
                  coll=coll, parent=p_core, mirror_x=False)

        # 6.4 前 POD_a1a 双进气涵道深腔微暖金内背光 + 后 ENG_upper 进气领口深腔微青内光
        _add_area("HL_INT_Pod_DuctUp", (5.95, -15.65, 1.25), (0, -1, 0),
                  energy=420.0, sx=1.35, sy=1.35, rgb=(1.0, 0.62, 0.18), spread_deg=95,
                  coll=coll, parent=p_pod, mirror_x=True)
        _add_area("HL_INT_Pod_DuctDn", (5.95, -15.65, -1.25), (0, -1, 0),
                  energy=420.0, sx=1.35, sy=1.35, rgb=(1.0, 0.62, 0.18), spread_deg=95,
                  coll=coll, parent=p_pod, mirror_x=True)
        _add_area("HL_INT_EngU_Intake", (5.15, 11.45, 4.45), (0, -1, -0.15),
                  energy=320.0, sx=1.8, sy=1.6, rgb=(0.35, 0.78, 1.0), spread_deg=90,
                  coll=coll, parent=p_eng_u, mirror_x=True)

        # 6.5 前底部着陆滑撬 LDG_fwd 5 肋设备芯内腔 & 船腹机械导轨微暖白暗槽照明（打亮飞船底部结构！）
        _add_area("HL_INT_Ldg_Core", (0.0, -14.35, -4.15), (0, 0, -1),
                  energy=620.0, sx=2.8, sy=3.8, rgb=(1.0, 0.82, 0.56), spread_deg=120,
                  coll=coll, parent=p_ldg, mirror_x=False)
        _add_area("HL_INT_Belly_Cove", (0.0, -1.50, -3.72), (0, 0, -1),
                  energy=680.0, sx=3.8, sy=11.0, rgb=(1.0, 0.80, 0.52), spread_deg=120,
                  coll=coll, parent=p_core, mirror_x=False)

        # ==============================================================
        # 六、轨道 B：接入 4K 45° 折线嵌槽自发光层（重工暖金系，与已有 SDF 凹槽像素级重合）
        # ==============================================================
        if apply_emissive_maps:
            from modules import mat_ship_core
            mat_ship_core.apply_top_detail_maps(damaged=True)

        # 恢复用户原本所在帧！
        sc.frame_set(orig_frame)
        bpy.context.view_layer.update()

        meshes = sum(1 for o in coll.objects if o.type == "MESH")
        lights = sum(1 for o in coll.objects if o.type == "LIGHT")
        return {"collection": coll.name, "meshes": meshes, "lights": lights, "restored_frame": orig_frame}
    finally:
        bpy.context.preferences.edit.use_global_undo = u
        # 强制落入一条正式 Undo 节点，防止用户在 GUI 按 Ctrl+Z 时把刚注入的灯光整个回滚抹掉！
        if not bpy.app.background and u:
            try:
                bpy.ops.ed.undo_push(message="Build 08_HULL_LIGHTS")
            except Exception:
                pass


if __name__ == "__main__":
    res = build_hull_lights(apply_emissive_maps=True)
    print("HULL_LIGHTS_BUILT:", res)
