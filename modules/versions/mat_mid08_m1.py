# -*- coding: utf-8 -*-
"""B0 08 模块材质（成因分层写实材质）—— 纯 bpy 原生 ShaderNode，自包含。

坐标一律 Object 空间（Object 坐标 = 世界米制，见 D028 探针）；逐件差异用 Object Info -> Random。
尺度单位 1/m。所有颜色为线性 RGB。
"""
import bpy
import math

MAT_SPEC = {
    "M_Orange": {
        "col": (0.385, 0.088, 0.025),
        "warm": (0.430, 0.105, 0.030),
        "warm_mix": 0.35,
        "piece_brk": 7.13, "piece_amp": 0.06,
        "noise_l": {"scale": 0.55, "detail": 5.0, "rough": 0.60, "lo": 0.89, "hi": 1.08},
        "noise_m": {"scale": 3.2, "detail": 6.0, "rough": 0.62, "lo": 0.92, "hi": 1.06},
        "flow": {"vec": (4.5, 4.5, 0.35), "scale": 1.0, "detail": 4.0, "rough": 0.55,
                 "lo": 0.52, "hi": 0.76, "k": 0.18, "mul": 0.55},
        "dirt": {"dist": 0.22, "k": 0.55, "mul": 0.38},
        "chip": {"dist": 0.035, "from_lo": 0.96, "from_hi": 0.58,
                 "noise": {"scale": 6.5, "detail": 8.0, "rough": 0.68, "lo": 0.46, "hi": 0.68}, "cap": 0.45,
                 "metal": (0.22, 0.23, 0.25)},
        "metallic": 0.08, "metallic_chip": 0.85,
        "rough": {"lo": 0.38, "hi": 0.56, "dirt_add": 0.10, "chip": 0.28},
        "coat": 0.12, "coat_rough": 0.25,
        "bump1": {"scale": 1.8, "detail": 3.0, "strength": 0.08, "dist": 0.002},
        "bump2": {"scale": 65.0, "detail": 5.0, "strength": 0.14, "dist": 0.0005},
    },
    "M_Gunmetal": {
        "col": (0.052, 0.054, 0.062),
        "warm": (0.068, 0.066, 0.064),
        "warm_mix": 0.30,
        "piece_amp": 0.08,
        "brush": {"vec": (6.0, 0.6, 6.0), "scale": 4.0, "detail": 6.0, "rough": 0.60, "lo": 0.90, "hi": 1.10},
        "grime": {"scale": 2.8, "detail": 5.0, "dark": 0.15},
        "dirt": {"dist": 0.15, "k": 0.65, "mul": 0.32},
        "edge": {"dist": 0.020, "from_lo": 0.96, "from_hi": 0.60, "cap": 0.45, "gain": 1.75},
        "metallic": 0.85,
        "rough": {"lo": 0.32, "hi": 0.56, "edge_sub": 0.12, "floor": 0.22},
        "bump": {"scale": 4.0, "detail": 6.0, "strength": 0.12, "dist": 0.0008},
    },
    "M_LabelGrey": {
        "col": (0.38, 0.39, 0.42),
        "piece_amp": 0.06,
        "brush": {"scale": 12.0, "detail": 5.0, "lo": 0.90, "hi": 1.08},
        "dirt": {"dist": 0.10, "k": 0.45, "mul": 0.80},
        "edge": {"dist": 0.015, "cap": 0.30, "gain": 1.35},
        "metallic": 0.92,
        "rough": {"lo": 0.22, "hi": 0.40, "edge_sub": 0.06},
        "bump": {"scale": 12.0, "detail": 5.0, "strength": 0.08, "dist": 0.0005},
    },
    "M_White": {
        "col": (0.70, 0.68, 0.64),
        "noise_l": {"scale": 1.5, "detail": 4.0, "rough": 0.55, "lo": 0.90, "hi": 1.04},
        "noise_m": {"scale": 6.0, "detail": 5.0, "rough": 0.55, "lo": 0.94, "hi": 1.02},
        "dirt": {"dist": 0.15, "k": 0.45, "mul": 0.80},
        "edge": {"dist": 0.020, "cap": 0.30, "mix": (0.36, 0.24, 0.18), "noise_scale": 10.0},
        "metallic": 0.0,
        "rough": {"lo": 0.46, "hi": 0.66},
        "bump": {"scale": 70.0, "detail": 4.0, "strength": 0.10, "dist": 0.0004},
    },
    "M_Black": {
        "col": (0.008, 0.008, 0.010),
        "noise_m": {"scale": 5.0, "detail": 4.0, "rough": 0.55, "lo": 0.85, "hi": 1.15},
        "metallic": 0.0,
        "rough": {"lo": 0.82, "hi": 0.94},
        "spec": 0.08,
        "bump": {"scale": 40.0, "detail": 4.0, "strength": 0.06, "dist": 0.0003},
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
    n.use_clamp = clamp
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


def _vmul(nt, vec_socket, factor_socket, loc=(0, 0)):
    "Color/Vector 乘一个标量"
    comb = _new(nt, "ShaderNodeCombineXYZ", loc)
    for i in range(3):
        nt.links.new(factor_socket, comb.inputs[i])
    n = _new(nt, "ShaderNodeVectorMath", (loc[0] + 200, loc[1]), operation="MULTIPLY")
    if isinstance(vec_socket, (tuple, list)):
        n.inputs[0].default_value = (vec_socket[0], vec_socket[1], vec_socket[2])
    else:
        nt.links.new(vec_socket, n.inputs[0])
    if isinstance(factor_socket, (int, float)):
        n.inputs[1].default_value = (factor_socket, factor_socket, factor_socket)
    else:
        nt.links.new(comb.outputs[0], n.inputs[1])
    return n.outputs[0]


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
    tc = _new(nt, "ShaderNodeTexCoord", (-1600, 0))
    return tc.outputs["Object"]


def _rand(nt):
    oi = _new(nt, "ShaderNodeObjectInfo", (-1600, -300))
    return oi.outputs["Random"]


def _finish(nt, principled, nrm, loc=(400, -400)):
    out = nt.nodes["Material Output"]
    nt.links.new(principled.outputs["BSDF"], out.inputs["Surface"])
    if nrm is not None:
        nt.links.new(nrm, principled.inputs["Normal"])


# ------------------------------------------------------------------ 各材质
def build_orange(nt):
    S = MAT_SPEC["M_Orange"]
    co = _objco(nt)
    rnd = _rand(nt)
    # 逐板色差
    base = _mix(nt, _math(nt, "MULTIPLY", rnd, S["warm_mix"]), S["col"], S["warm"], (-1400, 200))
    # 逐件明度 ±6%
    brk = _math(nt, "FRACT", _math(nt, "MULTIPLY", rnd, S["piece_brk"]), None, False, (-1400, 60))
    pmul = _mr(nt, brk, 0.0, 1.0, 1.0 - S["piece_amp"], 1.0 + S["piece_amp"], "LINEAR", (-1250, 60))
    col = _vmul(nt, base, pmul, (-1100, 200))
    # 大尺度 / 中尺度斑驳
    nl = S["noise_l"]
    f1 = _noise(nt, co, nl["scale"], nl["detail"], nl["rough"], (-1400, -80))
    m1 = _mr(nt, f1, 0.0, 1.0, nl["lo"], nl["hi"], "LINEAR", (-1250, -80))
    col = _vmul(nt, col, m1, (-950, 200))
    nm = S["noise_m"]
    f2 = _noise(nt, co, nm["scale"], nm["detail"], nm["rough"], (-1400, -200))
    m2 = _mr(nt, f2, 0.0, 1.0, nm["lo"], nm["hi"], "LINEAR", (-1250, -200))
    col = _vmul(nt, col, m2, (-800, 200))
    # 立面轻流痕
    fl = S["flow"]
    vs = _new(nt, "ShaderNodeVectorMath", (-1400, -320), operation="MULTIPLY")
    nt.links.new(co, vs.inputs[0])
    vs.inputs[1].default_value = fl["vec"]
    fn = _noise(nt, vs.outputs[0], fl["scale"], fl["detail"], fl["rough"], (-1250, -320))
    ff = _mr(nt, fn, fl["lo"], fl["hi"], 0.0, 1.0, "LINEAR", (-1100, -320))
    geo = _new(nt, "ShaderNodeNewGeometry", (-1600, -480))
    sep = _new(nt, "ShaderNodeSeparateXYZ", (-1400, -480))
    nt.links.new(geo.outputs["Normal"], sep.inputs[0])
    az = _math(nt, "ABSOLUTE", sep.outputs["Z"], None, False, (-1250, -480))
    vz = _math(nt, "SUBTRACT", 1.0, az, False, (-1100, -480))
    flow_k = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", ff, vz), fl["k"], True, (-950, -400))
    # 缝脏
    d = S["dirt"]
    ao = _ao(nt, d["dist"], False, (-1400, -620))
    g = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, ao), d["k"], True, (-1250, -620))
    # 合计压暗系数
    dark = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, flow_k), _math(nt, "SUBTRACT", 1.0, _math(nt, "MULTIPLY", g, 1.0 - d["mul"])), False, (-800, -400))
    col = _vmul(nt, col, dark, (-650, 200))
    # 棱损
    c = S["chip"]
    ea = _ao(nt, c["dist"], True, (-1400, -760))
    em = _mr(nt, ea, c["from_lo"], c["from_hi"], 0.0, 1.0, "SMOOTHSTEP", (-1250, -760))
    cn = _noise(nt, co, c["noise"]["scale"], c["noise"]["detail"], c["noise"]["rough"], (-1400, -880))
    cm = _mr(nt, cn, c["noise"]["lo"], c["noise"]["hi"], 0.0, 1.0, "LINEAR", (-1250, -880))
    chip = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", em, cm), c["cap"], True, (-1100, -800))
    col_final = _mix(nt, chip, col, c["metal"], (-500, 200))
    # 金属度 / 粗糙度 / 清漆
    met = _math(nt, "ADD", S["metallic"], _math(nt, "MULTIPLY", chip, S["metallic_chip"] - S["metallic"]),
                False, (-500, 20))
    rf = _math(nt, "ADD", m1, m2, False, (-950, -160))
    rough0 = _mr(nt, rf, 1.81, 2.14, S["rough"]["lo"], S["rough"]["hi"], "LINEAR", (-800, -160))
    rough1 = _math(nt, "ADD", rough0, _math(nt, "MULTIPLY", g, S["rough"]["dirt_add"]), True, (-650, -160))
    rough2 = _mixf(nt, chip, rough1, S["rough"]["chip"], (-500, -160))
    coat = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, chip), S["coat"], True, (-500, -280))
    # Bump 两级
    b1 = _bump(nt, _noise(nt, co, S["bump1"]["scale"], S["bump1"]["detail"], 0.5, (-950, -600)),
               S["bump1"]["strength"], S["bump1"]["dist"], None, (-750, -600))
    b2 = _bump(nt, _noise(nt, co, S["bump2"]["scale"], S["bump2"]["detail"], 0.5, (-950, -720)),
               S["bump2"]["strength"], S["bump2"]["dist"], b1, (-560, -700))
    p = _principled(nt)
    nt.links.new(col_final, p.inputs["Base Color"])
    nt.links.new(met, p.inputs["Metallic"])
    nt.links.new(rough2, p.inputs["Roughness"])
    nt.links.new(coat, p.inputs["Coat Weight"])
    p.inputs["Coat Roughness"].default_value = S["coat_rough"]
    _set(p, "Specular IOR Level", 0.5)
    _finish(nt, p, b2)
    return {"metallic": ("chip", met), "rough": rough2, "coat": coat}


