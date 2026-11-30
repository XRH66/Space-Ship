# -*- coding: utf-8 -*-
"""modules/mat_B0_mid08.py —— 08 模块混合材质构建器（m6 立体科幻装甲标杆）

升级要点（相对 m4）：
- 为 M_Orange 接入连接颈同款高精度 4K SDF 45° 梯形倒角立体装甲浮雕双图（mid08_armor_relief.png + mid08_armor_relief_col.png）：
  * R 通道强立体高度图（Bump strength=0.95, dist=0.042）呈现深切倒角缝隙、嵌入式盖板、加强压筋与深凹微管线检修槽；
  * G 通道沟槽自遮蔽 AO 深度压暗沟底与管间阴影；
  * B 通道倒角外棱 Curvature 驱动细微冷钢高光磨损（提金属、降粗糙）；
  * 槽底微管线与沉头快拆锁扣自动切入高金属低粗糙度冷钢质感。
- 严格几何冻结：零网格/UV改动，6 张 4K 贴图自动 pack() 进 .blend。
"""
import os
import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX_DIR = os.path.join(ROOT, "build", "textures")
DECAL_PNG = os.path.join(TEX_DIR, "mid08_tech_decal.png")
WEAR_PNG = os.path.join(TEX_DIR, "mid08_wear_grime.png")
NECK_COL_PNG = os.path.join(TEX_DIR, "mid08_neck_conduit.png")
NECK_H_PNG = os.path.join(TEX_DIR, "mid08_neck_height.png")
ARMOR_REL_PNG = os.path.join(TEX_DIR, "mid08_armor_relief.png")
ARMOR_REL_COL_PNG = os.path.join(TEX_DIR, "mid08_armor_relief_col.png")

Y_MIN, Y_MAX = -4.25, 10.21
Z_MIN, Z_MAX = -3.38, 4.24

MAT_SPEC = {
    "M_Orange": {
        "col": (0.375, 0.084, 0.023),
        "warm": (0.430, 0.104, 0.030),
        "warm_mix": 0.38,
        "piece_amp": 0.07,
        "fade_scale": 0.42, "fade_lo": 0.93, "fade_hi": 1.06,
        "micro_scale": 14.0, "micro_lo": 0.95, "micro_hi": 1.04,
        "ao_dist": 0.28, "ao_k": 0.72, "ao_mul": 0.26,
        "edge_dist": 0.042, "edge_lo": 0.96, "edge_hi": 0.56,
        "chip_scale": 6.0, "chip_cap": 0.72,
        "metal_col": (0.34, 0.36, 0.40),
        "grime_mul": 0.32, "grime_k": 0.92,
        "scratch_k": 0.48,
        "metallic": 0.10, "metallic_chip": 0.92,
        "rough_lo": 0.24, "rough_hi": 0.54,
        "coat": 0.18, "coat_rough": 0.22,
        "oilcan_scale": 0.95, "oilcan_str": 0.045, "oilcan_dist": 0.004,
        "relief_bump_str": 0.95, "relief_bump_dist": 0.042,
        "bump_grain_scale": 34.0, "bump_grain_str": 0.18, "bump_grain_dist": 0.0009,
        "bump_slot_str": 0.40, "bump_slot_dist": 0.004,
        "bump_scratch_str": 0.22, "bump_scratch_dist": 0.0009,
    },
    "M_Gunmetal": {
        "col": (0.076, 0.080, 0.090),
        "warm": (0.102, 0.100, 0.096),
        "warm_mix": 0.32,
        "piece_amp": 0.09,
        "brush_vec": (8.0, 0.55, 8.0), "brush_scale": 5.0,
        "ao_dist": 0.18, "ao_k": 0.72, "ao_mul": 0.28,
        "edge_dist": 0.024, "edge_lo": 0.97, "edge_hi": 0.56, "edge_cap": 0.65, "edge_gain": 2.0,
        "metallic": 0.88,
        "rough_lo": 0.22, "rough_hi": 0.54, "edge_sub": 0.14,
        "bump_str": 0.20, "bump_dist": 0.0010,
        "neck_bump_str": 0.95, "neck_bump_dist": 0.048,
    },
    "M_LabelGrey": {
        "col": (0.40, 0.42, 0.46),
        "piece_amp": 0.06,
        "brush_scale": 14.0,
        "ao_dist": 0.10, "ao_k": 0.58, "ao_mul": 0.45,
        "edge_dist": 0.016, "edge_cap": 0.35, "edge_gain": 1.42,
        "metallic": 0.94,
        "rough_lo": 0.16, "rough_hi": 0.42, "edge_sub": 0.06,
        "bump_str": 0.14, "bump_dist": 0.0007,
        "neck_bump_str": 0.75, "neck_bump_dist": 0.022,
    },
    "M_White": {
        "col": (0.74, 0.72, 0.67),
        "fade_lo": 0.95, "fade_hi": 1.03,
        "ao_dist": 0.14, "ao_k": 0.42, "ao_mul": 0.62,
        "edge_dist": 0.014, "edge_cap": 0.26,
        "under_col": (0.46, 0.40, 0.36),
        "metallic": 0.0,
        "rough_lo": 0.42, "rough_hi": 0.64,
        "bump_str": 0.14, "bump_dist": 0.0006,
    },
    "M_Black": {
        "col": (0.010, 0.010, 0.012),
        "metallic": 0.0,
        "rough_lo": 0.78, "rough_hi": 0.94,
        "spec": 0.10,
        "bump_str": 0.10, "bump_dist": 0.0005,
    },
    "M_RedLamp": {
        "col": (0.55, 0.02, 0.012),
        "metallic": 0.0, "rough": 0.20, "coat": 0.50,
        "emit": (1.0, 0.05, 0.02), "emit_strength": 4.0,
    },
}


