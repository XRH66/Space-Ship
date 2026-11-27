# -*- coding: utf-8 -*-
"""B0 08 模块材质 m2 —— 强化三尺度噪波对比 + 科幻重工装甲纹路。

纯 bpy 原生 ShaderNode，自包含；坐标 Object 空间（= 世界米制，D028）。
尺度单位 1/m，颜色为线性 RGB。

m2 修订口径：
  * 所有 Noise.Fac 一律先 MapRange(0.32, 0.68 -> 0, 1, SMOOTHSTEP) 拉伸；
    严禁 0.0..1.0 的死区间 —— m1 的动态范围就是被这个压扁的。
  * 所有 ShaderNodeTexBrick 走 Y-Z 正交平面：Object 的 (Y, Z, 0)，D008。
    Fac = 缝掩膜（缝=1）；Color 的 R 通道 = 每块随机数 cell_rnd。
  * 细节按 70/20/10 留白，不铺满整面。
"""
import bpy
import math

VERSION = "mid08_m2"


def _tup(s, g):
    "底色 × 增益，返回 3 元组"
    return (s[0] * g, s[1] * g, s[2] * g)


MAT_SPEC = {
    "M_Orange": {
        "col": (0.375, 0.084, 0.023),
        "warm": (0.435, 0.108, 0.032),
        "warm_mix": 0.40,
        "piece": (0.92, 1.08),
        "brick": {"scale": 1.0, "w": 1.85, "h": 0.92, "offset": 0.38,
                  "offset_freq": 2, "mortar": 0.014, "smooth": 0.06},
        "cell": (0.82, 1.16),
        "seam_zone": {"scale": 0.38, "detail": 3.0, "rough": 0.55, "lo": 0.44, "hi": 0.54},
        "seam_dark": 0.28,
        "noise_l": {"scale": 0.45, "detail": 5.0, "rough": 0.60, "lo": 0.76, "hi": 1.10},
        "noise_m": {"scale": 2.6, "detail": 7.0, "rough": 0.65, "lo": 0.84, "hi": 1.12},
        "dark_tint": (0.255, 0.046, 0.010),
        "streak": {"vec": (12.0, 0.55, 12.0), "scale": 1.0, "detail": 6.0, "rough": 0.65,
                   "lo": 0.62, "hi": 0.76, "k": 0.80, "bright": 0.30, "rough_sub": 0.233},
        "patch": {"lo": 0.88, "hi": 0.94, "dark": 0.68, "grey": (0.11, 0.055, 0.025),
                  "grey_mix": 0.12, "rough_add": 0.12},
        "dirt": {"dist": 0.30, "k": 0.66, "dark": 0.24},
        "chip": {"dist": 0.045, "from_lo": 0.985, "from_hi": 0.72,
                 "noise": {"scale": 9.0, "detail": 8.0, "rough": 0.72, "lo": 0.55, "hi": 0.78},
                 "cap": 0.45, "metal": (0.26, 0.22, 0.18)},
        "metallic": 0.10, "metallic_chip": 0.80,
        "rough": {"lo": 0.24, "hi": 0.70, "patch_add": 0.12, "dirt_add": 0.18,
                  "streak_sub": 0.14, "edge_sub": 0.06, "chip": 0.22, "min": 0.18, "max": 0.85},
        "coat": 0.18, "coat_rough": 0.24,
        "bump1": {"scale": 1.6, "detail": 3.0, "strength": 0.40, "dist": 0.006},
        "bump_mid": {"scale": 6.0, "detail": 4.0, "strength": 0.35, "dist": 0.004},
        "bump2": {"strength": 0.70, "dist": 0.004},
        "bump3": {"scale": 22.0, "detail": 6.0, "strength": 0.60, "dist": 0.0035},
    },
    "M_Gunmetal": {
        "col": (0.090, 0.094, 0.105),
        "warm": (0.118, 0.115, 0.110),
        "warm_mix": 0.35,
        "piece": (0.90, 1.10),
        "brick": {"scale": 1.0, "w": 0.52, "h": 0.26, "offset": 0.5,
                  "offset_freq": 1, "mortar": 0.007, "smooth": 0.05},
        "cell": (0.90, 1.10),
        "zone": {"scale": 0.60, "detail": 3.0, "rough": 0.55, "zlo": 0.42, "zhi": 0.58},
        "seam_dark": 0.40,
        "brush": {"vec": (6.0, 0.6, 6.0), "scale": 4.0, "detail": 6.0, "rough": 0.60,
                  "lo": 0.88, "hi": 1.14},
        "oil": {"scale": 2.8, "detail": 5.0, "rough": 0.55},
        "dirt": {"dist": 0.18, "k": 0.72, "dark": 0.32},
        "edge": {"dist": 0.030, "from_lo": 0.97, "from_hi": 0.58, "cap": 0.70, "gain": 2.6},
        "metallic": 0.88,
        "rough": {"lo": 0.20, "hi": 0.60, "edge": 0.16},
        "bump_seam": {"strength": 0.55, "dist": 0.005},
        "bump": {"strength": 0.35, "dist": 0.0020},
    },
    "M_LabelGrey": {
        "col": (0.40, 0.42, 0.46),
        "piece": (0.94, 1.06),
        "brush": {"vec": (6.0, 0.6, 6.0), "scale": 6.0, "detail": 5.0, "rough": 0.55,
                  "lo": 0.82, "hi": 1.12, "oxide_scale": 1.2},
        "dirt": {"dist": 0.16, "k": 0.60, "dark": 0.45},
        "edge": {"dist": 0.020, "from_lo": 0.96, "from_hi": 0.56, "cap": 0.45, "gain": 1.55},
        "metallic": 0.94,
        "rough": {"lo": 0.14, "hi": 0.40, "edge_sub": 0.06},
        "bump": {"strength": 0.22, "dist": 0.0010},
        "bump_lo": {"strength": 0.12, "dist": 0.0020},
    },
    "M_White": {
        "col": (0.72, 0.70, 0.65),
        "noise_l": {"scale": 1.5, "detail": 5.0, "rough": 0.55, "lo": 0.94, "hi": 1.03},
        "noise_m": {"scale": 6.0, "detail": 5.0, "rough": 0.55, "lo": 0.98, "hi": 1.01},
        "dirt": {"dist": 0.15, "k": 0.45, "dark": 0.85},
        "edge": {"dist": 0.025, "from_lo": 0.96, "from_hi": 0.58, "cap": 0.35,
                 "noise_scale": 12.0, "mix": (0.26, 0.14, 0.10)},
        "scratch": {"vec": (14.0, 0.5, 14.0), "scale": 1.0, "detail": 5.0,
                    "lo": 0.64, "hi": 0.78, "k": 0.08},
        "metallic": 0.0,
        "rough": {"lo": 0.42, "hi": 0.62},
        "bump": {"scale": 35.0, "detail": 4.0, "strength": 0.14, "dist": 0.0007},
    },
    "M_Black": {
        "col": (0.010, 0.010, 0.012),
        "noise": {"scale": 5.0, "detail": 4.0, "rough": 0.55},
        "metallic": 0.0,
        "rough": {"lo": 0.78, "hi": 0.95},
        "spec": 0.12,
        "bump": {"scale": 40.0, "detail": 4.0, "strength": 0.16, "dist": 0.0008},
    },
    "M_RedLamp": {
        "col": (0.55, 0.02, 0.012),
        "metallic": 0.0, "rough": 0.20, "coat": 0.50,
        "emit": (1.0, 0.05, 0.02), "emit_strength": 4.0,
    },
}


