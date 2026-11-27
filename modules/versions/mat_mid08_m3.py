# -*- coding: utf-8 -*-
"""modules/mat_B0_mid08.py —— 08 模块混合材质构建器（m3 标杆）

架构：纯原生 ShaderNode 物理底材 + Python(Pillow) 按 spec.py 坐标生成的 4K 几何对齐科幻贴图。
- 严格几何冻结：不动顶点/面/修改器/UV/材质槽；贴图通过 Object 坐标 (Y, Z) 线性归一化侧视投影
  + Normal.x > 0.35 朝外遮罩防侧面拉丝；贴图自动 pack() 进 .blend 防 GUI 打开丢图。
- 零 Brick 砖墙、零发霉大云团；薄板 (M_White) 用 AO inside x Pointiness 避开穿透误判。
"""
import os
import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX_DIR = os.path.join(ROOT, "build", "textures")
DECAL_PNG = os.path.join(TEX_DIR, "mid08_tech_decal.png")
WEAR_PNG = os.path.join(TEX_DIR, "mid08_wear_grime.png")

# 与 tools/gen_mid08_maps.py 严格一致的侧视 Y/Z 归一化范围
Y_MIN, Y_MAX = -4.25, 10.21
Z_MIN, Z_MAX = -3.38, 4.24