# ------------------------------------------------------------------ 节点辅助
def _new(nt, bl_idname, loc=(0, 0), **props):
    n = nt.nodes.new(bl_idname)
    n.location = loc
    for k, v in props.items():
        setattr(n, k, v)
    return n


def _in(nt, sock, v):
    if isinstance(v, bpy.types.NodeSocket):
        nt.links.new(v, sock)
    elif isinstance(v, (tuple, list)):
        if len(sock.default_value) == 4 and len(v) == 3:
            v = (v[0], v[1], v[2], 1.0)
        sock.default_value = v
    else:
        sock.default_value = float(v)


def _math(nt, op, a, b=None, clamp=False):
    n = _new(nt, "ShaderNodeMath", operation=op, use_clamp=clamp)
    _in(nt, n.inputs[0], a)
    if b is not None:
        _in(nt, n.inputs[1], b)
    return n.outputs[0]


def _mix_col(nt, fac, a, b):
    n = _new(nt, "ShaderNodeMix", data_type="RGBA", clamp_factor=True)
    _in(nt, n.inputs[0], fac)
    _in(nt, n.inputs[6], a)
    _in(nt, n.inputs[7], b)
    return n.outputs[2]


def _mix_f(nt, fac, a, b):
    n = _new(nt, "ShaderNodeMix", data_type="FLOAT", clamp_factor=True)
    _in(nt, n.inputs[0], fac)
    _in(nt, n.inputs[2], a)
    _in(nt, n.inputs[3], b)
    return n.outputs[0]


def _mr(nt, val, f0, f1, t0=0.0, t1=1.0, smooth=True):
    n = _new(nt, "ShaderNodeMapRange", clamp=True)
    if smooth:
        n.interpolation_type = "SMOOTHSTEP"
    _in(nt, n.inputs["Value"], val)
    n.inputs["From Min"].default_value = f0
    n.inputs["From Max"].default_value = f1
    n.inputs["To Min"].default_value = t0
    n.inputs["To Max"].default_value = t1
    return n.outputs["Result"]


def _cscale(nt, col, s):
    n = _new(nt, "ShaderNodeVectorMath", operation="SCALE")
    _in(nt, n.inputs[0], col)
    _in(nt, n.inputs["Scale"], s)
    return n.outputs[0]