def _nt(mat):
    return mat.node_tree


def _new(nt, bl_idname, loc=(0, 0), **props):
    n = nt.nodes.new(bl_idname)
    n.location = loc
    for k, v in props.items():
        setattr(n, k, v)
    return n


def _set(node, key, val):
    if key in node.inputs:
        node.inputs[key].default_value = val
        return True
    return False


def _link(nt, a, a_out, b, b_in):
    nt.links.new(a.outputs[a_out], b.inputs[b_in])


def _math(nt, op, a=None, b=None, clamp=False, loc=(0, 0)):
    n = _new(nt, "ShaderNodeMath", loc)
    n.operation = op
    n.use_clamp = bool(clamp)
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = float(v)
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def _mix(nt, fac, a, b, loc=(0, 0)):
    "RGBA Mix：0=Factor, 6=A, 7=B, 输出 2"
    n = _new(nt, "ShaderNodeMix", loc, data_type="RGBA", clamp_factor=True)
    for sock_idx, v in ((0, fac), (6, a), (7, b)):
        if v is None:
            continue
        if isinstance(v, (tuple, list)):
            n.inputs[sock_idx].default_value = (v[0], v[1], v[2], 1.0)
        elif isinstance(v, (int, float)):
            n.inputs[sock_idx].default_value = float(v)
        else:
            nt.links.new(v, n.inputs[sock_idx])
    return n.outputs[2]


def _mixf(nt, fac, a, b, loc=(0, 0)):
    "标量 Mix：0=Factor, 2=A, 3=B, 输出 0"
    n = _new(nt, "ShaderNodeMix", loc, data_type="FLOAT", clamp_factor=True)
    for sock_idx, v in ((0, fac), (2, a), (3, b)):
        if isinstance(v, (int, float)):
            n.inputs[sock_idx].default_value = float(v)
        else:
            nt.links.new(v, n.inputs[sock_idx])
    return n.outputs[0]


def _mr(nt, src, fmin, fmax, tmin, tmax, interp="LINEAR", loc=(0, 0)):
    n = _new(nt, "ShaderNodeMapRange", loc, interpolation_type=interp, clamp=True)
    n.inputs["From Min"].default_value = fmin
    n.inputs["From Max"].default_value = fmax
    n.inputs["To Min"].default_value = tmin
    n.inputs["To Max"].default_value = tmax
    nt.links.new(src, n.inputs["Value"])
    return n.outputs[0]


def _noise(nt, vec, scale, detail, rough, loc=(0, 0)):
    n = _new(nt, "ShaderNodeTexNoise", loc)
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    if vec is not None:
        nt.links.new(vec, n.inputs["Vector"])
    return n.outputs["Fac"]