MAT_SPEC = {
    "M_Orange": {
        "col": (0.375, 0.084, 0.023),
        "warm": (0.430, 0.104, 0.030),
        "warm_mix": 0.38,
        "piece_amp": 0.07,
        "fade_scale": 0.42, "fade_lo": 0.93, "fade_hi": 1.06,      # 克制褪色，绝不发霉
        "micro_scale": 14.0, "micro_lo": 0.95, "micro_hi": 1.04,
        "ao_dist": 0.28, "ao_k": 0.72, "ao_mul": 0.26,
        "edge_dist": 0.042, "edge_lo": 0.96, "edge_hi": 0.56,
        "chip_scale": 6.0, "chip_cap": 0.72,
        "metal_col": (0.34, 0.36, 0.40),
        "grime_mul": 0.32, "grime_k": 0.90,
        "scratch_k": 0.48,
        "metallic": 0.10, "metallic_chip": 0.92,
        "rough_lo": 0.28, "rough_hi": 0.54,
        "coat": 0.18, "coat_rough": 0.22,
        "bump_grain_scale": 34.0, "bump_grain_str": 0.18, "bump_grain_dist": 0.0009,
        "bump_slot_str": 0.42, "bump_slot_dist": 0.0045,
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
    """把 Object (Y, Z) 归一化为侧视 [0,1]x[0,1]，并输出朝外遮罩 (Normal.x > 0.35)。"""
    sep = _new(nt, "ShaderNodeSeparateXYZ")
    _in(nt, sep.inputs[0], co)
    u = _mr(nt, sep.outputs["Y"], Y_MIN, Y_MAX, 0.0, 1.0, smooth=False)
    v = _mr(nt, sep.outputs["Z"], Z_MIN, Z_MAX, 0.0, 1.0, smooth=False)
    uv = _new(nt, "ShaderNodeCombineXYZ")
    _in(nt, uv.inputs["X"], u)
    _in(nt, uv.inputs["Y"], v)
    uv.inputs["Z"].default_value = 0.0

    geo = _new(nt, "ShaderNodeNewGeometry")
    nsep = _new(nt, "ShaderNodeSeparateXYZ")
    _in(nt, nsep.inputs[0], geo.outputs["Normal"])
    # 朝 +X 外侧立面与上下斜面（42°斜面 Normal.x ≈ 0.74）均完全通过，端面/内壁为 0
    out_mask = _mr(nt, nsep.outputs["X"], 0.25, 0.50, 0.0, 1.0, smooth=True)
    return uv.outputs["Vector"], out_mask, geo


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
def build_orange(img_decal, img_wear):
    S = MAT_SPEC["M_Orange"]
    m, nt, bs = _init_mat("M_Orange", S["col"])
    co = _new(nt, "ShaderNodeTexCoord").outputs["Object"]
    rnd = _new(nt, "ShaderNodeObjectInfo").outputs["Random"]
    uv, out_mask, geo = _side_uv_and_mask(nt, co)

    # 1. 底色 + 逐板色差
    base = _mix_col(nt, _math(nt, "MULTIPLY", rnd, S["warm_mix"]), S["col"], S["warm"])
    r2 = _math(nt, "FRACT", _math(nt, "MULTIPLY", rnd, 7.13))
    col = _cscale(nt, base, _mr(nt, r2, 0.0, 1.0, 1.0 - S["piece_amp"], 1.0 + S["piece_amp"], smooth=False))

    # 2. 按结构朝向/用途/走势分化（朝上肩斜面受光微褪、朝下腹部护带更深暗厚重、迎流前缘微磨蚀）
    nsep = _new(nt, "ShaderNodeSeparateXYZ")
    _in(nt, nsep.inputs[0], geo.outputs["Normal"])
    nz = nsep.outputs["Z"]
    up_slope = _mr(nt, nz, 0.30, 0.65, 0.0, 1.0)           # 上肩斜面
    lo_slope = _mr(nt, nz, -0.30, -0.65, 0.0, 1.0)         # 下护带斜面（近船腹/维护区）
    col = _cscale(nt, col, _mix_f(nt, up_slope, 1.0, 1.05))
    col = _cscale(nt, col, _mix_f(nt, lo_slope, 1.0, 0.88))
    # 克制大尺度褪色 + 细腻烤漆微变化（绝不发霉）
    n_fade = _mr(nt, _noise(nt, co, S["fade_scale"], 4.0, 0.55), 0.32, 0.68, S["fade_lo"], S["fade_hi"])
    n_mic = _mr(nt, _noise(nt, co, S["micro_scale"], 5.0, 0.60), 0.32, 0.68, S["micro_lo"], S["micro_hi"])
    col = _cscale(nt, col, _math(nt, "MULTIPLY", n_fade, n_mic))

    # 3. 4K 几何对齐科幻微标与角标层（仅朝外表面生效）
    t_dec = _tex_image(nt, img_decal, uv)
    dec_a = _math(nt, "MULTIPLY", t_dec.outputs["Alpha"], out_mask, clamp=True)
    col = _mix_col(nt, dec_a, col, t_dec.outputs["Color"])

    # 4. 4K 定向油渍(R) + 锐利金属刮痕(G) + 工艺细刻槽(B)
    t_wear = _tex_image(nt, img_wear, uv)
    wsep = _new(nt, "ShaderNodeSeparateColor")
    _in(nt, wsep.inputs["Color"], t_wear.outputs["Color"])
    grime = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", wsep.outputs["Red"], out_mask), S["grime_k"], clamp=True)
    scratch = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", wsep.outputs["Green"], out_mask), S["scratch_k"], clamp=True)
    slot_h = _mix_f(nt, out_mask, 0.5, wsep.outputs["Blue"])

    # 定向油渍压暗
    col = _mix_col(nt, grime, col, _cscale(nt, col, S["grime_mul"]))

    # 5. 强 AO 缝脏
    ao_out = _ao(nt, S["ao_dist"], inside=False)
    dirt = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, ao_out), S["ao_k"], clamp=True)
    col = _mix_col(nt, dirt, col, _cscale(nt, col, S["ao_mul"]))

    # 6. 锐利凸棱露底冷钢 + 锐利刮痕露底金属
    ao_in = _ao(nt, S["edge_dist"], inside=True)
    edge = _mr(nt, ao_in, S["edge_lo"], S["edge_hi"], 0.0, 1.0)
    chip_n = _mr(nt, _noise(nt, co, S["chip_scale"], 7.0, 0.68), 0.42, 0.66, 0.0, 1.0)
    chip = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", edge, chip_n), S["chip_cap"], clamp=True)
    metal_mask = _math(nt, "MAXIMUM", chip, scratch, clamp=True)
    col = _mix_col(nt, metal_mask, col, S["metal_col"])

    # 7. 金属度 / 宽跨度粗糙度 / 清漆
    met = _mix_f(nt, metal_mask, S["metallic"], S["metallic_chip"])
    r_base = _mr(nt, _noise(nt, co, 3.5, 5.0, 0.60), 0.32, 0.68, S["rough_lo"], S["rough_hi"])
    r_val = _math(nt, "ADD", r_base, _math(nt, "MULTIPLY", up_slope, 0.05), clamp=True)
    r_val = _math(nt, "ADD", r_val, _math(nt, "MULTIPLY", lo_slope, 0.09), clamp=True)
    r_val = _math(nt, "ADD", r_val, _math(nt, "MULTIPLY", grime, 0.22), clamp=True)
    r_val = _math(nt, "ADD", r_val, _math(nt, "MULTIPLY", dirt, 0.16), clamp=True)
    r_val = _math(nt, "ADD", r_val, _math(nt, "MULTIPLY", dec_a, 0.08), clamp=True)
    r_val = _mix_f(nt, metal_mask, r_val, 0.22)
    coat_w = _math(nt, "MULTIPLY", S["coat"], _math(nt, "SUBTRACT", 1.0, metal_mask, clamp=True), clamp=True)

    # 8. 三级 Bump：工艺细刻槽 -> 锐利划痕 -> 细腻烤漆橘皮
    n1 = _bump(nt, slot_h, S["bump_slot_str"], S["bump_slot_dist"])
    n2 = _bump(nt, _math(nt, "SUBTRACT", 1.0, scratch), S["bump_scratch_str"], S["bump_scratch_dist"], n1)
    grain = _noise(nt, co, S["bump_grain_scale"], 5.0, 0.58)
    n3 = _bump(nt, grain, S["bump_grain_str"], S["bump_grain_dist"], n2)

    _in(nt, bs.inputs["Base Color"], col)
    _in(nt, bs.inputs["Metallic"], met)
    _in(nt, bs.inputs["Roughness"], r_val)
    _in(nt, bs.inputs["Coat Weight"], coat_w)
    _in(nt, bs.inputs["Coat Roughness"], S["coat_rough"])
    _in(nt, bs.inputs["Normal"], n3)
    return m