def _noise(nt, vec, scale, detail=5.0, rough=0.6):
    n = _new(nt, "ShaderNodeTexNoise")
    _in(nt, n.inputs["Vector"], vec)
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    return n.outputs["Fac"]


def _ao(nt, dist, inside=False):
    n = _new(nt, "ShaderNodeAmbientOcclusion", samples=8, inside=inside)
    n.inputs["Distance"].default_value = dist
    return n.outputs["AO"]


def _bump(nt, h, strength, dist, normal_in=None):
    n = _new(nt, "ShaderNodeBump")
    _in(nt, n.inputs["Height"], h)
    n.inputs["Strength"].default_value = strength
    n.inputs["Distance"].default_value = dist
    if normal_in is not None:
        _in(nt, n.inputs["Normal"], normal_in)
    return n.outputs["Normal"]


def _load_packed_image(path, colorspace):
    name = os.path.basename(path)
    img = bpy.data.images.get(name)
    if img is not None:
        bpy.data.images.remove(img)
    img = bpy.data.images.load(path, check_existing=False)
    img.name = name
    img.colorspace_settings.name = colorspace
    try:
        img.pack()
    except Exception:
        pass
    return img


def _side_uv_and_mask(nt, co):
    sep = _new(nt, "ShaderNodeSeparateXYZ")
    _in(nt, sep.inputs[0], co)
    u = _mr(nt, sep.outputs["Y"], Y_MIN, Y_MAX, 0.0, 1.0, smooth=False)
    v = _mr(nt, sep.outputs["Z"], Z_MIN, Z_MAX, 0.0, 1.0, smooth=False)
    uv = _new(nt, "ShaderNodeCombineXYZ")
    _in(nt, uv.inputs["X"], u)
    _in(nt, uv.inputs["Y"], v)
    uv.inputs["Z"].default_value = 0.0

    # D042/D049: Object-Space Normal + 镜像符号修正（右舷 +X 取 +nx，左舷镜像 -X 取 -nx），
    # 保证单件 +X 与整船左右双舷镜像后 4K 装甲浮雕/颈部管线/战损全部正向显影且随枢轴旋转锁死。
    tc_n = _new(nt, "ShaderNodeTexCoord")
    nsep = _new(nt, "ShaderNodeSeparateXYZ")
    _in(nt, nsep.inputs[0], tc_n.outputs["Normal"])
    x_sign = _math(nt, "SIGN", sep.outputs["X"])
    nx_out = _math(nt, "MULTIPLY", x_sign, nsep.outputs["X"])
    out_mask = _mr(nt, nx_out, 0.25, 0.50, 0.0, 1.0, smooth=True)
    return uv.outputs["Vector"], out_mask, tc_n, sep, nsep


def _tex_image(nt, img, uv):
    n = _new(nt, "ShaderNodeTexImage")
    n.image = img
    n.extension = "CLIP"
    _in(nt, n.inputs["Vector"], uv)
    return n


def _init_mat(name, preview):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (preview[0], preview[1], preview[2], 1.0)
    nt = m.node_tree
    nt.nodes.clear()
    out = _new(nt, "ShaderNodeOutputMaterial", (600, 0))
    bs = _new(nt, "ShaderNodeBsdfPrincipled", (250, 0))
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])
    return m, nt, bs