def _n01(nt, vec, p, loc=(0, 0)):
    "Noise.Fac 有效区间 (0.32..0.68) 拉伸到 0..1 —— m2 硬规则"
    f = _noise(nt, vec, p["scale"], p["detail"], p["rough"], loc)
    return _mr(nt, f, p.get("from_lo", 0.32), p.get("from_hi", 0.68),
               0.0, 1.0, "SMOOTHSTEP", (loc[0] + 180, loc[1]))


def _vmul(nt, vec, fac, loc=(0, 0)):
    "颜色/向量 × 标量（两边都可以是常量或 socket）"
    n = _new(nt, "ShaderNodeVectorMath", loc, operation="MULTIPLY")
    if isinstance(vec, (tuple, list)):
        n.inputs[0].default_value = (vec[0], vec[1], vec[2])
    else:
        nt.links.new(vec, n.inputs[0])
    if isinstance(fac, (int, float)):
        n.inputs[1].default_value = (float(fac), float(fac), float(fac))
    else:
        comb = _new(nt, "ShaderNodeCombineXYZ", (loc[0] - 180, loc[1] - 140))
        for i in range(3):
            nt.links.new(fac, comb.inputs[i])
        nt.links.new(comb.outputs[0], n.inputs[1])
    return n.outputs[0]


def _vscale(nt, vec, comps, loc=(0, 0)):
    "坐标 × 常量分量（做各向异性拉丝/流痕）"
    n = _new(nt, "ShaderNodeVectorMath", loc, operation="MULTIPLY")
    nt.links.new(vec, n.inputs[0])
    n.inputs[1].default_value = (comps[0], comps[1], comps[2])
    return n.outputs[0]


def _yz_plane(nt, co, loc=(0, 0)):
    "Object 坐标 -> (Y, Z, 0)：侧视 Y-Z 正交平面，D008"
    sep = _new(nt, "ShaderNodeSeparateXYZ", loc)
    nt.links.new(co, sep.inputs[0])
    comb = _new(nt, "ShaderNodeCombineXYZ", (loc[0] + 180, loc[1]))
    nt.links.new(sep.outputs["Y"], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])
    comb.inputs["Z"].default_value = 0.0
    return comb.outputs[0]


def _brick(nt, vec, p, loc=(0, 0)):
    "Y-Z 正交装甲分块：Fac=缝掩膜(缝=1)，Color.R=每块随机 cell_rnd"
    n = _new(nt, "ShaderNodeTexBrick", loc)
    n.offset = p.get("offset", 0.5)
    n.offset_frequency = int(p.get("offset_freq", 2))
    n.squash = 1.0
    n.squash_frequency = 2
    n.inputs["Scale"].default_value = p.get("scale", 1.0)
    n.inputs["Mortar Size"].default_value = p.get("mortar", 0.01)
    n.inputs["Mortar Smooth"].default_value = p.get("smooth", 0.1)
    n.inputs["Bias"].default_value = 0.0
    n.inputs["Brick Width"].default_value = p.get("w", 1.0)
    n.inputs["Row Height"].default_value = p.get("h", 0.5)
    n.inputs["Color1"].default_value = (0.0, 0.0, 0.0, 1.0)
    n.inputs["Color2"].default_value = (1.0, 1.0, 1.0, 1.0)
    n.inputs["Mortar"].default_value = (0.5, 0.5, 0.5, 1.0)
    nt.links.new(vec, n.inputs["Vector"])
    return {"color": n.outputs["Color"], "fac": n.outputs["Fac"]}


def _sep_r(nt, color, loc=(0, 0)):
    n = _new(nt, "ShaderNodeSeparateColor", loc)
    n.mode = "RGB"
    nt.links.new(color, n.inputs["Color"])
    return n.outputs["Red"]


def _pointy(nt, loc=(0, 0)):
    "几何曲率：平面 ≈ 0.5，凸棱 > 0.5 —— 用来把 AO 的整面误判压回真棱线"
    g = _new(nt, "ShaderNodeNewGeometry", loc)
    return g.outputs["Pointiness"]


def _edge_mask(nt, base, floor=0.30, loc=(0, 0)):
    "棱线遮罩：AO 边检测 × (floor + (1-floor) · Pointiness)，平面处只留 floor"
    pm = _mr(nt, _pointy(nt, (loc[0] - 200, loc[1] - 140)), 0.60, 0.70,
             0.0, 1.0, "SMOOTHSTEP", loc)
    gain = _math(nt, "ADD", floor, _math(nt, "MULTIPLY", pm, 1.0 - floor, False,
                                        (loc[0] + 180, loc[1] + 80)),
                 False, (loc[0] + 330, loc[1] + 80))
    return _math(nt, "MULTIPLY", base, gain, True, (loc[0] + 480, loc[1]))


def _ao(nt, dist, inside, loc=(0, 0)):
    n = _new(nt, "ShaderNodeAmbientOcclusion", loc, samples=8, inside=inside)
    n.inputs["Distance"].default_value = dist
    return n.outputs["AO"]