def build_gunmetal(nt):
    S = MAT_SPEC["M_Gunmetal"]
    co = _objco(nt)
    rnd = _rand(nt)
    base = _mix(nt, _math(nt, "MULTIPLY", rnd, S["warm_mix"]), S["col"], S["warm"], (-1400, 200))
    pmul = _mr(nt, _math(nt, "FRACT", _math(nt, "MULTIPLY", rnd, 5.71)), 0.0, 1.0,
               1.0 - S["piece_amp"], 1.0 + S["piece_amp"], "LINEAR", (-1250, 60))
    col = _vmul(nt, base, pmul, (-1100, 200))
    b = S["brush"]
    vs = _new(nt, "ShaderNodeVectorMath", (-1400, -100), operation="MULTIPLY")
    nt.links.new(co, vs.inputs[0])
    vs.inputs[1].default_value = b["vec"]
    bn = _noise(nt, vs.outputs[0], b["scale"], b["detail"], b["rough"], (-1250, -100))
    bm = _mr(nt, bn, 0.0, 1.0, b["lo"], b["hi"], "LINEAR", (-1100, -100))
    col = _vmul(nt, col, bm, (-950, 200))
    gr = S["grime"]
    gn = _noise(nt, co, gr["scale"], gr["detail"], 0.55, (-1400, -300))
    gdark = _mr(nt, gn, 0.0, 1.0, 1.0 - gr["dark"], 1.0, "LINEAR", (-1250, -300))
    col = _vmul(nt, col, gdark, (-800, 200))
    d = S["dirt"]
    ao = _ao(nt, d["dist"], False, (-1400, -460))
    g = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, ao), d["k"], True, (-1250, -460))
    col = _vmul(nt, col, _math(nt, "SUBTRACT", 1.0, _math(nt, "MULTIPLY", g, 1.0 - d["mul"]), False, (-1100, -520)), (-650, 200))
    e = S["edge"]
    ea = _ao(nt, e["dist"], True, (-1400, -620))
    em = _mr(nt, ea, e["from_lo"], e["from_hi"], 0.0, 1.0, "SMOOTHSTEP", (-1250, -620))
    edge = _math(nt, "MULTIPLY", em, e["cap"], True, (-1100, -620))
    col = _mix(nt, edge, col, (S["col"][0] * e["gain"], S["col"][1] * e["gain"], S["col"][2] * e["gain"]), (-500, 200))
    p = _principled(nt)
    p.inputs["Metallic"].default_value = S["metallic"]
    r = S["rough"]
    rf = _math(nt, "ADD", bm, gdark, False, (-950, -160))
    rough0 = _mr(nt, rf, 1.90, 2.18, r["lo"], r["hi"], "LINEAR", (-800, -160))
    rough1 = _math(nt, "SUBTRACT", rough0, _math(nt, "MULTIPLY", edge, r["edge_sub"]), True, (-650, -160))
    rough1 = _math(nt, "MAXIMUM", rough1, r["floor"], False, (-520, -160))
    nt.links.new(rough1, p.inputs["Roughness"])
    bump = _bump(nt, _noise(nt, co, S["bump"]["scale"], S["bump"]["detail"], 0.5, (-950, -700)),
                 S["bump"]["strength"], S["bump"]["dist"], None, (-700, -700))
    nt.links.new(col, p.inputs["Base Color"])
    _finish(nt, p, bump)
    return {}