# ------------------------------------------------------------------ 6 个材质
def build_orange(img_decal, img_wear, img_rel, img_rel_col):
    S = MAT_SPEC["M_Orange"]
    m, nt, bs = _init_mat("M_Orange", S["col"])
    co = _new(nt, "ShaderNodeTexCoord").outputs["Object"]
    rnd = _new(nt, "ShaderNodeObjectInfo").outputs["Random"]
    uv, out_mask, geo, csep, nsep = _side_uv_and_mask(nt, co)

    # 1. 底色 + 逐板色差
    base = _mix_col(nt, _math(nt, "MULTIPLY", rnd, S["warm_mix"]), S["col"], S["warm"])
    r2 = _math(nt, "FRACT", _math(nt, "MULTIPLY", rnd, 7.13))
    col = _cscale(nt, base, _mr(nt, r2, 0.0, 1.0, 1.0 - S["piece_amp"], 1.0 + S["piece_amp"], smooth=False))

    # 2. 按结构朝向/用途/走势分化
    nz = nsep.outputs["Z"]
    up_slope = _mr(nt, nz, 0.30, 0.65, 0.0, 1.0)
    lo_slope = _mr(nt, nz, -0.30, -0.65, 0.0, 1.0)
    lead_edge = _mr(nt, csep.outputs["Y"], -3.45, -4.15, 0.0, 1.0)
    col = _cscale(nt, col, _mix_f(nt, up_slope, 1.0, 1.05))
    col = _cscale(nt, col, _mix_f(nt, lo_slope, 1.0, 0.88))
    col = _mix_col(nt, _math(nt, "MULTIPLY", lead_edge, 0.14), col, (0.42, 0.24, 0.16))

    n_fade = _mr(nt, _noise(nt, co, S["fade_scale"], 4.0, 0.55), 0.32, 0.68, S["fade_lo"], S["fade_hi"])
    n_mic = _mr(nt, _noise(nt, co, S["micro_scale"], 5.0, 0.60), 0.32, 0.68, S["micro_lo"], S["micro_hi"])
    col = _cscale(nt, col, _math(nt, "MULTIPLY", n_fade, n_mic))

    # 3. 4K 强立体装甲科幻浮雕（45°倒角深缝、嵌入式盖板、加强压筋、深凹微管线检修槽！）
    t_rel = _tex_image(nt, img_rel, uv)
    rsep = _new(nt, "ShaderNodeSeparateColor")
    _in(nt, rsep.inputs["Color"], t_rel.outputs["Color"])
    rel_h = _mix_f(nt, out_mask, 0.5, rsep.outputs["Red"])
    rel_ao = _mix_f(nt, out_mask, 1.0, rsep.outputs["Green"])
    rel_curv = _math(nt, "MULTIPLY", rsep.outputs["Blue"], out_mask, clamp=True)

    t_rcol = _tex_image(nt, img_rel_col, uv)
    bay_metal_m = _math(nt, "MULTIPLY", t_rcol.outputs["Alpha"], out_mask, clamp=True)

    # 槽底微管线与沉头锁扣切入冷金属色，其余同色装甲仅乘沟槽深阴影 AO
    col = _mix_col(nt, bay_metal_m, col, t_rcol.outputs["Color"])
    col = _cscale(nt, col, rel_ao)

    # 4. 4K 几何对齐科幻微标、螺栓垫片/扭矩线、第三色航空点缀
    t_dec = _tex_image(nt, img_decal, uv)
    dec_a = _math(nt, "MULTIPLY", t_dec.outputs["Alpha"], out_mask, clamp=True)
    col = _mix_col(nt, dec_a, col, t_dec.outputs["Color"])

    # 5. 4K 定向油渍+尾流熏痕(R) + 渐细划痕(G) + 螺栓沉孔(B)
    t_wear = _tex_image(nt, img_wear, uv)
    wsep = _new(nt, "ShaderNodeSeparateColor")
    _in(nt, wsep.inputs["Color"], t_wear.outputs["Color"])
    grime = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", wsep.outputs["Red"], out_mask), S["grime_k"], clamp=True)
    scratch = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", wsep.outputs["Green"], out_mask), S["scratch_k"], clamp=True)
    slot_h = _mix_f(nt, out_mask, 0.5, wsep.outputs["Blue"])
    col = _mix_col(nt, grime, col, _cscale(nt, col, S["grime_mul"]))

    # 6. 强 AO 缝脏
    ao_out = _ao(nt, S["ao_dist"], inside=False)
    dirt = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, ao_out), S["ao_k"], clamp=True)
    col = _mix_col(nt, dirt, col, _cscale(nt, col, S["ao_mul"]))

    # 7. 几何凸棱露底冷钢 + 45°倒角科幻缝外棱 Curvature 磨亮 + 划痕露底金属
    ao_in = _ao(nt, S["edge_dist"], inside=True)
    edge = _mr(nt, ao_in, S["edge_lo"], S["edge_hi"], 0.0, 1.0)
    chip_n = _mr(nt, _noise(nt, co, S["chip_scale"], 7.0, 0.68), 0.42, 0.66, 0.0, 1.0)
    chip = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", edge, chip_n), S["chip_cap"], clamp=True)
    curv_wear = _math(nt, "MULTIPLY", rel_curv, _mr(nt, _noise(nt, co, 9.0, 5.0, 0.65), 0.35, 0.68, 0.15, 0.52), clamp=True)
    metal_mask = _math(nt, "MAXIMUM", _math(nt, "MAXIMUM", chip, scratch, clamp=True), curv_wear, clamp=True)
    col = _mix_col(nt, metal_mask, col, S["metal_col"])

    # 8. 金属度（槽底微管线与锁扣直接 0.86 冷钢！）/ 粗糙度 / 清漆
    met = _mix_f(nt, metal_mask, S["metallic"], S["metallic_chip"])
    met = _mix_f(nt, bay_metal_m, met, 0.86)
    r_macro = _mr(nt, _noise(nt, co, 1.1, 4.0, 0.55), 0.30, 0.70, S["rough_lo"], S["rough_hi"])
    r_med = _mr(nt, _noise(nt, co, 4.2, 5.0, 0.60), 0.32, 0.68, -0.07, 0.07)
    r_val = _math(nt, "ADD", r_macro, r_med, clamp=True)
    r_val = _math(nt, "ADD", r_val, _math(nt, "MULTIPLY", up_slope, 0.05), clamp=True)
    r_val = _math(nt, "ADD", r_val, _math(nt, "MULTIPLY", lo_slope, 0.09), clamp=True)
    r_val = _math(nt, "ADD", r_val, _math(nt, "MULTIPLY", lead_edge, 0.12), clamp=True)
    r_val = _math(nt, "ADD", r_val, _math(nt, "MULTIPLY", grime, 0.22), clamp=True)
    r_val = _math(nt, "ADD", r_val, _math(nt, "MULTIPLY", dirt, 0.16), clamp=True)
    r_val = _math(nt, "ADD", r_val, _math(nt, "MULTIPLY", dec_a, 0.08), clamp=True)
    r_val = _mix_f(nt, metal_mask, r_val, 0.22)
    r_val = _mix_f(nt, bay_metal_m, r_val, 0.30)
    coat_w = _math(nt, "MULTIPLY", S["coat"], _math(nt, "SUBTRACT", 1.0, _math(nt, "MAXIMUM", metal_mask, bay_metal_m, clamp=True), clamp=True), clamp=True)

    # 9. 五级串联 Bump：蒙皮微张力 -> 强立体45°倒角装甲科幻浮雕 -> 螺栓沉孔 -> 锐利划痕 -> 细腻烤漆橘皮
    n0 = _bump(nt, _noise(nt, co, S["oilcan_scale"], 2.0, 0.45), S["oilcan_str"], S["oilcan_dist"])
    n_rel = _bump(nt, rel_h, S["relief_bump_str"], S["relief_bump_dist"], n0)
    n1 = _bump(nt, slot_h, S["bump_slot_str"], S["bump_slot_dist"], n_rel)
    n2 = _bump(nt, _math(nt, "SUBTRACT", 1.0, scratch), S["bump_scratch_str"], S["bump_scratch_dist"], n1)
    n3 = _bump(nt, _noise(nt, co, S["bump_grain_scale"], 5.0, 0.58), S["bump_grain_str"], S["bump_grain_dist"], n2)

    _in(nt, bs.inputs["Base Color"], col)
    _in(nt, bs.inputs["Metallic"], met)
    _in(nt, bs.inputs["Roughness"], r_val)
    _in(nt, bs.inputs["Coat Weight"], coat_w)
    _in(nt, bs.inputs["Coat Roughness"], S["coat_rough"])
    _in(nt, bs.inputs["Normal"], n3)
    return m