def _bump(nt, height, strength, dist, normal_in=None, loc=(0, 0)):
    n = _new(nt, "ShaderNodeBump", loc)
    n.inputs["Strength"].default_value = strength
    n.inputs["Distance"].default_value = dist
    nt.links.new(height, n.inputs["Height"])
    if normal_in is not None:
        nt.links.new(normal_in, n.inputs["Normal"])
    return n.outputs["Normal"]


def _principled(nt):
    return nt.nodes["Principled BSDF"]


def _objco(nt):
    tc = _new(nt, "ShaderNodeTexCoord", (-2000, 0))
    return tc.outputs["Object"]


def _rand(nt):
    oi = _new(nt, "ShaderNodeObjectInfo", (-2000, -300))
    return oi.outputs["Random"]


def _finish(nt, principled, nrm, loc=(400, -400)):
    out = nt.nodes["Material Output"]
    nt.links.new(principled.outputs["BSDF"], out.inputs["Surface"])
    if nrm is not None:
        nt.links.new(nrm, principled.inputs["Normal"])


# ------------------------------------------------------------------ M_Orange
def build_orange(nt):
    S = MAT_SPEC["M_Orange"]
    co = _objco(nt)
    rnd = _rand(nt)

    # 1) 底色 + 逐对象明度 ±8%
    col = _mix(nt, _math(nt, "MULTIPLY", rnd, S["warm_mix"], False, (-1900, 760)),
               S["col"], S["warm"], (-1750, 760))
    col = _vmul(nt, col, _mr(nt, rnd, 0.0, 1.0, S["piece"][0], S["piece"][1],
                             "LINEAR", (-1750, 900)), (-1600, 760))

    # 2) 科幻次级装甲分块（Y-Z 正交 Brick）+ 子板色差
    br = _brick(nt, _yz_plane(nt, co, (-1900, 520)), S["brick"], (-1700, 520))
    cell = _sep_r(nt, br["color"], (-1520, 600))
    col = _vmul(nt, col, _mr(nt, cell, 0.0, 1.0, S["cell"][0], S["cell"][1],
                             "LINEAR", (-1520, 720)), (-1380, 760))

    # 3) 三尺度漆面噪波 + 暗部偏深红棕（避免大面积明度下降发灰）
    nL = _n01(nt, co, S["noise_l"], (-1900, 260))
    nM = _n01(nt, co, S["noise_m"], (-1900, 120))
    dn = _mr(nt, nL, 0.0, 0.40, 1.0, 0.0, "SMOOTHSTEP", (-1750, 260))
    dn = _math(nt, "MULTIPLY", dn, 0.45, False, (-1600, 260))
    col = _mix(nt, dn, col, S["dark_tint"], (-1440, 820))
    col = _vmul(nt, col, _mr(nt, nL, 0.0, 1.0, S["noise_l"]["lo"], S["noise_l"]["hi"],
                             "LINEAR", (-1520, 260)), (-1200, 760))
    col = _vmul(nt, col, _mr(nt, nM, 0.0, 1.0, S["noise_m"]["lo"], S["noise_m"]["hi"],
                             "LINEAR", (-1520, 120)), (-1060, 760))

    # 4) 沿航向（Y）气动微划痕/冲刷（替代 m1 的竖向木纹）
    st = S["streak"]
    sn = _noise(nt, _vscale(nt, co, st["vec"], (-1900, -40)), st["scale"],
                st["detail"], st["rough"], (-1700, -40))
    sm = _mr(nt, sn, st["lo"], st["hi"], 0.0, 1.0, "SMOOTHSTEP", (-1540, -40))
    streak = _math(nt, "MULTIPLY", sm, st["k"], False, (-1380, -40))
    col = _vmul(nt, col, _math(nt, "ADD", 1.0,
                               _math(nt, "MULTIPLY", streak, st["bright"], False, (-1240, 20)),
                               False, (-1100, 20)), (-920, 760))

    # 5) 局部次级微刻缝（约 45% 区域出现，不铺满）
    sz = S["seam_zone"]
    seam_zone = _mr(nt, _noise(nt, co, sz["scale"], sz["detail"], sz["rough"], (-1900, -180)),
                    sz["lo"], sz["hi"], 0.0, 1.0, "SMOOTHSTEP", (-1700, -180))
    tech_seam = _math(nt, "MULTIPLY", br["fac"], seam_zone, False, (-1520, -180))

    # 6) 局部检修重涂暗块（~12% 区块：亮档 cell × 大尺度噪声）
    pt = S["patch"]
    psrc = _math(nt, "ADD",
                 _math(nt, "MULTIPLY", cell, 0.55, False, (-1700, -320)),
                 _math(nt, "MULTIPLY", nL, 0.45, False, (-1700, -400)),
                 False, (-1540, -360))
    patch = _mr(nt, psrc, pt["lo"], pt["hi"], 0.0, 1.0, "SMOOTHSTEP", (-1380, -360))
    patch_col = _vmul(nt, col, pt["dark"], (-1380, 940))
    patch_col = _mix(nt, pt["grey_mix"], patch_col, pt["grey"], (-1200, 940))
    col = _mix(nt, patch, col, patch_col, (-900, 760))

    # 7) 缝处压暗（局部 0.38 × col）
    col = _vmul(nt, col, _math(nt, "SUBTRACT", 1.0,
                               _math(nt, "MULTIPLY", tech_seam, 1.0 - S["seam_dark"],
                                     False, (-1350, -240)),
                               False, (-1200, -240)), (-760, 760))

    # 8) 缝脏：AO 外向 + 局部斑驳打碎
    d = S["dirt"]
    g = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, _ao(nt, d["dist"], False, (-1900, -540)),
                                    False, (-1750, -540)), d["k"], True, (-1600, -540))
    g = _math(nt, "MULTIPLY", g, _mr(nt, nM, 0.0, 1.0, 0.65, 1.25, "LINEAR", (-1750, -660)),
              True, (-1450, -600))
    col = _vmul(nt, col, _math(nt, "SUBTRACT", 1.0,
                               _math(nt, "MULTIPLY", g, 1.0 - d["dark"], False, (-1300, -700)),
                               False, (-1160, -700)), (-640, 760))

    # 9) 清晰克制的棱损露底金属
    c = S["chip"]
    edge = _mr(nt, _ao(nt, c["dist"], True, (-1900, -840)), c["from_lo"], c["from_hi"],
               0.0, 1.0, "SMOOTHSTEP", (-1700, -840))
    edge = _edge_mask(nt, edge, 0.30, (-1520, -840))
    chip_n = _mr(nt, _noise(nt, co, c["noise"]["scale"], c["noise"]["detail"],
                            c["noise"]["rough"], (-1900, -1000)),
                 c["noise"]["lo"], c["noise"]["hi"], 0.0, 1.0, "SMOOTHSTEP", (-1700, -1000))
    chip = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", edge, chip_n, False, (-1500, -920)),
                 c["cap"], True, (-1350, -920))
    col = _mix(nt, chip, col, c["metal"], (-500, 760))

    # 10) 金属度 / 宽跨度粗糙度 / 清漆
    met = _mixf(nt, chip, S["metallic"], S["metallic_chip"], (-520, 420))
    rbase = _math(nt, "ADD",
                  _math(nt, "MULTIPLY", nL, 0.5, False, (-1540, -1140)),
                  _math(nt, "MULTIPLY", nM, 0.5, False, (-1540, -1200)),
                  False, (-1400, -1170))
    r = _mr(nt, rbase, 0.0, 1.0, S["rough"]["lo"], S["rough"]["hi"],
            "LINEAR", (-1240, -1170))
    r = _math(nt, "ADD", r, _math(nt, "MULTIPLY", patch, S["rough"]["patch_add"],
                                 False, (-1080, -1250)), True, (-940, -1170))
    r = _math(nt, "ADD", r, _math(nt, "MULTIPLY", g, S["rough"]["dirt_add"],
                                 False, (-820, -1250)), True, (-700, -1170))
    r = _math(nt, "SUBTRACT", r, _math(nt, "MULTIPLY", streak, S["rough"]["streak_sub"],
                                      False, (-560, -1250)), True, (-420, -1170))
    r = _math(nt, "SUBTRACT", r, _math(nt, "MULTIPLY", edge, S["rough"]["edge_sub"],
                                       False, (-420, -1350)), True, (-300, -1170))
    r = _mixf(nt, chip, r, S["rough"]["chip"], (-180, -1170))
    r = _math(nt, "MAXIMUM", _math(nt, "MINIMUM", r, S["rough"]["max"], False, (-140, -1170)),
              S["rough"]["min"], False, (-20, -1170))
    coat = _math(nt, "MULTIPLY",
                 _math(nt, "SUBTRACT", 1.0, chip, False, (-460, -420)),
                 _math(nt, "SUBTRACT", 1.0, _math(nt, "MULTIPLY", g, 0.7, False, (-640, -500)),
                       False, (-460, -500)),
                 True, (-280, -420))
    coat = _math(nt, "MULTIPLY", coat, S["coat"], True, (-140, -420))
    coat = _math(nt, "ADD", coat, _math(nt, "MULTIPLY", edge, 0.10, False, (-140, -520)),
                 True, (20, -420))

    # 11) 三级物理 Bump 串联（宏观起伏 -> 刻缝凹槽 -> 颗粒+划痕）
    b1 = _bump(nt, _noise(nt, co, S["bump1"]["scale"], S["bump1"]["detail"], 0.5, (-1900, -1320)),
               S["bump1"]["strength"], S["bump1"]["dist"], None, (-1650, -1320))
    bm = _bump(nt, _noise(nt, co, S["bump_mid"]["scale"], S["bump_mid"]["detail"], 0.5,
                          (-1700, -1420)),
               S["bump_mid"]["strength"], S["bump_mid"]["dist"], b1, (-1480, -1420))
    b2 = _bump(nt, _math(nt, "SUBTRACT", 1.0, tech_seam, False, (-1650, -1500)),
               S["bump2"]["strength"], S["bump2"]["dist"], bm, (-1400, -1460))
    h3 = _math(nt, "SUBTRACT", _noise(nt, co, S["bump3"]["scale"], S["bump3"]["detail"], 0.55,
                                      (-1650, -1540)),
               _math(nt, "MULTIPLY", streak, 0.30, False, (-1450, -1600)),
               False, (-1250, -1560))
    b3 = _bump(nt, h3, S["bump3"]["strength"], S["bump3"]["dist"], b2, (-1050, -1500))

    p = _principled(nt)
    nt.links.new(col, p.inputs["Base Color"])
    nt.links.new(met, p.inputs["Metallic"])
    nt.links.new(r, p.inputs["Roughness"])
    nt.links.new(coat, p.inputs["Coat Weight"])
    p.inputs["Coat Roughness"].default_value = S["coat_rough"]
    _set(p, "Specular IOR Level", 0.5)
    _finish(nt, p, b3)
    return {}