def build_labelgrey(nt):
    S = MAT_SPEC["M_LabelGrey"]
    co = _objco(nt)
    rnd = _rand(nt)
    pmul = _mr(nt, _math(nt, "FRACT", _math(nt, "MULTIPLY", rnd, 3.37)), 0.0, 1.0,
               1.0 - S["piece_amp"], 1.0 + S["piece_amp"], "LINEAR", (-1400, 200))
    col = _vmul(nt, S["col"], pmul, (-1250, 200))
    b = S["brush"]
    bn = _noise(nt, co, b["scale"], b["detail"], 0.55, (-1400, -60))
    bm = _mr(nt, bn, 0.0, 1.0, b["lo"], b["hi"], "LINEAR", (-1250, -60))
    col = _vmul(nt, col, bm, (-1100, 200))
    d = S["dirt"]
    ao = _ao(nt, d["dist"], False, (-1400, -240))
    g = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, ao), d["k"], True, (-1250, -240))
    col = _vmul(nt, col, _math(nt, "SUBTRACT", 1.0, _math(nt, "MULTIPLY", g, d["mul"]), False, (-1100, -300)), (-950, 200))
    e = S["edge"]
    ea = _ao(nt, e["dist"], True, (-1400, -400))
    em = _mr(nt, ea, 0.96, 0.60, 0.0, 1.0, "SMOOTHSTEP", (-1250, -400))
    edge = _math(nt, "MULTIPLY", em, e["cap"], True, (-1100, -400))
    col = _mix(nt, edge, col, (S["col"][0] * e["gain"], S["col"][1] * e["gain"], S["col"][2] * e["gain"]), (-700, 200))
    p = _principled(nt)
    p.inputs["Metallic"].default_value = S["metallic"]
    r = S["rough"]
    rough0 = _mr(nt, bm, b["lo"], b["hi"], r["lo"], r["hi"], "LINEAR", (-950, -160))
    rough1 = _math(nt, "SUBTRACT", rough0, _math(nt, "MULTIPLY", edge, r["edge_sub"]), True, (-800, -160))
    nt.links.new(rough1, p.inputs["Roughness"])
    bump = _bump(nt, _noise(nt, co, S["bump"]["scale"], S["bump"]["detail"], 0.5, (-950, -620)),
                 S["bump"]["strength"], S["bump"]["dist"], None, (-700, -620))
    nt.links.new(col, p.inputs["Base Color"])
    _finish(nt, p, bump)
    return {}