def build_gunmetal(img_neck_col, img_neck_h):
    S = MAT_SPEC["M_Gunmetal"]
    m, nt, bs = _init_mat("M_Gunmetal", S["col"])
    co = _new(nt, "ShaderNodeTexCoord").outputs["Object"]
    rnd = _new(nt, "ShaderNodeObjectInfo").outputs["Random"]
    uv, out_mask, geo, csep, nsep = _side_uv_and_mask(nt, co)

    base = _mix_col(nt, _math(nt, "MULTIPLY", rnd, S["warm_mix"]), S["col"], S["warm"])
    heat = _mr(nt, _noise(nt, co, 0.85, 3.0, 0.5), 0.32, 0.68, 0.0, 1.0)
    base = _mix_col(nt, _math(nt, "MULTIPLY", heat, 0.18), base, (0.068, 0.078, 0.105))
    r2 = _math(nt, "FRACT", _math(nt, "MULTIPLY", rnd, 5.71))
    col = _cscale(nt, base, _mr(nt, r2, 0.0, 1.0, 1.0 - S["piece_amp"], 1.0 + S["piece_amp"], smooth=False))

    vm = _new(nt, "ShaderNodeVectorMath", operation="MULTIPLY")
    _in(nt, vm.inputs[0], co)
    vm.inputs[1].default_value = S["brush_vec"]
    br = _mr(nt, _noise(nt, vm.outputs[0], S["brush_scale"], 6.0, 0.62), 0.32, 0.68, 0.86, 1.14)
    col = _cscale(nt, col, br)
    oil = _mr(nt, _noise(nt, co, 2.6, 5.0, 0.58), 0.32, 0.68, 0.0, 1.0)
    col = _mix_col(nt, _math(nt, "MULTIPLY", oil, 0.22), col, _cscale(nt, col, 0.55))

    t_nc = _tex_image(nt, img_neck_col, uv)
    t_nh = _tex_image(nt, img_neck_h, uv)
    nh_sep = _new(nt, "ShaderNodeSeparateColor")
    _in(nt, nh_sep.inputs["Color"], t_nh.outputs["Color"])
    neck_m = _math(nt, "MULTIPLY", t_nc.outputs["Alpha"], out_mask, clamp=True)
    pipe_col = _cscale(nt, t_nc.outputs["Color"], nh_sep.outputs["Green"])
    col = _mix_col(nt, neck_m, col, pipe_col)

    dirt = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, _ao(nt, S["ao_dist"], False)), S["ao_k"], clamp=True)
    col = _mix_col(nt, dirt, col, _cscale(nt, col, S["ao_mul"]))
    edge = _mr(nt, _ao(nt, S["edge_dist"], True), S["edge_lo"], S["edge_hi"], 0.0, 1.0)
    em = _math(nt, "MULTIPLY", edge, S["edge_cap"], clamp=True)
    col = _mix_col(nt, em, col, _cscale(nt, col, S["edge_gain"]))

    pipe_rough = nh_sep.outputs["Blue"]
    r_base = _mr(nt, oil, 0.0, 1.0, S["rough_lo"], S["rough_hi"])
    r_val = _mix_f(nt, neck_m, r_base, pipe_rough)
    r_val = _math(nt, "SUBTRACT", r_val, _math(nt, "MULTIPLY", edge, S["edge_sub"]), clamp=True)
    r_val = _math(nt, "MAXIMUM", r_val, 0.16)
    pipe_met = _mr(nt, pipe_rough, 0.56, 0.26, 0.25, 0.92)
    met = _mix_f(nt, neck_m, S["metallic"], pipe_met)

    n_br = _bump(nt, br, S["bump_str"], S["bump_dist"])
    pipe_h = _mix_f(nt, neck_m, 0.5, nh_sep.outputs["Red"])
    n_final = _bump(nt, pipe_h, S["neck_bump_str"], S["neck_bump_dist"], n_br)

    _in(nt, bs.inputs["Base Color"], col)
    _in(nt, bs.inputs["Metallic"], met)
    _in(nt, bs.inputs["Roughness"], r_val)
    _in(nt, bs.inputs["Normal"], n_final)
    return m