# ------------------------------------------------------------------ M_Gunmetal
def build_gunmetal(nt):
    S = MAT_SPEC["M_Gunmetal"]
    co = _objco(nt)
    rnd = _rand(nt)

    col = _mix(nt, _math(nt, "MULTIPLY", rnd, S["warm_mix"], False, (-1900, 760)),
               S["col"], S["warm"], (-1750, 760))
    col = _vmul(nt, col, _mr(nt, rnd, 0.0, 1.0, S["piece"][0], S["piece"][1],
                             "LINEAR", (-1750, 900)), (-1600, 760))

    # 1) 科幻机加工网格暗纹（Y-Z 正交，~50% 区域出现）
    br = _brick(nt, _yz_plane(nt, co, (-1900, 520)), S["brick"], (-1700, 520))
    cell = _sep_r(nt, br["color"], (-1520, 600))
    col = _vmul(nt, col, _mr(nt, cell, 0.0, 1.0, S["cell"][0], S["cell"][1],
                             "LINEAR", (-1520, 720)), (-1380, 760))
    zm = _mr(nt, _n01(nt, co, S["zone"], (-1900, 340)), S["zone"]["zlo"], S["zone"]["zhi"],
             0.0, 1.0, "SMOOTHSTEP", (-1700, 340))
    mseam = _math(nt, "MULTIPLY", br["fac"], zm, False, (-1500, 340))
    col = _vmul(nt, col, _math(nt, "SUBTRACT", 1.0,
                               _math(nt, "MULTIPLY", mseam, 1.0 - S["seam_dark"],
                                     False, (-1350, 280)),
                               False, (-1200, 280)), (-1020, 760))

    # 2) 沿 Y 拉丝 + 宽粗糙度油斑
    b = S["brush"]
    bn = _noise(nt, _vscale(nt, co, b["vec"], (-1900, 160)), b["scale"], b["detail"],
                b["rough"], (-1700, 160))
    bm = _mr(nt, bn, 0.32, 0.68, b["lo"], b["hi"], "SMOOTHSTEP", (-1540, 160))
    col = _vmul(nt, col, bm, (-860, 760))
    oil = _n01(nt, co, S["oil"], (-1900, 20))

    # 3) 缝脏
    d = S["dirt"]
    g = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, _ao(nt, d["dist"], False, (-1900, -140)),
                                    False, (-1750, -140)), d["k"], True, (-1600, -140))
    col = _vmul(nt, col, _math(nt, "SUBTRACT", 1.0,
                               _math(nt, "MULTIPLY", g, 1.0 - d["dark"], False, (-1450, -220)),
                               False, (-1300, -220)), (-700, 760))

    # 4) 锐利棱边高光
    e = S["edge"]
    edge = _mr(nt, _ao(nt, e["dist"], True, (-1900, -360)), e["from_lo"], e["from_hi"],
               0.0, 1.0, "SMOOTHSTEP", (-1700, -360))
    edge = _edge_mask(nt, edge, 0.55, (-1560, -360))
    edge = _math(nt, "MULTIPLY", edge, e["cap"], True, (-1360, -360))
    col = _mix(nt, edge, col, _tup(S["col"], e["gain"]), (-540, 760))

    p = _principled(nt)
    p.inputs["Metallic"].default_value = S["metallic"]
    r = _mr(nt, oil, 0.0, 1.0, S["rough"]["lo"], S["rough"]["hi"], "LINEAR", (-1400, -60))
    r = _math(nt, "ADD", r, _math(nt, "MULTIPLY", g, 0.10, False, (-1250, -140)),
              True, (-1100, -60))
    r = _mixf(nt, edge, r, S["rough"]["edge"], (-940, -60))
    nt.links.new(col, p.inputs["Base Color"])
    nt.links.new(r, p.inputs["Roughness"])

    b1 = _bump(nt, _math(nt, "SUBTRACT", 1.0, mseam, False, (-1200, -360)),
               S["bump_seam"]["strength"], S["bump_seam"]["dist"], None, (-1000, -360))
    b2 = _bump(nt, bn, S["bump"]["strength"], S["bump"]["dist"], b1, (-760, -480))
    _finish(nt, p, b2)
    return {}