def build_white(nt):
    S = MAT_SPEC["M_White"]
    co = _objco(nt)
    col = _vmul(nt, S["col"], _mr(nt, _math(nt, "FRACT", _math(nt, "MULTIPLY", _rand(nt), 2.71)), 0.0, 1.0, 0.97, 1.03,
                                  "LINEAR", (-1400, 200)), (-1250, 200))
    nl = S["noise_l"]
    m1 = _mr(nt, _noise(nt, co, nl["scale"], nl["detail"], nl["rough"], (-1400, 60)), 0.0, 1.0, nl["lo"], nl["hi"],
             "LINEAR", (-1250, 60))
    col = _vmul(nt, col, m1, (-1100, 200))
    nm = S["noise_m"]
    m2 = _mr(nt, _noise(nt, co, nm["scale"], nm["detail"], nm["rough"], (-1400, -80)), 0.0, 1.0, nm["lo"], nm["hi"],
             "LINEAR", (-1250, -80))
    col = _vmul(nt, col, m2, (-950, 200))
    d = S["dirt"]
    ao = _ao(nt, d["dist"], False, (-1400, -240))
    g = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, ao), d["k"], True, (-1250, -240))
    col = _vmul(nt, col, _math(nt, "SUBTRACT", 1.0, _math(nt, "MULTIPLY", g, d["mul"]), False, (-1100, -300)), (-800, 200))
    e = S["edge"]
    ea = _ao(nt, e["dist"], True, (-1400, -400))
    em = _mr(nt, ea, 0.96, 0.58, 0.0, 1.0, "SMOOTHSTEP", (-1250, -400))
    en = _noise(nt, co, e["noise_scale"], 5.0, 0.6, (-1400, -520))
    edge = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", em, en), e["cap"], True, (-1100, -460))
    col = _mix(nt, edge, col, e["mix"], (-650, 200))
    p = _principled(nt)
    p.inputs["Metallic"].default_value = S["metallic"]
    rough = _mr(nt, _math(nt, "ADD", m1, m2, False, (-950, -160)), 1.84, 2.06, S["rough"]["lo"], S["rough"]["hi"],
                "LINEAR", (-800, -160))
    nt.links.new(rough, p.inputs["Roughness"])
    bump = _bump(nt, _noise(nt, co, S["bump"]["scale"], S["bump"]["detail"], 0.5, (-950, -700)),
                 S["bump"]["strength"], S["bump"]["dist"], None, (-700, -700))
    nt.links.new(col, p.inputs["Base Color"])
    _finish(nt, p, bump)
    return {}