def build_labelgrey(img_decal, img_neck_col, img_neck_h):
    S = MAT_SPEC["M_LabelGrey"]
    m, nt, bs = _init_mat("M_LabelGrey", S["col"])
    co = _new(nt, "ShaderNodeTexCoord").outputs["Object"]
    rnd = _new(nt, "ShaderNodeObjectInfo").outputs["Random"]
    uv, out_mask, geo, csep, nsep = _side_uv_and_mask(nt, co)

    col = _cscale(nt, S["col"], _mr(nt, rnd, 0.0, 1.0, 1.0 - S["piece_amp"], 1.0 + S["piece_amp"], smooth=False))
    br = _mr(nt, _noise(nt, co, S["brush_scale"], 5.0, 0.60), 0.32, 0.68, 0.85, 1.12)
    col = _cscale(nt, col, br)

    t_nc = _tex_image(nt, img_neck_col, uv)
    t_nh = _tex_image(nt, img_neck_h, uv)
    nh_sep = _new(nt, "ShaderNodeSeparateColor")
    _in(nt, nh_sep.inputs["Color"], t_nh.outputs["Color"])
    neck_m = _math(nt, "MULTIPLY", t_nc.outputs["Alpha"], out_mask, clamp=True)
    col = _mix_col(nt, neck_m, col, _cscale(nt, t_nc.outputs["Color"], nh_sep.outputs["Green"]))

    t_dec = _tex_image(nt, img_decal, uv)
    dec_a = _math(nt, "MULTIPLY", t_dec.outputs["Alpha"], out_mask, clamp=True)
    col = _mix_col(nt, dec_a, col, t_dec.outputs["Color"])

    dirt = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, _ao(nt, S["ao_dist"], False)), S["ao_k"], clamp=True)
    col = _mix_col(nt, dirt, col, _cscale(nt, col, S["ao_mul"]))
    edge = _mr(nt, _ao(nt, S["edge_dist"], True), 0.96, 0.58, 0.0, 1.0)
    col = _mix_col(nt, _math(nt, "MULTIPLY", edge, S["edge_cap"], clamp=True), col, _cscale(nt, col, S["edge_gain"]))

    r_base = _mr(nt, br, 0.85, 1.12, S["rough_lo"], S["rough_hi"])
    r_val = _mix_f(nt, neck_m, r_base, nh_sep.outputs["Blue"])
    r_val = _math(nt, "SUBTRACT", r_val, _math(nt, "MULTIPLY", edge, S["edge_sub"]), clamp=True)
    n1 = _bump(nt, br, S["bump_str"], S["bump_dist"])
    n2 = _bump(nt, _mix_f(nt, neck_m, 0.5, nh_sep.outputs["Red"]), S["neck_bump_str"], S["neck_bump_dist"], n1)

    _in(nt, bs.inputs["Base Color"], col)
    _in(nt, bs.inputs["Metallic"], _mix_f(nt, dec_a, S["metallic"], 0.15))
    _in(nt, bs.inputs["Roughness"], r_val)
    _in(nt, bs.inputs["Normal"], n2)
    return m