# ------------------------------------------------------------------ M_LabelGrey
def build_labelgrey(nt):
    S = MAT_SPEC["M_LabelGrey"]
    co = _objco(nt)
    rnd = _rand(nt)

    col = _vmul(nt, S["col"], _mr(nt, rnd, 0.0, 1.0, S["piece"][0], S["piece"][1],
                                  "LINEAR", (-1750, 760)), (-1600, 760))
    b = S["brush"]
    bn = _noise(nt, _vscale(nt, co, b["vec"], (-1900, 520)), b["scale"],
                b["detail"], b["rough"], (-1700, 520))
    brush = _mr(nt, bn, 0.32, 0.68, b["lo"], b["hi"], "SMOOTHSTEP", (-1520, 520))
    oxide = _mr(nt, _noise(nt, co, b["oxide_scale"], 4.0, 0.55, (-1900, 360)),
                0.32, 0.68, 0.90, 1.06, "SMOOTHSTEP", (-1700, 360))
    col = _vmul(nt, col, _math(nt, "MULTIPLY", brush, oxide, False, (-1520, 400)),
                (-1360, 760))

    d = S["dirt"]
    g = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, _ao(nt, d["dist"], False, (-1900, 200)),
                                    False, (-1750, 200)), d["k"], True, (-1600, 200))
    col = _vmul(nt, col, _math(nt, "SUBTRACT", 1.0,
                               _math(nt, "MULTIPLY", g, 1.0 - d["dark"], False, (-1450, 120)),
                               False, (-1300, 120)), (-1180, 760))

    e = S["edge"]
    edge = _mr(nt, _ao(nt, e["dist"], True, (-1900, 0)), e["from_lo"], e["from_hi"],
               0.0, 1.0, "SMOOTHSTEP", (-1700, 0))
    edge = _edge_mask(nt, edge, 0.55, (-1560, 0))
    edge = _math(nt, "MULTIPLY", edge, e["cap"], True, (-1360, 0))
    col = _mix(nt, edge, col, _tup(S["col"], e["gain"]), (-980, 760))

    p = _principled(nt)
    p.inputs["Metallic"].default_value = S["metallic"]
    r = _mr(nt, brush, 0.0, 1.0, S["rough"]["lo"], S["rough"]["hi"], "LINEAR", (-1400, -120))
    r = _math(nt, "SUBTRACT", r, _math(nt, "MULTIPLY", edge, S["rough"]["edge_sub"],
                                      False, (-1250, -200)), True, (-1100, -120))
    nt.links.new(col, p.inputs["Base Color"])
    nt.links.new(r, p.inputs["Roughness"])

    b0 = _bump(nt, _noise(nt, co, 1.2, 3.0, 0.5, (-1200, -400)),
               S["bump_lo"]["strength"], S["bump_lo"]["dist"], None, (-980, -400))
    b1 = _bump(nt, bn, S["bump"]["strength"], S["bump"]["dist"], b0, (-720, -500))
    _finish(nt, p, b1)
    return {}