def build_black(nt):
    S = MAT_SPEC["M_Black"]
    co = _objco(nt)
    nm = S["noise_m"]
    f = _mr(nt, _noise(nt, co, nm["scale"], nm["detail"], nm["rough"], (-1400, 60)), 0.0, 1.0, nm["lo"], nm["hi"],
            "LINEAR", (-1250, 60))
    col = _vmul(nt, S["col"], f, (-1100, 200))
    p = _principled(nt)
    p.inputs["Metallic"].default_value = S["metallic"]
    rough = _mr(nt, f, nm["lo"], nm["hi"], S["rough"]["lo"], S["rough"]["hi"], "LINEAR", (-1250, -200))
    nt.links.new(rough, p.inputs["Roughness"])
    _set(p, "Specular IOR Level", S["spec"])
    bump = _bump(nt, _noise(nt, co, S["bump"]["scale"], S["bump"]["detail"], 0.5, (-950, -700)),
                 S["bump"]["strength"], S["bump"]["dist"], None, (-700, -700))
    nt.links.new(col, p.inputs["Base Color"])
    _finish(nt, p, bump)
    return {}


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

PREVIEW = {"M_Orange": (0.385, 0.088, 0.025), "M_Gunmetal": (0.052, 0.054, 0.062),
           "M_LabelGrey": (0.38, 0.39, 0.42), "M_White": (0.70, 0.68, 0.64),
           "M_Black": (0.008, 0.008, 0.010), "M_RedLamp": (0.55, 0.02, 0.012)}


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
        for key, val in (("Base Color", (0.5, 0.5, 0.5, 1.0)), ("Metallic", 0.0), ("Roughness", 0.5)):
            if key in p.inputs:
                p.inputs[key].default_value = val
        fn(nt)
        col = PREVIEW[name]
        mat.diffuse_color = (col[0], col[1], col[2], 1.0)
        stats[name] = {"nodes": len(nt.nodes), "links": len(nt.links)}
    return stats