def build_white(img_wear):
    S = MAT_SPEC["M_White"]
    m, nt, bs = _init_mat("M_White", S["col"])
    co = _new(nt, "ShaderNodeTexCoord").outputs["Object"]
    uv, out_mask, geo, csep, nsep = _side_uv_and_mask(nt, co)

    fade = _mr(nt, _noise(nt, co, 1.8, 4.0, 0.55), 0.32, 0.68, S["fade_lo"], S["fade_hi"])
    col = _cscale(nt, S["col"], fade)
    dirt = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, _ao(nt, S["ao_dist"], False)), S["ao_k"], clamp=True)
    col = _mix_col(nt, dirt, col, _cscale(nt, col, S["ao_mul"]))

    ao_in = _mr(nt, _ao(nt, S["edge_dist"], True), 0.96, 0.56, 0.0, 1.0)
    pt = _mr(nt, _new(nt, "ShaderNodeNewGeometry").outputs["Pointiness"], 0.535, 0.585, 0.0, 1.0)
    cn = _mr(nt, _noise(nt, co, 16.0, 5.0, 0.62), 0.48, 0.70, 0.0, 1.0)
    chip = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", ao_in, pt), cn), S["edge_cap"], clamp=True)

    t_wear = _tex_image(nt, img_wear, uv)
    wsep = _new(nt, "ShaderNodeSeparateColor")
    _in(nt, wsep.inputs["Color"], t_wear.outputs["Color"])
    sc = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", wsep.outputs["Green"], out_mask), 0.42, clamp=True)
    wear_m = _math(nt, "MAXIMUM", chip, sc, clamp=True)
    col = _mix_col(nt, wear_m, col, S["under_col"])

    r_val = _mr(nt, _noise(nt, co, 6.0, 4.0, 0.55), 0.32, 0.68, S["rough_lo"], S["rough_hi"])
    grain = _noise(nt, co, 38.0, 4.0, 0.55)
    nrm = _bump(nt, _math(nt, "SUBTRACT", grain, _math(nt, "MULTIPLY", sc, 0.6)), S["bump_str"], S["bump_dist"])

    _in(nt, bs.inputs["Base Color"], col)
    _in(nt, bs.inputs["Metallic"], S["metallic"])
    _in(nt, bs.inputs["Roughness"], r_val)
    _in(nt, bs.inputs["Normal"], nrm)
    return m