# ------------------------------------------------------------------ M_White
def build_white(nt):
    S = MAT_SPEC["M_White"]
    co = _objco(nt)

    col = _vmul(nt, S["col"], _mr(nt, _rand(nt), 0.0, 1.0, 0.97, 1.03, "LINEAR", (-1750, 760)),
                (-1600, 760))
    nL = _n01(nt, co, S["noise_l"], (-1900, 560))
    nM = _n01(nt, co, S["noise_m"], (-1900, 420))
    col = _vmul(nt, col, _mr(nt, nL, 0.0, 1.0, S["noise_l"]["lo"], S["noise_l"]["hi"],
                             "LINEAR", (-1520, 560)), (-1440, 760))
    col = _vmul(nt, col, _mr(nt, nM, 0.0, 1.0, S["noise_m"]["lo"], S["noise_m"]["hi"],
                             "LINEAR", (-1520, 420)), (-1290, 760))

    d = S["dirt"]
    g = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, _ao(nt, d["dist"], False, (-1900, 280)),
                                    False, (-1750, 280)), d["k"], True, (-1600, 280))
    col = _vmul(nt, col, _math(nt, "SUBTRACT", 1.0,
                               _math(nt, "MULTIPLY", g, 1.0 - d["dark"], False, (-1450, 200)),
                               False, (-1300, 200)), (-1140, 760))

    # 边缘 + 局部掉漆（主体保持清晰可读）
    e = S["edge"]
    edge = _mr(nt, _ao(nt, e["dist"], True, (-1900, 60)), e["from_lo"], e["from_hi"],
               0.0, 1.0, "SMOOTHSTEP", (-1700, 60))
    edge = _edge_mask(nt, edge, 0.0, (-1520, 60))
    flake_n = _mr(nt, _noise(nt, co, e["noise_scale"], 6.0, 0.6, (-1900, -100)),
                  0.44, 0.66, 0.0, 1.0, "SMOOTHSTEP", (-1700, -100))
    flake = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", edge, flake_n, False, (-1500, -40)),
                  e["cap"], True, (-1360, -40))
    st = S["scratch"]
    sm = _mr(nt, _noise(nt, _vscale(nt, co, st["vec"], (-1900, -240)), st["scale"],
                        st["detail"], 0.6, (-1700, -240)),
             st["lo"], st["hi"], 0.0, 1.0, "SMOOTHSTEP", (-1500, -240))
    flake = _math(nt, "ADD", flake, _math(nt, "MULTIPLY", sm, st["k"], False, (-1360, -280)),
                  True, (-1220, -180))
    col = _mix(nt, flake, col, e["mix"], (-940, 760))

    p = _principled(nt)
    p.inputs["Metallic"].default_value = S["metallic"]
    rbase = _math(nt, "MULTIPLY", _math(nt, "ADD", nL, nM, False, (-1520, -400)),
                  0.5, False, (-1380, -400))
    r = _mr(nt, rbase, 0.0, 1.0, S["rough"]["lo"], S["rough"]["hi"], "LINEAR", (-1220, -400))
    nt.links.new(col, p.inputs["Base Color"])
    nt.links.new(r, p.inputs["Roughness"])

    h_flake = _math(nt, "SUBTRACT", 1.0, _math(nt, "MULTIPLY", flake, 0.55, False, (-1000, -600)),
                    False, (-860, -600))
    b0 = _bump(nt, h_flake, 0.25, 0.0015, None, (-700, -600))
    b1 = _bump(nt, _noise(nt, co, S["bump"]["scale"], S["bump"]["detail"], 0.5, (-900, -760)),
               S["bump"]["strength"], S["bump"]["dist"], b0, (-500, -700))
    _finish(nt, p, b1)
    return {}