def build_gunmetal():
    S = MAT_SPEC["M_Gunmetal"]
    m, nt, bs = _init_mat("M_Gunmetal", S["col"])
    co = _new(nt, "ShaderNodeTexCoord").outputs["Object"]
    rnd = _new(nt, "ShaderNodeObjectInfo").outputs["Random"]

    # 底色 + 逐件偏移（无砖缝！）
    base = _mix_col(nt, _math(nt, "MULTIPLY", rnd, S["warm_mix"]), S["col"], S["warm"])
    r2 = _math(nt, "FRACT", _math(nt, "MULTIPLY", rnd, 5.71))
    col = _cscale(nt, base, _mr(nt, r2, 0.0, 1.0, 1.0 - S["piece_amp"], 1.0 + S["piece_amp"], smooth=False))

    # 沿 Y 细腻拉丝 + 中尺度油污斑
    vm = _new(nt, "ShaderNodeVectorMath", operation="MULTIPLY")
    _in(nt, vm.inputs[0], co)
    vm.inputs[1].default_value = S["brush_vec"]
    br = _mr(nt, _noise(nt, vm.outputs[0], S["brush_scale"], 6.0, 0.62), 0.32, 0.68, 0.86, 1.14)
    col = _cscale(nt, col, br)
    oil = _mr(nt, _noise(nt, co, 2.6, 5.0, 0.58), 0.32, 0.68, 0.0, 1.0)
    col = _mix_col(nt, _math(nt, "MULTIPLY", oil, 0.22), col, _cscale(nt, col, 0.55))

    # AO 缝脏 + 锐利棱边冷钢高光
    dirt = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, _ao(nt, S["ao_dist"], False)), S["ao_k"], clamp=True)
    col = _mix_col(nt, dirt, col, _cscale(nt, col, S["ao_mul"]))
    edge = _mr(nt, _ao(nt, S["edge_dist"], True), S["edge_lo"], S["edge_hi"], 0.0, 1.0)
    em = _math(nt, "MULTIPLY", edge, S["edge_cap"], clamp=True)
    col = _mix_col(nt, em, col, _cscale(nt, col, S["edge_gain"]))

    r_val = _mr(nt, oil, 0.0, 1.0, S["rough_lo"], S["rough_hi"])
    r_val = _math(nt, "SUBTRACT", r_val, _math(nt, "MULTIPLY", edge, S["edge_sub"]), clamp=True)
    r_val = _math(nt, "MAXIMUM", r_val, 0.18)
    nrm = _bump(nt, br, S["bump_str"], S["bump_dist"])

    _in(nt, bs.inputs["Base Color"], col)
    _in(nt, bs.inputs["Metallic"], S["metallic"])
    _in(nt, bs.inputs["Roughness"], r_val)
    _in(nt, bs.inputs["Normal"], nrm)
    return m