def build_black():
    S = MAT_SPEC["M_Black"]
    m, nt, bs = _init_mat("M_Black", S["col"])
    co = _new(nt, "ShaderNodeTexCoord").outputs["Object"]
    n_m = _mr(nt, _noise(nt, co, 6.0, 4.0, 0.55), 0.32, 0.68, 0.0, 1.0)
    r_val = _mr(nt, n_m, 0.0, 1.0, S["rough_lo"], S["rough_hi"])
    nrm = _bump(nt, _noise(nt, co, 36.0, 4.0, 0.55), S["bump_str"], S["bump_dist"])
    _in(nt, bs.inputs["Base Color"], S["col"])
    _in(nt, bs.inputs["Metallic"], S["metallic"])
    _in(nt, bs.inputs["Roughness"], r_val)
    if "Specular IOR Level" in bs.inputs:
        bs.inputs["Specular IOR Level"].default_value = S["spec"]
    _in(nt, bs.inputs["Normal"], nrm)
    return m


def build_redlamp():
    S = MAT_SPEC["M_RedLamp"]
    m, nt, bs = _init_mat("M_RedLamp", S["col"])
    _in(nt, bs.inputs["Base Color"], S["col"])
    _in(nt, bs.inputs["Metallic"], S["metallic"])
    _in(nt, bs.inputs["Roughness"], S["rough"])
    _in(nt, bs.inputs["Coat Weight"], S["coat"])
    _in(nt, bs.inputs["Emission Color"], S["emit"])
    _in(nt, bs.inputs["Emission Strength"], S["emit_strength"])
    return m


def apply_materials():
    for p in (DECAL_PNG, WEAR_PNG, NECK_COL_PNG, NECK_H_PNG, ARMOR_REL_PNG, ARMOR_REL_COL_PNG):
        if not os.path.exists(p):
            raise FileNotFoundError(f"缺少 4K 贴图，请先运行 tools/gen_mid08_maps.py: {p}")
    img_decal = _load_packed_image(DECAL_PNG, "sRGB")
    img_wear = _load_packed_image(WEAR_PNG, "Non-Color")
    img_neck_col = _load_packed_image(NECK_COL_PNG, "sRGB")
    img_neck_h = _load_packed_image(NECK_H_PNG, "Non-Color")
    img_rel = _load_packed_image(ARMOR_REL_PNG, "Non-Color")
    img_rel_col = _load_packed_image(ARMOR_REL_COL_PNG, "sRGB")
    mats = [
        build_orange(img_decal, img_wear, img_rel, img_rel_col),
        build_gunmetal(img_neck_col, img_neck_h),
        build_labelgrey(img_decal, img_neck_col, img_neck_h),
        build_white(img_wear),
        build_black(),
        build_redlamp(),
    ]
    return {m.name: {"nodes": len(m.node_tree.nodes), "links": len(m.node_tree.links)} for m in mats}