# ------------------------------------------------------------------ M_Black
def build_black(nt):
    S = MAT_SPEC["M_Black"]
    co = _objco(nt)
    n = _n01(nt, co, S["noise"], (-1800, 200))
    col = _vmul(nt, S["col"], _mr(nt, n, 0.0, 1.0, 0.92, 1.08, "LINEAR", (-1450, 260)),
                (-1300, 260))
    p = _principled(nt)
    p.inputs["Metallic"].default_value = S["metallic"]
    nt.links.new(_mr(nt, n, 0.0, 1.0, S["rough"]["lo"], S["rough"]["hi"],
                     "LINEAR", (-1450, -60)), p.inputs["Roughness"])
    _set(p, "Specular IOR Level", S["spec"])
    b = _bump(nt, _noise(nt, co, S["bump"]["scale"], S["bump"]["detail"], 0.5, (-1100, -360)),
              S["bump"]["strength"], S["bump"]["dist"], None, (-900, -360))
    nt.links.new(col, p.inputs["Base Color"])
    _finish(nt, p, b)
    return {}


# ------------------------------------------------------------------ M_RedLamp
def build_redlamp(nt):
    S = MAT_SPEC["M_RedLamp"]
    p = _principled(nt)
    p.inputs["Base Color"].default_value = (S["col"][0], S["col"][1], S["col"][2], 1.0)
    p.inputs["Metallic"].default_value = S["metallic"]
    p.inputs["Roughness"].default_value = S["rough"]
    _set(p, "Coat Weight", S["coat"])
    _set(p, "Emission Color", (S["emit"][0], S["emit"][1], S["emit"][2], 1.0))
    _set(p, "Emission Strength", S["emit_strength"])
    _finish(nt, p, None)
    return {}


BUILDERS = {"M_Orange": build_orange, "M_Gunmetal": build_gunmetal, "M_LabelGrey": build_labelgrey,
            "M_White": build_white, "M_Black": build_black, "M_RedLamp": build_redlamp}

PREVIEW = {"M_Orange": (0.375, 0.084, 0.023), "M_Gunmetal": (0.078, 0.082, 0.092),
           "M_LabelGrey": (0.40, 0.42, 0.46), "M_White": (0.72, 0.70, 0.65),
           "M_Black": (0.010, 0.010, 0.012), "M_RedLamp": (0.55, 0.02, 0.012)}


def apply_materials():
    "重建 6 个材质的节点树；返回 {name: {nodes, links}}"
    stats = {}
    for name, fn in BUILDERS.items():
        mat = bpy.data.materials.get(name)
        if mat is None:
            mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        for n in list(nt.nodes):
            if n.type not in ("OUTPUT_MATERIAL", "BSDF_PRINCIPLED"):
                nt.nodes.remove(n)
        for l in list(nt.links):
            nt.links.remove(l)
        p = nt.nodes.get("Principled BSDF")
        if p is None:
            p = nt.nodes.new("ShaderNodeBsdfPrincipled")
            p.location = (0, 0)
        out = nt.nodes.get("Material Output")
        if out is None:
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            out.location = (900, 0)
        # 复位 Principled 默认值，避免上一版残留
        for key, val in (("Base Color", (0.5, 0.5, 0.5, 1.0)), ("Metallic", 0.0), ("Roughness", 0.5),
                         ("Coat Weight", 0.0), ("Specular IOR Level", 0.5)):
            if key in p.inputs:
                p.inputs[key].default_value = val
        fn(nt)
        col = PREVIEW[name]
        mat.diffuse_color = (col[0], col[1], col[2], 1.0)
        stats[name] = {"nodes": len(nt.nodes), "links": len(nt.links)}
    return stats