def build_labelgrey():
    S = MAT_SPEC["M_LabelGrey"]
    m, nt, bs = _init_mat("M_LabelGrey", S["col"])
    co = _new(nt, "ShaderNodeTexCoord").outputs["Object"]
    rnd = _new(nt, "ShaderNodeObjectInfo").outputs["Random"]

    col = _cscale(nt, S["col"], _mr(nt, rnd, 0.0, 1.0, 1.0 - S["piece_amp"], 1.0 + S["piece_amp"], smooth=False))
    br = _mr(nt, _noise(nt, co, S["brush_scale"], 5.0, 0.60), 0.32, 0.68, 0.85, 1.12)
    col = _cscale(nt, col, br)
    dirt = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, _ao(nt, S["ao_dist"], False)), S["ao_k"], clamp=True)
    col = _mix_col(nt, dirt, col, _cscale(nt, col, S["ao_mul"]))
    edge = _mr(nt, _ao(nt, S["edge_dist"], True), 0.96, 0.58, 0.0, 1.0)
    col = _mix_col(nt, _math(nt, "MULTIPLY", edge, S["edge_cap"], clamp=True), col, _cscale(nt, col, S["edge_gain"]))

    r_val = _mr(nt, br, 0.85, 1.12, S["rough_lo"], S["rough_hi"])
    r_val = _math(nt, "SUBTRACT", r_val, _math(nt, "MULTIPLY", edge, S["edge_sub"]), clamp=True)
    nrm = _bump(nt, br, S["bump_str"], S["bump_dist"])

    _in(nt, bs.inputs["Base Color"], col)
    _in(nt, bs.inputs["Metallic"], S["metallic"])
    _in(nt, bs.inputs["Roughness"], r_val)
    _in(nt, bs.inputs["Normal"], nrm)
    return m


def build_white(img_wear):
    """工业喷涂白：薄板棱损用 AO inside x Pointiness 防止整面发霉，叠加同一张 4K 锐利刮痕。"""
    S = MAT_SPEC["M_White"]
    m, nt, bs = _init_mat("M_White", S["col"])
    co = _new(nt, "ShaderNodeTexCoord").outputs["Object"]
    uv, out_mask, geo = _side_uv_and_mask(nt, co)

    fade = _mr(nt, _noise(nt, co, 1.8, 4.0, 0.55), 0.32, 0.68, S["fade_lo"], S["fade_hi"])
    col = _cscale(nt, S["col"], fade)
    dirt = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, _ao(nt, S["ao_dist"], False)), S["ao_k"], clamp=True)
    col = _mix_col(nt, dirt, col, _cscale(nt, col, S["ao_mul"]))

    # 薄板安全棱损：收紧 Pointiness 阈值避免平面内部三角边误判出斑点
    ao_in = _mr(nt, _ao(nt, S["edge_dist"], True), 0.96, 0.56, 0.0, 1.0)
    pt = _mr(nt, geo.outputs["Pointiness"], 0.535, 0.585, 0.0, 1.0)
    cn = _mr(nt, _noise(nt, co, 16.0, 5.0, 0.62), 0.48, 0.70, 0.0, 1.0)
    chip = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", ao_in, pt), cn), S["edge_cap"], clamp=True)

    # 共享 4K 锐利刮痕穿过白字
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
    if not (os.path.exists(DECAL_PNG) and os.path.exists(WEAR_PNG)):
        raise FileNotFoundError(f"缺少 4K 贴图，请先运行 tools/gen_mid08_maps.py: {DECAL_PNG}, {WEAR_PNG}")
    img_decal = _load_packed_image(DECAL_PNG, "sRGB")
    img_wear = _load_packed_image(WEAR_PNG, "Non-Color")
    mats = [
        build_orange(img_decal, img_wear),
        build_gunmetal(),
        build_labelgrey(),
        build_white(img_wear),
        build_black(),
        build_redlamp(),
    ]
    return {m.name: {"nodes": len(m.node_tree.nodes), "links": len(m.node_tree.links)} for m in mats}
