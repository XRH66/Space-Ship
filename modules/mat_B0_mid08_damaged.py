# -*- coding: utf-8 -*-
"""modules/mat_B0_mid08_damaged.py —— 08 模块战损标杆变体（基于 m4 无侵入叠加）

复用标准服役版 modules/mat_B0_mid08.py 的全部材质底材，在其 Principled BSDF 输入前
叠加 4K 多层物理战损贴图（mid08_damage_col.png + mid08_damage_data.png），并提供总控
参数 DAMAGE_AMOUNT (0.0..1.0)，严格保持几何冻结与 6 个材质 ID 不变。
"""
import os
import sys
import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD_DIR = os.path.join(ROOT, "modules")
if MOD_DIR not in sys.path:
    sys.path.insert(0, MOD_DIR)
import mat_B0_mid08 as BASE

TEX_DIR = os.path.join(ROOT, "build", "textures")
DMG_COL_PNG = os.path.join(TEX_DIR, "mid08_damage_col.png")
DMG_DATA_PNG = os.path.join(TEX_DIR, "mid08_damage_data.png")

DAMAGE_AMOUNT = 1.0


def _current_source(sock):
    if sock.is_linked:
        return sock.links[0].from_socket
    dv = sock.default_value
    if hasattr(dv, "__len__"):
        return tuple(dv)
    return float(dv)


def _inject_damage(mat, img_col, img_data, strength=1.0, bump_strength=0.92, bump_dist=0.028):
    """无侵入式在 mat 的 Principled BSDF 前插入战损叠加层（带朝外遮罩防拉丝）。"""
    nt = mat.node_tree
    bs = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bs is None:
        return

    co = BASE._new(nt, "ShaderNodeTexCoord").outputs["Object"]
    uv, out_mask, _geo, _csep, _nsep = BASE._side_uv_and_mask(nt, co)

    t_col = BASE._tex_image(nt, img_col, uv)
    t_dat = BASE._tex_image(nt, img_data, uv)
    dsep = BASE._new(nt, "ShaderNodeSeparateColor")
    BASE._in(nt, dsep.inputs["Color"], t_dat.outputs["Color"])

    # 战损总遮罩 = Damage Alpha * out_mask * DAMAGE_AMOUNT * strength
    amt = BASE._math(nt, "MULTIPLY", t_col.outputs["Alpha"], out_mask, clamp=True)
    amt = BASE._math(nt, "MULTIPLY", amt, DAMAGE_AMOUNT * strength, clamp=True)

    # 1. Base Color
    orig_col = _current_source(bs.inputs["Base Color"])
    new_col = BASE._mix_col(nt, amt, orig_col, t_col.outputs["Color"])
    BASE._in(nt, bs.inputs["Base Color"], new_col)

    # 2. Metallic
    orig_met = _current_source(bs.inputs["Metallic"])
    new_met = BASE._mix_f(nt, amt, orig_met, dsep.outputs["Green"])
    BASE._in(nt, bs.inputs["Metallic"], new_met)

    # 3. Roughness（湿亮油膜 0.09 / 裸钢 0.22 / 炭黑焦糊 0.90）
    orig_rou = _current_source(bs.inputs["Roughness"])
    new_rou = BASE._mix_f(nt, amt, orig_rou, dsep.outputs["Blue"])
    BASE._in(nt, bs.inputs["Roughness"], new_rou)

    # 4. Coat Weight（战损处压掉清漆，但极湿油膜 <0.14 给一点清漆湿亮！）
    if "Coat Weight" in bs.inputs:
        orig_coat = _current_source(bs.inputs["Coat Weight"])
        wet_oil = BASE._mr(nt, dsep.outputs["Blue"], 0.16, 0.08, 0.0, 0.65)
        new_coat = BASE._mix_f(nt, amt, orig_coat, wet_oil)
        BASE._in(nt, bs.inputs["Coat Weight"], new_coat)

    # 5. Bump（叠加在原 Normal 之后：熔槽/弹坑下凹、翻边/粗焊道隆起）
    orig_nrm = bs.inputs["Normal"].links[0].from_socket if bs.inputs["Normal"].is_linked else None
    dmg_h = BASE._mix_f(nt, out_mask, 0.5, dsep.outputs["Red"])
    new_nrm = BASE._bump(nt, dmg_h, bump_strength * DAMAGE_AMOUNT, bump_dist, orig_nrm)
    BASE._in(nt, bs.inputs["Normal"], new_nrm)


def apply_materials():
    # 先跑标准服役版 m4 全部材质（自动加载并 pack 4 张基础贴图）
    stats = BASE.apply_materials()
    for p in (DMG_COL_PNG, DMG_DATA_PNG):
        if not os.path.exists(p):
            raise FileNotFoundError(f"缺少战损贴图，请先运行 tools/gen_mid08_damage_maps.py: {p}")
    img_col = BASE._load_packed_image(DMG_COL_PNG, "sRGB")
    img_data = BASE._load_packed_image(DMG_DATA_PNG, "Non-Color")

    # 只注入受击/渗漏相关的 3 个材质
    _inject_damage(bpy.data.materials["M_Orange"], img_col, img_data, strength=1.0, bump_strength=0.95, bump_dist=0.032)
    _inject_damage(bpy.data.materials["M_White"], img_col, img_data, strength=1.0, bump_strength=0.65, bump_dist=0.012)
    _inject_damage(bpy.data.materials["M_Gunmetal"], img_col, img_data, strength=0.95, bump_strength=0.45, bump_dist=0.010)

    return {
        name: {"nodes": len(bpy.data.materials[name].node_tree.nodes),
               "links": len(bpy.data.materials[name].node_tree.links)}
        for name in stats
    }
