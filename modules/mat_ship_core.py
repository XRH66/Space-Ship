# -*- coding: utf-8 -*-
"""modules/mat_ship_core.py —— 全船 6 大核心总成材质与科幻引擎体积喷焰构建器（Stage D 标准服役 + Stage E 战损标杆）

原则（D029–D031 / D038）：
- 严格几何冻结：绝不修改 116 个正式船体网格的任何顶点/边/面/UV；
- 保留已封版 MID_08 标杆材质（epoch2_textured / epoch2_damaged），仅将其余 5 大核心总成升级至同等重工物理水准；
- 按构件功能、迎流走势与热源/结构位置分化材质：
  * M_Orange：深度工业橙烤漆 + 逐件色差 + 迎流向微拉丝 + 朝上微褪/朝下深暗 + AO 缝脏 + 凸棱冷钢磨损 + 蒙皮微张力；
  * M_Gunmetal：重工深炭拉丝金属 + 凸棱亮钢磨损 + AO 缝脏；
  * M_Nozzle_Titanium：专用于尾部三大喷口（上 8 瓣 / 下钟形 / 外 2D 矢量口），含沿 Y 轴出口高温钛金属热回火蓝紫铜渐变与碳黑烟熏；
  * M_Glass_Canopy：多层熏黑防弹装甲玻璃（透视舱内座椅/发光仪表台 + 锐利高光反射）；
  * M_Emissive_Core：白热→电光青蓝高能等离子核（配合合成器 Glare Fog Glow）；
  * 4K/2K 几何对齐 A1.A 与警示标识贴图自动生成并 pack() 进 .blend；
  * 独立可开关集合 FX_THRUSTER_PLUMES：6 组双层混合 Cycles 体积等离子喷焰（内锐利发光核 + 外 Principled Volume 羽流）。
- Stage E（damaged=True）：在标准服役材质基础上，按 75% 干净 / 25% 迎流与热源叙事焦点无损叠加战损（迎流掠射擦伤、三层崩漆、排热碳黑烟熏、液压接头湿亮黑油）。
"""
import math
import os
import sys
import bpy
from mathutils import Vector, Euler
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
TEX_DIR = os.path.join(ROOT, "build", "textures")
os.makedirs(TEX_DIR, exist_ok=True)

# 左舷文字翻正（F2 / D052）：8 张贴花的原图 → 左舷 port 图。
# 只用「图像名」识别，不依赖节点名；节点名在中文 GUI 里是「图像纹理」「映射范围.005」这类。
PORT_TEXT_IMAGES = {
    "mid08_tech_decal.png": "mid08_tech_decal_port.png",
    "mid08_damage_col.png": "mid08_damage_col_port.png",
    "mid08_damage_data.png": "mid08_damage_data_port.png",
    "ship_pod_a1a_decal.png": "ship_pod_a1a_decal_port.png",
    "ship_eng_a1a_decal.png": "ship_eng_a1a_decal_port.png",
    "side_fwd_pod_decal.png": "side_fwd_pod_decal_port.png",
    "side_cargo_decal.png": "side_cargo_decal_port.png",
    "side_eng_decal.png": "side_eng_decal_port.png",
}
PORT_TEXT_BOXES_JSON = os.path.join(ROOT, "tools", "port_text_boxes.json")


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


def _sep_xyz(nt, vec):
    n = _new(nt, "ShaderNodeSeparateXYZ")
    _in(nt, n.inputs["Vector"], vec)
    return n.outputs["X"], n.outputs["Y"], n.outputs["Z"]


def _vec_mul(nt, vec, scale_xyz):
    n = _new(nt, "ShaderNodeVectorMath", operation="MULTIPLY")
    _in(nt, n.inputs[0], vec)
    _in(nt, n.inputs[1], scale_xyz)
    return n.outputs[0]


# ------------------------------------------------------------------ A1.A 侧视标识贴图生成（Pillow）
def generate_a1a_decals():
    """生成前橙舱与尾暗舱的 A1.A 标识与警示微标（2048x1024 RGBA，随后 pack 进 .blend）。"""
    paths = {}
    font_paths = [
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\bahnschrift.ttf",
        r"C:\Windows\Fonts\consolab.ttf",
    ]
    def _font(sz):
        for fp in font_paths:
            if os.path.isfile(fp):
                try:
                    return ImageFont.truetype(fp, sz)
                except Exception:
                    pass
        return ImageFont.load_default()

    # 1. 前橙舱 POD_a1a (Y in [-15.95, -9.90], Z in [-3.00, 2.65])
    p_fwd = os.path.join(TEX_DIR, "ship_pod_a1a_decal.png")
    im = Image.new("RGBA", (2048, 1024), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    # 黑色工业丝印 "A1.A" 位于前橙舱中上留白区
    dr.text((760, 270), "A1", fill=(28, 28, 32, 235), font=_font(168))
    dr.text((1005, 345), ".A", fill=(28, 28, 32, 235), font=_font(82))
    # 细科技导引线与微标
    dr.rectangle([760, 468, 1210, 476], fill=(28, 28, 32, 180))
    dr.text((760, 488), "UNIT-01 // INTAKE-R", fill=(32, 32, 36, 175), font=_font(34))
    # 右上小警示黑斜纹
    for k in range(5):
        x0 = 1520 + k * 34
        dr.polygon([(x0, 150), (x0 + 18, 150), (x0 - 8, 200), (x0 - 26, 200)], fill=(25, 25, 28, 210))
    im.save(p_fwd)
    paths["fwd_a1a"] = p_fwd

    # 2. 尾暗舱 ENG_pod_lower (Y in [13.70, 20.55], Z in [-3.25, -0.75])
    p_aft = os.path.join(TEX_DIR, "ship_eng_a1a_decal.png")
    im2 = Image.new("RGBA", (2048, 1024), (0, 0, 0, 0))
    dr2 = ImageDraw.Draw(im2)
    # 浅灰白丝印 "A1.A" + 黄色警示角标（完全对齐 Design.jpg 尾舱！）
    dr2.text((620, 320), "A1", fill=(225, 224, 218, 230), font=_font(196))
    dr2.text((905, 412), ".A", fill=(225, 224, 218, 230), font=_font(96))
    # 黄色小警告三角/斜纹
    for k in range(4):
        x0 = 430 + k * 34
        dr2.polygon([(x0, 380), (x0 + 18, 380), (x0 - 10, 450), (x0 - 28, 450)], fill=(235, 190, 42, 225))
    dr2.rectangle([620, 550, 1280, 560], fill=(220, 218, 210, 165))
    dr2.text((620, 578), "THRUST-MOD // CAUTION EXHAUST", fill=(220, 218, 210, 175), font=_font(36))
    im2.save(p_aft)
    paths["aft_a1a"] = p_aft
    # F2 / D052：A1.A 原图每次构建都会重画，port 版必须当场用同一套 numpy 核心生成，
    # 不能靠固定 md5 校验；共享中心（与 side_fwd_pod 的 INTAKE BAY 重叠）一并算。
    paths.update(_generate_a1a_port_variants({
        "ship_pod_a1a_decal.png": p_fwd,
        "ship_eng_a1a_decal.png": p_aft,
    }))
    return paths


def _load_packed_image(path, colorspace="sRGB"):
    name = os.path.basename(path)
    img = bpy.data.images.get(name)
    if img is None:
        img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    try:
        img.pack()
    except Exception:
        pass
    return img


# ------------------------------------------------------------------ 左舷文字翻正（F2 / D052）
def _norm_image_key(name):
    b = os.path.basename(name or '')
    while len(b) > 4 and b[-4] == '.' and b[-3:].isdigit():
        b = b[:-4]
    return b


def _generate_a1a_port_variants(drawn):
    """A1.A 两张图在构建时现画，画完立刻用同一套 numpy 核心生成 port 版。

    drawn: {'ship_pod_a1a_decal.png': path, 'ship_eng_a1a_decal.png': path}
    共享中心门禁需要同材质的 side_fwd_pod 原图 alpha（A1.A 组下划线与 INTAKE BAY 世界重叠）。
    """
    from tools import portflip_lib as pf
    data = pf.load_box_data(PORT_TEXT_BOXES_JSON)
    alpha = {}
    side_fwd = os.path.join(TEX_DIR, 'side_fwd_pod_decal.png')
    if os.path.isfile(side_fwd):
        arr, _ = pf.load_rgba(side_fwd)
        alpha['side_fwd_pod_decal.png'] = arr[:, :, 3]
    out = {}
    for name, src in drawn.items():
        dst = os.path.join(TEX_DIR, pf.port_name(name))
        info = pf.make_port_image(src, dst, data, name, alpha_by_image=alpha)
        if not info.get('ok'):
            raise RuntimeError('A1.A port 图门禁失败 %s: %s' % (name, info.get('errors')))
        arr, _ = pf.load_rgba(src)
        alpha[name] = arr[:, :, 3]
        key = 'fwd_a1a_port' if name.startswith('ship_pod') else 'aft_a1a_port'
        out[key] = dst
    return out


def _sock(node, identifier):
    for s in node.inputs:
        if s.identifier == identifier:
            return s
    for s in node.outputs:
        if s.identifier == identifier:
            return s
    raise KeyError('%s 缺少 identifier=%s' % (node.name, identifier))


def _port_image(key, orig_img, cache):
    """按原图节点参数载入 port 图并 pack；同一材质图内复用。"""
    if key in cache:
        return cache[key]
    fname = PORT_TEXT_IMAGES[key]
    img = bpy.data.images.get(fname)
    if img is None:
        path = os.path.join(TEX_DIR, fname)
        if not os.path.isfile(path):
            raise FileNotFoundError('缺少左舷 port 贴图，请先运行 tools/gen_port_text_variants.py: ' + path)
        img = bpy.data.images.load(path, check_existing=False)
        img.name = fname
    img.colorspace_settings.name = orig_img.colorspace_settings.name
    img.alpha_mode = orig_img.alpha_mode
    _ = img.size[0]
    if img.size[0] <= 0 or img.size[1] <= 0:
        raise RuntimeError('port 图载入失败（空图）: ' + fname)
    if not img.packed_file:
        img.pack()
    cache[key] = img
    return img


def _portflip_factor(nt):
    """物体空间法线 nx<0 时 factor=1（左舷取 port 图），右舷与朝内面 factor=0（取原图）。

    判据必须用朝向，不能用位置：5 大区与 A1.A 遮罩是 |nx|，朝内的面也会显示贴花。
    """
    for n in nt.nodes:
        if n.label == 'PORTFLIP_FACTOR':
            return n.outputs[0]
    tc = _new(nt, 'ShaderNodeTexCoord', (-1700, -1500))
    sep = _new(nt, 'ShaderNodeSeparateXYZ', (-1500, -1500))
    math_n = _new(nt, 'ShaderNodeMath', (-1300, -1500), operation='LESS_THAN', use_clamp=True)
    nt.links.new(tc.outputs['Normal'], sep.inputs[0])
    nt.links.new(sep.outputs['X'], math_n.inputs[0])
    math_n.inputs[1].default_value = 0.0
    math_n.label = 'PORTFLIP_FACTOR'
    return math_n.outputs[0]


def apply_port_text_flip():
    """给 10 个材质的 16 个贴花 T 节点接上左舷 port 图（按节点类型与 image.name 识别）。

    幂等：跳过 label=PORTFLIP_TEX 的 T2，以及输出已经接到 label=PORTFLIP_MIX 的 T。
    返回 {'materials': n, 'nodes': n, 'per_material': {...}}。
    """
    made = 0
    per_material = {}
    factor_cache = {}
    port_cache = {}
    for mat in bpy.data.materials:
        if not mat.use_nodes or not mat.node_tree:
            continue
        nt = mat.node_tree
        targets = []
        for n in nt.nodes:
            if n.type != 'TEX_IMAGE' or n.image is None or n.label == 'PORTFLIP_TEX':
                continue
            key = _norm_image_key(n.image.name)
            if key not in PORT_TEXT_IMAGES:
                key = _norm_image_key(os.path.basename(n.image.filepath)) if n.image.filepath else key
            if key not in PORT_TEXT_IMAGES:
                continue
            already = False
            for s in n.outputs:
                if not s.is_linked:
                    continue
                for lk in s.links:
                    if lk.to_node.label == 'PORTFLIP_MIX':
                        already = True
                        break
                if already:
                    break
            if already:
                continue
            targets.append((n, key))
        if not targets:
            continue
        if mat.name not in factor_cache:
            factor_cache[mat.name] = _portflip_factor(nt)
        factor = factor_cache[mat.name]
        count = 0
        for T, key in targets:
            T2 = _new(nt, 'ShaderNodeTexImage', (T.location.x, T.location.y - 300))
            T2.image = _port_image(key, T.image, port_cache)
            T2.interpolation = T.interpolation
            T2.extension = T.extension
            T2.projection = T.projection
            T2.label = 'PORTFLIP_TEX'
            if T.inputs['Vector'].is_linked:
                nt.links.new(T.inputs['Vector'].links[0].from_socket, T2.inputs['Vector'])
            has_color = T.outputs['Color'].is_linked
            has_alpha = T.outputs['Alpha'].is_linked
            if not has_color and not has_alpha:
                nt.nodes.remove(T2)
                continue
            if has_color:
                links = list(T.outputs['Color'].links)
                mix = _new(nt, 'ShaderNodeMix', (T.location.x + 260, T.location.y - 120),
                           data_type='RGBA', clamp_factor=True, label='PORTFLIP_MIX')
                nt.links.new(factor, _sock(mix, 'Factor_Float'))
                nt.links.new(T.outputs['Color'], _sock(mix, 'A_Color'))
                nt.links.new(T2.outputs['Color'], _sock(mix, 'B_Color'))
                out = _sock(mix, 'Result_Color')
                for lk in links:
                    to_sock = lk.to_socket
                    nt.links.remove(lk)
                    nt.links.new(out, to_sock)
            if has_alpha:
                links = list(T.outputs['Alpha'].links)
                mix_f = _new(nt, 'ShaderNodeMix', (T.location.x + 260, T.location.y - 420),
                             data_type='FLOAT', clamp_factor=True, label='PORTFLIP_MIX')
                nt.links.new(factor, _sock(mix_f, 'Factor_Float'))
                nt.links.new(T.outputs['Alpha'], _sock(mix_f, 'A_Float'))
                nt.links.new(T2.outputs['Alpha'], _sock(mix_f, 'B_Float'))
                out_f = _sock(mix_f, 'Result_Float')
                for lk in links:
                    to_sock = lk.to_socket
                    nt.links.remove(lk)
                    nt.links.new(out_f, to_sock)
            count += 1
        if count:
            per_material[mat.name] = count
            made += count
    return {'materials': len(per_material), 'nodes': made, 'per_material': per_material}


# ------------------------------------------------------------------ 核心材质构建器
def _clear_tree(mat):
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = _new(nt, "ShaderNodeOutputMaterial", (900, 0))
    bsdf = _new(nt, "ShaderNodeBsdfPrincipled", (550, 0))
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return nt, bsdf, out


def _world_damage_mask(nt, pos, normal, is_leading=True, intensity=1.0):
    """按迎流走势（-Y 迎流前缘 + 局部集中叙事斑块，75% 保持干净）生成战损遮罩。"""
    _, wy, wz = _sep_xyz(nt, pos)
    _, ny, nz = _sep_xyz(nt, normal)
    # 沿 Y 轴拉长的迎流掠射噪波（低频定位焦点，避免满身发霉）
    streak_vec = _vec_mul(nt, pos, (0.55, 0.14, 0.55))
    n_macro = _noise(nt, streak_vec, scale=1.2, detail=6.0, rough=0.65)
    n_fine = _noise(nt, _vec_mul(nt, pos, (2.2, 0.35, 2.2)), scale=4.5, detail=8.0, rough=0.72)
    # 只保留最高 22% 峰值区间，确保 75%+ 干净服役面！
    m_patch = _mr(nt, n_macro, 0.56, 0.69, 0.0, 1.0)
    m_detail = _mr(nt, n_fine, 0.44, 0.66, 0.25, 1.0)
    mask = _math(nt, "MULTIPLY", m_patch, m_detail, clamp=True)
    if is_leading:
        # 偏重迎流朝前/朝上折面（ny < 0.15 或 nz > 0.35）
        front_bias = _mr(nt, ny, 0.35, -0.55, 0.35, 1.0)
        top_bias = _mr(nt, nz, -0.2, 0.85, 0.45, 1.0)
        dir_bias = _math(nt, "MAXIMUM", front_bias, top_bias, clamp=True)
        mask = _math(nt, "MULTIPLY", mask, dir_bias, clamp=True)
    return _math(nt, "MULTIPLY", mask, intensity, clamp=True)


def build_orange_mat(mat, damaged=False, decal_img=None, decal_bounds=None):
    """M_Orange（对标 08 m6_std 深度工业橙烤漆，含迎流走势分化、AO 缝脏、凸棱冷钢磨损、可选 A1.A 贴花与战损）。"""
    nt, bsdf, _ = _clear_tree(mat)
    geo = _new(nt, "ShaderNodeNewGeometry", (-1000, 0))
    tc = _new(nt, "ShaderNodeTexCoord", (-1000, -180))
    obj_info = _new(nt, "ShaderNodeObjectInfo", (-1000, 260))
    pos = tc.outputs["Object"]
    nor = tc.outputs["Normal"]
    nx, ny, nz = _sep_xyz(nt, nor)

    # 1. 基础工业橙 + 逐件微色差 + 上迎光微褪/下船腹深沉分化
    base_a = (0.375, 0.084, 0.023, 1.0)
    base_b = (0.432, 0.106, 0.031, 1.0)
    n_fade = _noise(nt, pos, scale=0.38, detail=4.0, rough=0.55)
    f_warm = _mr(nt, n_fade, 0.34, 0.66, 0.15, 0.85)
    col = _mix_col(nt, f_warm, base_a, base_b)

    # 逐件随机微色差 (±6%)
    piece_s = _mr(nt, obj_info.outputs["Random"], 0.0, 1.0, 0.94, 1.06)
    col = _cscale(nt, col, piece_s)

    # 朝上微褪 + 朝下偏深厚重
    up_fac = _mr(nt, nz, 0.25, 0.95, 1.0, 1.09)
    dn_fac = _mr(nt, nz, -0.95, -0.15, 0.78, 1.0)
    col = _cscale(nt, col, _math(nt, "MULTIPLY", up_fac, dn_fac))

    # 沿 Y 轴迎流微拉丝变化（克制收敛，严格对齐 08 m6_std 缎面质感，杜绝发霉云团感）
    flow_n = _noise(nt, _vec_mul(nt, pos, (1.6, 0.28, 1.6)), scale=2.4, detail=5.0, rough=0.58)
    flow_s = _mr(nt, flow_n, 0.34, 0.66, 0.96, 1.03)
    col = _cscale(nt, col, flow_s)

    # 可选 A1.A 侧视投影贴花（仅作用于 abs(nx) > 0.72 外立面，防侧面拉丝）
    if decal_img is not None and decal_bounds is not None:
        y0, y1, z0, z1 = decal_bounds
        wx, wy, wz = _sep_xyz(nt, pos)
        u = _mr(nt, wy, y0, y1, 0.0, 1.0, smooth=False)
        v = _mr(nt, wz, z0, z1, 0.0, 1.0, smooth=False)
        comb = _new(nt, "ShaderNodeCombineXYZ")
        _in(nt, comb.inputs["X"], u)
        _in(nt, comb.inputs["Y"], v)
        tex = _new(nt, "ShaderNodeTexImage", image=decal_img, extension="CLIP")
        _in(nt, tex.inputs["Vector"], comb.outputs["Vector"])
        side_m = _mr(nt, _math(nt, "ABSOLUTE", nx), 0.70, 0.88, 0.0, 1.0)
        decal_a = _math(nt, "MULTIPLY", tex.outputs["Alpha"], side_m, clamp=True)
        col = _mix_col(nt, decal_a, col, tex.outputs["Color"])

    # 2. AO 缝隙深暗积垢
    ao_ext = _ao(nt, 0.28, inside=False)
    grime_f = _mr(nt, ao_ext, 0.22, 0.88, 0.72, 0.0)
    col = _mix_col(nt, grime_f, col, _cscale(nt, col, 0.24))

    # 3. 凸棱冷钢磨损（AO inside * 高频噪波）
    ao_in = _ao(nt, 0.045, inside=True)
    n_chip = _noise(nt, pos, scale=6.5, detail=7.0, rough=0.68)
    edge_raw = _mr(nt, ao_in, 0.96, 0.56, 0.0, 1.0)
    chip_m = _math(nt, "MULTIPLY", edge_raw, _mr(nt, n_chip, 0.38, 0.64, 0.0, 0.78), clamp=True)
    steel_col = (0.34, 0.36, 0.40, 1.0)
    col = _mix_col(nt, chip_m, col, steel_col)

    # 粗糙度 & 金属度（对齐 08 缎面工业烤漆，避免高光斑块过跳）
    n_rough = _noise(nt, pos, scale=3.6, detail=5.0, rough=0.58)
    rough = _mr(nt, n_rough, 0.34, 0.66, 0.32, 0.48)
    rough = _mix_f(nt, grime_f, rough, 0.68)
    rough = _mix_f(nt, chip_m, rough, 0.24)
    metallic = _mix_f(nt, chip_m, 0.10, 0.92)

    # 4. 蒙皮微张力 + 烤漆细颗粒凹凸
    h_oil = _noise(nt, pos, scale=0.85, detail=3.0, rough=0.45)
    h_grain = _noise(nt, pos, scale=36.0, detail=6.0, rough=0.62)
    norm_out = _bump(nt, h_oil, 0.045, 0.004)
    norm_out = _bump(nt, h_grain, 0.16, 0.0008, norm_out)

    # 5. Stage E 战损叠加（三层剥漆：面漆→米灰底漆窄边→裸露冷钢 + 迎流烟熏）
    if damaged:
        dmg = _world_damage_mask(nt, pos, nor, is_leading=True, intensity=1.0)
        # 烟晕软边
        soot = _mr(nt, dmg, 0.06, 0.45, 0.0, 0.68)
        col = _mix_col(nt, soot, col, (0.025, 0.022, 0.020, 1.0))
        # 米灰底漆窄环
        primer = _mr(nt, dmg, 0.32, 0.52, 0.0, 0.85)
        col = _mix_col(nt, primer, col, (0.48, 0.45, 0.40, 1.0))
        # 深层冷钢刮痕/弹坑
        bare = _mr(nt, dmg, 0.50, 0.72, 0.0, 0.95)
        col = _mix_col(nt, bare, col, (0.30, 0.32, 0.36, 1.0))
        metallic = _mix_f(nt, bare, metallic, 0.94)
        rough = _mix_f(nt, soot, rough, 0.78)
        rough = _mix_f(nt, bare, rough, 0.26)
        norm_out = _bump(nt, bare, 0.55, 0.012, norm_out)

    _in(nt, bsdf.inputs["Base Color"], col)
    _in(nt, bsdf.inputs["Metallic"], metallic)
    _in(nt, bsdf.inputs["Roughness"], rough)
    if "Coat Weight" in bsdf.inputs:
        _in(nt, bsdf.inputs["Coat Weight"], 0.16)
        _in(nt, bsdf.inputs["Coat Roughness"], 0.24)
    _in(nt, bsdf.inputs["Normal"], norm_out)
    mat.diffuse_color = (0.45, 0.12, 0.035, 1.0)


def build_gunmetal_mat(mat, damaged=False, decal_img=None, decal_bounds=None, nozzle_heat=False, variant="armor_matte"):
    """深灰 5 级功能分化物理材质（全 Object 局部坐标，完美跟随 PIVOT_* 旋转）：
      - armor_matte     : 哑光深炭战术烤漆（背脊/上引擎领口/尾 A1.A 外甲，70% 留素）
      - truss_cast      : 铸钢/锻钢深结构骨架（TRS 桁架/FWD_core/挂架，沉稳负空间背景）
      - cargo_composite : 工业复合炭黑货箱（POD_cargo 1-3/腰箱，侧面凹框集装箱波纹压筋 + 非金属反差）
      - pipe_anodized   : 冷钛/阳极氧化管线（背脊 S 弯管/散热管/桁架管，提亮一档 + 轴向细腻拉丝）
      - skid_iron       : 底部重磨耗防滑黑铁（起落滑撬/U 护杠，底面航向擦痕 + 顶面防滑颗粒 + 强棱磨）
    """
    nt, bsdf, _ = _clear_tree(mat)
    geo = _new(nt, "ShaderNodeNewGeometry", (-1000, 0))
    tc = _new(nt, "ShaderNodeTexCoord", (-1000, -180))
    obj_info = _new(nt, "ShaderNodeObjectInfo", (-1000, 260))
    pos = tc.outputs["Object"]
    nor = tc.outputs["Normal"]
    nx, ny, nz = _sep_xyz(nt, nor)
    wx, wy, wz = _sep_xyz(nt, pos)

    if nozzle_heat:
        n_macro = _noise(nt, _vec_mul(nt, pos, (1.8, 0.35, 1.8)), scale=1.4, detail=5.0, rough=0.58)
        n_micro = _noise(nt, _vec_mul(nt, pos, (4.0, 0.45, 4.0)), scale=4.5, detail=6.0, rough=0.62)
        col_a, col_b = (0.072, 0.076, 0.086, 1.0), (0.104, 0.102, 0.098, 1.0)
        rough_range = (0.28, 0.50)
        metallic = 0.92
        bump_str, bump_dist = 0.14, 0.0008
    elif variant == "armor_matte":
        # 哑光深炭战术烤漆：大尺度 0.85 管色差/反光起伏，高频 16.0 只给微橘皮凹凸（杜绝颗粒噪点感）
        n_macro = _noise(nt, pos, scale=0.85, detail=4.0, rough=0.55)
        n_micro = _noise(nt, pos, scale=16.0, detail=5.0, rough=0.60)
        col_a, col_b = (0.092, 0.102, 0.118, 1.0), (0.128, 0.136, 0.150, 1.0)
        rough_range = (0.40, 0.58)
        metallic = 0.26
        bump_str, bump_dist = 0.08, 0.0005
    elif variant == "truss_cast":
        # 铸钢/锻钢深结构骨架：大尺度 1.4 管受光色阶，中高频 12.0 管铸造颗粒凹凸
        n_macro = _noise(nt, pos, scale=1.4, detail=5.0, rough=0.60)
        n_micro = _noise(nt, pos, scale=12.0, detail=6.0, rough=0.68)
        col_a, col_b = (0.050, 0.048, 0.046, 1.0), (0.078, 0.074, 0.070, 1.0)
        rough_range = (0.44, 0.66)
        metallic = 0.85
        bump_str, bump_dist = 0.20, 0.0012
    elif variant == "cargo_composite":
        # 重工烤漆合金货箱（去泥糊正弦波与粉感塑料味：深炭青钢缎面烤漆 + 轻微宏观光泽变化，冲压肋与箱门细节由 4K SDF 精确承担）
        n_macro = _noise(nt, pos, scale=0.75, detail=3.0, rough=0.50)
        n_micro = _noise(nt, pos, scale=18.0, detail=4.0, rough=0.55)
        col_a, col_b = (0.048, 0.056, 0.062, 1.0), (0.072, 0.080, 0.086, 1.0)
        rough_range = (0.34, 0.48)
        metallic = 0.56
        bump_str, bump_dist = 0.06, 0.0004
    elif variant == "pipe_anodized":
        # 冷钛/阳极氧化管线：大尺度 1.2 管受热/氧化明暗，沿管轴 3.2 细腻拉丝凹凸
        n_macro = _noise(nt, _vec_mul(nt, pos, (1.5, 0.25, 1.5)), scale=1.2, detail=4.0, rough=0.55)
        n_micro = _noise(nt, _vec_mul(nt, pos, (3.5, 0.28, 3.5)), scale=3.2, detail=5.0, rough=0.55)
        col_a, col_b = (0.155, 0.168, 0.188, 1.0), (0.228, 0.240, 0.258, 1.0)
        rough_range = (0.20, 0.36)
        metallic = 0.92
        bump_str, bump_dist = 0.10, 0.0006
    else:  # skid_iron
        # 底部重磨耗防滑黑铁：大尺度 1.5 管焦灰泥尘，中高频 10.0 管铁皮粗糙度
        n_macro = _noise(nt, pos, scale=1.5, detail=5.0, rough=0.62)
        n_micro = _noise(nt, pos, scale=10.0, detail=6.0, rough=0.68)
        col_a, col_b = (0.036, 0.038, 0.042, 1.0), (0.058, 0.060, 0.064, 1.0)
        rough_range = (0.34, 0.70)
        metallic = 0.78
        bump_str, bump_dist = 0.18, 0.0012

    f_b = _mr(nt, n_macro, 0.34, 0.66, 0.0, 1.0)
    col = _mix_col(nt, f_b, col_a, col_b)
    piece_s = _mr(nt, obj_info.outputs["Random"], 0.0, 1.0, 0.92, 1.08)
    col = _cscale(nt, col, piece_s)

    norm_out = _bump(nt, n_micro, bump_str, bump_dist)
    rough = _mr(nt, n_macro, 0.32, 0.68, rough_range[0], rough_range[1])

    # 货箱专属细节：底缘轻微装卸冷钢磨耗（冲压硬边肋条/角件/锁杆改由 4K SDF side_cargo 贴图精确呈现，告别发糊正弦波）
    if variant == "cargo_composite":
        bot_scuff = _math(nt, "MULTIPLY", _mr(nt, wz, -4.30, -3.75, 0.48, 0.0), _mr(nt, n_macro, 0.45, 0.70, 0.0, 1.0), clamp=True)
        col = _mix_col(nt, bot_scuff, col, (0.24, 0.26, 0.28, 1.0))
        metallic = _mix_f(nt, bot_scuff, metallic, 0.88)
        rough = _mix_f(nt, bot_scuff, rough, 0.26)

    # 起落滑撬专属细节：底面沿 Y 航向落地擦痕 + 顶面细颗粒防滑踏面
    if variant == "skid_iron":
        bot_m = _mr(nt, nz, -0.95, -0.55, 1.0, 0.0)
        n_scr = _noise(nt, _vec_mul(nt, pos, (4.0, 0.35, 2.0)), scale=3.2, detail=6.0, rough=0.65)
        scrape = _math(nt, "MULTIPLY", bot_m, _mr(nt, n_scr, 0.48, 0.72, 0.0, 0.9), clamp=True)
        col = _mix_col(nt, scrape, col, (0.34, 0.36, 0.40, 1.0))
        rough = _mix_f(nt, scrape, rough, 0.22)
        norm_out = _bump(nt, scrape, 0.28, 0.003, norm_out)
        top_m = _mr(nt, nz, 0.70, 0.95, 0.0, 1.0)
        n_grit = _noise(nt, pos, scale=18.0, detail=6.0, rough=0.70)
        norm_out = _bump(nt, _math(nt, "MULTIPLY", top_m, n_grit, clamp=True), 0.26, 0.002, norm_out)

    # 喷口专用：高温钛金属热回火蓝紫焦铜渐变 + 尾口碳黑烟熏
    if nozzle_heat:
        heat_t = _mr(nt, wy, 20.4, 22.8, 0.0, 1.0)
        ramp = _new(nt, "ShaderNodeValToRGB")
        cr = ramp.color_ramp
        cr.elements[0].position = 0.0
        cr.elements[0].color = (0.08, 0.08, 0.09, 1.0)
        cr.elements[1].position = 0.48
        cr.elements[1].color = (0.28, 0.16, 0.07, 1.0)
        e2 = cr.elements.new(0.76)
        e2.color = (0.12, 0.15, 0.34, 1.0)
        e3 = cr.elements.new(0.95)
        e3.color = (0.025, 0.025, 0.030, 1.0)
        _in(nt, ramp.inputs["Fac"], heat_t)
        col = _mix_col(nt, 0.78, col, ramp.outputs["Color"])

    # 可选尾舱 A1.A 贴花
    if decal_img is not None and decal_bounds is not None:
        y0, y1, z0, z1 = decal_bounds
        u = _mr(nt, wy, y0, y1, 0.0, 1.0, smooth=False)
        v = _mr(nt, wz, z0, z1, 0.0, 1.0, smooth=False)
        comb = _new(nt, "ShaderNodeCombineXYZ")
        _in(nt, comb.inputs["X"], u)
        _in(nt, comb.inputs["Y"], v)
        tex = _new(nt, "ShaderNodeTexImage", image=decal_img, extension="CLIP")
        _in(nt, tex.inputs["Vector"], comb.outputs["Vector"])
        side_m = _mr(nt, _math(nt, "ABSOLUTE", nx), 0.70, 0.88, 0.0, 1.0)
        decal_a = _math(nt, "MULTIPLY", tex.outputs["Alpha"], side_m, clamp=True)
        col = _mix_col(nt, decal_a, col, tex.outputs["Color"])

    # AO 缝脏 & 凸棱冷钢磨损
    ao_ext = _ao(nt, 0.22 if variant == "truss_cast" else 0.18, inside=False)
    grime_str = 0.82 if variant in ("truss_cast", "skid_iron") else 0.65
    grime_f = _mr(nt, ao_ext, 0.20, 0.85, grime_str, 0.0)
    col = _mix_col(nt, grime_f, col, _cscale(nt, col, 0.25))

    ao_in = _ao(nt, 0.026, inside=True)
    edge_str = 0.85 if variant == "skid_iron" else (0.55 if variant == "armor_matte" else 0.45)
    edge_m = _mr(nt, ao_in, 0.97, 0.56, 0.0, edge_str)
    edge_col = (0.34, 0.36, 0.40, 1.0) if variant in ("armor_matte", "skid_iron") else _cscale(nt, col, 1.9)
    col = _mix_col(nt, edge_m, col, edge_col)
    if variant == "armor_matte":
        metallic = _mix_f(nt, edge_m, metallic, 0.85)

    rough = _mix_f(nt, edge_m, rough, 0.24)
    rough = _mix_f(nt, grime_f, rough, 0.74)

    if damaged:
        dmg = _world_damage_mask(nt, pos, nor, is_leading=False, intensity=0.95)
        oil = _math(nt, "MULTIPLY", grime_f, _mr(nt, dmg, 0.12, 0.55, 0.0, 1.0), clamp=True)
        col = _mix_col(nt, oil, col, (0.014, 0.014, 0.016, 1.0))
        rough = _mix_f(nt, oil, rough, 0.09)
        scuff = _mr(nt, dmg, 0.45, 0.72, 0.0, 0.80)
        col = _mix_col(nt, scuff, col, (0.30, 0.32, 0.36, 1.0))
        rough = _mix_f(nt, scuff, rough, 0.24)
        norm_out = _bump(nt, scuff, 0.36, 0.005, norm_out)

    _in(nt, bsdf.inputs["Base Color"], col)
    _in(nt, bsdf.inputs["Metallic"], metallic)
    _in(nt, bsdf.inputs["Roughness"], rough)
    _in(nt, bsdf.inputs["Normal"], norm_out)
    mat.diffuse_color = col_b


def build_steel_mat(mat, damaged=False):
    """M_LabelGrey（裸钢、螺栓、作动连杆、进气唇环）。"""
    nt, bsdf, _ = _clear_tree(mat)
    tc = _new(nt, "ShaderNodeTexCoord", (-800, 0))
    pos = tc.outputs["Object"]
    n_b = _noise(nt, pos, scale=14.0, detail=6.0, rough=0.6)
    col = _mix_col(nt, _mr(nt, n_b, 0.34, 0.66, 0.0, 1.0), (0.36, 0.38, 0.42, 1.0), (0.48, 0.50, 0.54, 1.0))
    ao_ext = _ao(nt, 0.10, inside=False)
    grime = _mr(nt, ao_ext, 0.20, 0.85, 0.55 if not damaged else 0.75, 0.0)
    col = _mix_col(nt, grime, col, (0.08, 0.08, 0.09, 1.0))
    rough = _mr(nt, n_b, 0.34, 0.66, 0.16, 0.38)
    _in(nt, bsdf.inputs["Base Color"], col)
    _in(nt, bsdf.inputs["Metallic"], 0.94)
    _in(nt, bsdf.inputs["Roughness"], rough)
    _in(nt, bsdf.inputs["Normal"], _bump(nt, n_b, 0.14, 0.0007))
    mat.diffuse_color = (0.42, 0.44, 0.48, 1.0)


def build_black_mat(mat):
    """M_Black（深黑隔热腔体与缝底）。"""
    nt, bsdf, _ = _clear_tree(mat)
    tc = _new(nt, "ShaderNodeTexCoord", (-600, 0))
    n = _noise(nt, tc.outputs["Object"], scale=18.0, detail=5.0, rough=0.65)
    _in(nt, bsdf.inputs["Base Color"], (0.010, 0.010, 0.012, 1.0))
    _in(nt, bsdf.inputs["Metallic"], 0.0)
    _in(nt, bsdf.inputs["Roughness"], _mr(nt, n, 0.34, 0.66, 0.78, 0.94))
    for k in ("Specular IOR Level", "Specular"):
        if k in bsdf.inputs:
            _in(nt, bsdf.inputs[k], 0.08)
    _in(nt, bsdf.inputs["Normal"], _bump(nt, n, 0.08, 0.0005))
    mat.diffuse_color = (0.01, 0.01, 0.012, 1.0)


def build_glass_mat(mat, damaged=False):
    """M_Glass_Canopy（多层熏黑防弹装甲玻璃，透视舱内双座椅与发光仪表台）。"""
    nt, bsdf, _ = _clear_tree(mat)
    tc = _new(nt, "ShaderNodeTexCoord", (-600, 0))
    n = _noise(nt, tc.outputs["Object"], scale=3.5, detail=4.0, rough=0.55)
    _in(nt, bsdf.inputs["Base Color"], (0.07, 0.11, 0.14, 1.0))
    _in(nt, bsdf.inputs["Metallic"], 0.02)
    _in(nt, bsdf.inputs["Roughness"], _mr(nt, n, 0.34, 0.66, 0.03, 0.09 if not damaged else 0.16))
    if "IOR" in bsdf.inputs:
        _in(nt, bsdf.inputs["IOR"], 1.52)
    for k in ("Transmission Weight", "Transmission"):
        if k in bsdf.inputs:
            _in(nt, bsdf.inputs[k], 0.76)
    if "Alpha" in bsdf.inputs:
        _in(nt, bsdf.inputs["Alpha"], 0.34)
    if "Coat Weight" in bsdf.inputs:
        _in(nt, bsdf.inputs["Coat Weight"], 0.65)
        _in(nt, bsdf.inputs["Coat Roughness"], 0.04)
    mat.diffuse_color = (0.08, 0.12, 0.15, 0.35)


def build_emissive_core_mat(mat):
    """M_Emissive_Core（高能等离子核、探照灯透镜与舱内 HUD 发光）。"""
    nt, bsdf, _ = _clear_tree(mat)
    tc = _new(nt, "ShaderNodeTexCoord", (-600, 0))
    n = _noise(nt, tc.outputs["Object"], scale=6.0, detail=5.0, rough=0.6)
    ec = _mix_col(nt, _mr(nt, n, 0.34, 0.66, 0.0, 1.0), (0.18, 0.76, 1.0, 1.0), (0.78, 0.96, 1.0, 1.0))
    _in(nt, bsdf.inputs["Base Color"], (0.30, 0.85, 1.0, 1.0))
    _in(nt, bsdf.inputs["Roughness"], 0.15)
    if "Emission Color" in bsdf.inputs:
        _in(nt, bsdf.inputs["Emission Color"], ec)
    if "Emission Strength" in bsdf.inputs:
        _in(nt, bsdf.inputs["Emission Strength"], 26.0)
    mat.diffuse_color = (0.25, 0.85, 1.0, 1.0)


def build_redlamp_mat(mat):
    nt, bsdf, _ = _clear_tree(mat)
    _in(nt, bsdf.inputs["Base Color"], (0.60, 0.02, 0.012, 1.0))
    _in(nt, bsdf.inputs["Roughness"], 0.18)
    if "Emission Color" in bsdf.inputs:
        _in(nt, bsdf.inputs["Emission Color"], (1.0, 0.05, 0.02, 1.0))
    if "Emission Strength" in bsdf.inputs:
        _in(nt, bsdf.inputs["Emission Strength"], 8.0)
    mat.diffuse_color = (0.85, 0.06, 0.04, 1.0)


# ------------------------------------------------------------------ 科幻引擎双层体积等离子喷焰（独立可开关集合）
def _make_plume_core_mat():
    name = "M_FX_Plasma_Core"
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = _new(nt, "ShaderNodeOutputMaterial", (700, 0))
    mix_sh = _new(nt, "ShaderNodeMixShader", (460, 0))
    transp = _new(nt, "ShaderNodeBsdfTransparent", (200, 120))
    emit = _new(nt, "ShaderNodeEmission", (200, -80))

    tc = _new(nt, "ShaderNodeTexCoord", (-700, 0))
    gx, gy, gz = _sep_xyz(nt, tc.outputs["Generated"])
    # Generated Z: 0 = 喷口根部, 1 = 尾焰尖端
    n_turb = _noise(nt, _vec_mul(nt, tc.outputs["Object"], (2.5, 2.5, 0.55)), scale=2.6, detail=6.0, rough=0.65)
    t_dist = _math(nt, "ADD", gz, _mr(nt, n_turb, 0.34, 0.66, -0.14, 0.14), clamp=True)

    ramp = _new(nt, "ShaderNodeValToRGB", (-100, -60))
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (0.95, 0.99, 1.0, 1.0)     # 白热核心
    cr.elements[1].position = 0.38
    cr.elements[1].color = (0.14, 0.78, 1.0, 1.0)     # 电光青蓝
    e2 = cr.elements.new(0.85)
    e2.color = (0.04, 0.22, 0.85, 1.0)                # 深蓝尾段
    _in(nt, ramp.inputs["Fac"], t_dist)

    # 沿喷射方向平滑渐隐（根部实、尖端全透明）+ 边缘菲涅耳软化
    lw = _new(nt, "ShaderNodeLayerWeight", (-280, 180))
    lw.inputs["Blend"].default_value = 0.35
    edge_soft = _mr(nt, lw.outputs["Facing"], 0.0, 0.72, 1.0, 0.0)
    len_fade = _mr(nt, t_dist, 0.0, 0.96, 1.0, 0.0)
    alpha = _math(nt, "MULTIPLY", len_fade, edge_soft, clamp=True)

    _in(nt, emit.inputs["Color"], ramp.outputs["Color"])
    _in(nt, emit.inputs["Strength"], _mr(nt, len_fade, 0.0, 1.0, 0.0, 34.0))
    nt.links.new(alpha, mix_sh.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    m.diffuse_color = (0.20, 0.80, 1.0, 0.25)
    return m


def _make_plume_vol_mat():
    name = "M_FX_Plasma_Volume"
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = _new(nt, "ShaderNodeOutputMaterial", (700, 0))
    vol = _new(nt, "ShaderNodeVolumePrincipled", (380, 0))

    tc = _new(nt, "ShaderNodeTexCoord", (-700, 0))
    gx, gy, gz = _sep_xyz(nt, tc.outputs["Generated"])
    # 径向距离（相对 Generated 中心 0.5, 0.5）
    dx = _math(nt, "SUBTRACT", gx, 0.5)
    dy = _math(nt, "SUBTRACT", gy, 0.5)
    r2 = _math(nt, "ADD", _math(nt, "MULTIPLY", dx, dx), _math(nt, "MULTIPLY", dy, dy))
    r_fade = _mr(nt, r2, 0.0, 0.22, 1.0, 0.0)
    z_fade = _mr(nt, gz, 0.0, 0.95, 1.0, 0.0)

    n_wisp = _noise(nt, _vec_mul(nt, tc.outputs["Object"], (2.2, 2.2, 0.35)), scale=1.8, detail=5.0, rough=0.62)
    wisp = _mr(nt, n_wisp, 0.36, 0.66, 0.20, 1.0)
    env = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", r_fade, z_fade), wisp, clamp=True)

    _in(nt, vol.inputs["Color"], (0.14, 0.65, 1.0, 1.0))
    _in(nt, vol.inputs["Density"], _math(nt, "MULTIPLY", env, 0.22))
    _in(nt, vol.inputs["Emission Color"], (0.16, 0.72, 1.0, 1.0))
    _in(nt, vol.inputs["Emission Strength"], _math(nt, "MULTIPLY", env, 4.8))
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    m.diffuse_color = (0.15, 0.65, 1.0, 0.12)
    return m


def build_thruster_plumes(scene):
    """在独立集合 FX_THRUSTER_PLUMES 中创建 6 组双层科幻喷焰（一键可隐藏开关，绝不污染正式船体网格）。"""
    old = bpy.data.collections.get("FX_THRUSTER_PLUMES")
    if old is not None:
        for ob in list(old.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.collections.remove(old)

    col = bpy.data.collections.new("FX_THRUSTER_PLUMES")
    scene.collection.children.link(col)
    m_core = _make_plume_core_mat()
    m_vol = _make_plume_vol_mat()

    # 3 组右舷喷口中心与尺寸（左侧通过 sx=-1 对称镜像）：
    # (tag, (x, y, z), rx, rz, length, roll_deg)
    specs = [
        ("upper", (4.85, 22.35, 4.70), 0.72, 0.72, 7.8, 28.0),
        ("lower", (4.70, 20.55, -3.15), 0.62, 0.62, 6.4, -28.0),
        ("aft",   (7.48, 22.85, -0.15), 0.65, 2.25, 8.6, 0.0),
    ]

    created = []
    for side_tag, sx in (("R", 1.0), ("L", -1.0)):
        for tag, (px, py, pz), rx, rz, length, roll_deg in specs:
            for layer, scale_r, scale_l, mat in (("core", 0.72, 0.76, m_core), ("vol", 1.18, 1.0, m_vol)):
                bpy.ops.mesh.primitive_cone_add(
                    vertices=24,
                    radius1=1.0,
                    radius2=0.14 if layer == "core" else 0.36,
                    depth=1.0,
                    location=(0.0, 0.0, 0.5),
                )
                ob = bpy.context.active_object
                ob.name = f"FX_plume_{tag}_{side_tag}_{layer}"
                # 把局部原点移到喷口根部 (z=0)，再旋转让局部 +Z 指向船尾 +Y
                for v in ob.data.vertices:
                    v.co.z += 0.5
                    v.co.x *= rx * scale_r
                    v.co.y *= rz * scale_r
                    v.co.z *= length * scale_l
                ob.location = (px * sx, py, pz)
                # 局部 +Z 旋转 -90° 绕 X 轴即指向世界 +Y；绕 Y 轴 roll 对齐 X 型倾角
                ob.rotation_euler = Euler((-math.pi * 0.5, math.radians(roll_deg * sx), 0.0), "XYZ")
                ob.data.materials.clear()
                ob.data.materials.append(mat)
                ob.display_type = "WIRE" if layer == "vol" else "SOLID"
                for c in list(ob.users_collection):
                    c.objects.unlink(ob)
                col.objects.link(ob)
                created.append(ob.name)
    return created


def setup_compositor_glow(scene):
    """开启 Cycles 合成器 Fog Glow 镜头辉光（让喷口等离子核与探照灯自然泛光）。"""
    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()
    rl = _new(nt, "CompositorNodeRLayers", (-300, 0))
    glare = _new(nt, "CompositorNodeGlare", (60, 0))
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    # Blender 4.5 LTS 合成器 Glare 参数迁移至输入接口（旧属性 threshold/mix 不再生效）
    if "Threshold" in glare.inputs:
        glare.inputs["Threshold"].default_value = 4.5
        glare.inputs["Strength"].default_value = 0.28
        glare.inputs["Size"].default_value = 0.35
    else:
        glare.threshold = 4.5
        glare.size = 6
        glare.mix = -0.35
    comp = _new(nt, "CompositorNodeComposite", (380, 0))
    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    nt.links.new(glare.outputs["Image"], comp.inputs["Image"])


def apply_dark_grey_differentiation(damaged=False):
    """按构件功能将全船深灰（M_Gunmetal 及同类槽）分化为 5 级独立工业材质（可原地热更，不触碰动画关键帧）。"""
    m_armor = bpy.data.materials.get("M_Dark_Armor_Matte") or bpy.data.materials.new("M_Dark_Armor_Matte")
    build_gunmetal_mat(m_armor, damaged=damaged, variant="armor_matte")

    m_truss = bpy.data.materials.get("M_Truss_Cast_Steel") or bpy.data.materials.new("M_Truss_Cast_Steel")
    build_gunmetal_mat(m_truss, damaged=damaged, variant="truss_cast")

    m_cargo = bpy.data.materials.get("M_Cargo_Composite") or bpy.data.materials.new("M_Cargo_Composite")
    build_gunmetal_mat(m_cargo, damaged=damaged, variant="cargo_composite")

    m_pipe = bpy.data.materials.get("M_Pipe_Anodized") or bpy.data.materials.new("M_Pipe_Anodized")
    build_gunmetal_mat(m_pipe, damaged=damaged, variant="pipe_anodized")

    m_skid = bpy.data.materials.get("M_Skid_Weathered_Iron") or bpy.data.materials.new("M_Skid_Weathered_Iron")
    build_gunmetal_mat(m_skid, damaged=damaged, variant="skid_iron")

    # 同步刷新 M_Gunmetal 与 M_Gunmetal_ENG_A1A 底材为哑光深炭战术装甲烤漆
    m_gun = bpy.data.materials.get("M_Gunmetal")
    if m_gun:
        build_gunmetal_mat(m_gun, damaged=damaged, variant="armor_matte")
    m_gun_a1a = bpy.data.materials.get("M_Gunmetal_ENG_A1A")
    if m_gun_a1a:
        decals = generate_a1a_decals()
        img_aft = _load_packed_image(decals["aft_a1a"], "sRGB")
        build_gunmetal_mat(m_gun_a1a, damaged=damaged, decal_img=img_aft, decal_bounds=(13.70, 20.55, -3.25, -0.75), variant="armor_matte")

    pipe_names = {
        "SPD_S1_01", "SPD_S2_01", "SPD_S3_01", "SPD_C0_C1_C2_01", "SPD_rad_tubes_01",
        "TRS_pipes_01", "ENG_pipes_01", "LDG_struts_01",
    }
    cargo_names = {
        "POD_cargo_01", "POD_cargo_02", "POD_cargo_03", "POD_waist_upper_01",
        "POD_waist_blocks_01", "DUC_intake_01", "ENG_front_ducts_01",
    }
    skid_names = {
        "LDG_skid_01", "LDG_guard_bar_01", "LDG_core_01", "LDG_upper_shelf_01", "LDG_belly_rails_01",
    }
    truss_prefixes = ("TRS_", "FWD_core_", "FWD_ring_frames", "FWD_waist_truss", "ENG_pylon", "POD_mounts", "POD_a1a_mounts", "POD_waist_mounts", "SPD_ledge", "SPD_aft_underframe")
    dark_slots = {"M_Gunmetal", "M_Dark_Armor_Matte", "M_Truss_Cast_Steel", "M_Cargo_Composite", "M_Pipe_Anodized", "M_Skid_Weathered_Iron"}

    counts = {"armor_matte": 0, "truss_cast": 0, "cargo_composite": 0, "pipe_anodized": 0, "skid_iron": 0}
    for ob in bpy.data.objects:
        if ob.type != "MESH" or ob.name.startswith(("MID_", "FX_", "REF_")):
            continue
        if ob.name in {"ENG_upper_nozzle_01", "ENG_lower_nozzle_01", "ENG_aft_nozzle_01", "ENG_aft_collar_01", "ENG_pod_lower_01"}:
            continue
        if ob.name in pipe_names:
            target, key = m_pipe, "pipe_anodized"
        elif ob.name in cargo_names:
            target, key = m_cargo, "cargo_composite"
        elif ob.name in skid_names:
            target, key = m_skid, "skid_iron"
        elif ob.name.startswith(truss_prefixes):
            target, key = m_truss, "truss_cast"
        else:
            target, key = m_armor, "armor_matte"
        for slot in ob.material_slots:
            if slot.material and slot.material.name in dark_slots:
                slot.material = target
                counts[key] += 1
    # F2 / D052：:737-739 会重建 M_Gunmetal_ENG_A1A，末尾统一接左舷 port 图
    counts["portflip"] = apply_port_text_flip()
    return counts


def _inject_ortho_detail_layer(
    nt, bsdf, relief_img, col_img, decal_img, bounds,
    axis="TOP_XY", bump_str=0.88, bump_dist=0.036, logo_r_img=None,
    emissive_img=None, emissive_strength=7.5,
):
    """将 4K SDF 2.5D 表面工程细节贴图（Relief R=Height/G=AO/B=Curv + Col RGBA + Decal RGBA + 可选单侧 Logo）
    无损叠加到已有 Principled BSDF 上。全 Object-Space 坐标，完美跟随 PIVOT_* 旋转，且自动越界裁切归零。
    """
    tc = _new(nt, "ShaderNodeTexCoord", (-1200, -520))
    pos = tc.outputs["Object"]
    nor = tc.outputs["Normal"]
    wx, wy, wz = _sep_xyz(nt, pos)
    nx, ny, nz = _sep_xyz(nt, nor)

    if axis == "TOP_XY":
        y0, y1, x0, x1 = bounds
        u = _mr(nt, wy, y0, y1, 0.0, 1.0, smooth=False)
        # 右手系俯视（+Z 朝向观察者、船头 -Y 在左、船尾 +Y 在右）：-X 在上 (V=1)、+X 在下 (V=0)
        v = _mr(nt, wx, x0, x1, 1.0, 0.0, smooth=False)
        face_mask = _mr(nt, nz, 0.25, 0.58, 0.0, 1.0)
        right_only_mask = face_mask
    else:  # SIDE_YZ
        y0, y1, z0, z1 = bounds
        u = _mr(nt, wy, y0, y1, 0.0, 1.0, smooth=False)
        v = _mr(nt, wz, z0, z1, 0.0, 1.0, smooth=False)
        face_mask = _mr(nt, _math(nt, "ABSOLUTE", nx), 0.65, 0.85, 0.0, 1.0)
        # 单侧右舷 (+X) 专属遮罩，确保不对称 Logo 仅显示在右舷一侧
        right_only_mask = _mr(nt, nx, 0.65, 0.85, 0.0, 1.0)

    comb = _new(nt, "ShaderNodeCombineXYZ", (-920, -520))
    _in(nt, comb.inputs["X"], u)
    _in(nt, comb.inputs["Y"], v)
    uv = comb.outputs["Vector"]

    def _get_cur(sock_name, default_val):
        sock = bsdf.inputs[sock_name]
        if sock.is_linked:
            src = sock.links[0].from_socket
            nt.links.remove(sock.links[0])
            return src
        return default_val

    cur_col = _get_cur("Base Color", tuple(bsdf.inputs["Base Color"].default_value))
    cur_met = _get_cur("Metallic", bsdf.inputs["Metallic"].default_value)
    cur_rgh = _get_cur("Roughness", bsdf.inputs["Roughness"].default_value)
    cur_nor = _get_cur("Normal", None)

    # 1. Relief 三通道（R=Height, G=AO, B=Curvature），用 Alpha 自动屏蔽越界 CLIP 区域
    if relief_img is not None:
        t_rel = _new(nt, "ShaderNodeTexImage", (-680, -420), image=relief_img, extension="CLIP")
        _in(nt, t_rel.inputs["Vector"], uv)
        rel_mask = _math(nt, "MULTIPLY", face_mask, t_rel.outputs["Alpha"], clamp=True)
        sep = _new(nt, "ShaderNodeSeparateColor", (-400, -420))
        _in(nt, sep.inputs["Color"], t_rel.outputs["Color"])
        h_val, ao_val, curv_val = sep.outputs["Red"], sep.outputs["Green"], sep.outputs["Blue"]

        h_masked = _mix_f(nt, rel_mask, 0.5, h_val)
        cur_nor = _bump(nt, h_masked, bump_str, bump_dist, cur_nor)

        ao_fac = _mix_f(nt, rel_mask, 1.0, _mix_f(nt, 0.85, 1.0, ao_val))
        cur_col = _cscale(nt, cur_col, ao_fac)
        ao_dirty = _math(nt, "MULTIPLY", rel_mask, _math(nt, "SUBTRACT", 1.0, ao_val, clamp=True), clamp=True)
        cur_rgh = _mix_f(nt, _math(nt, "MULTIPLY", ao_dirty, 0.65, clamp=True), cur_rgh, 0.78)

        curv_m = _math(nt, "MULTIPLY", rel_mask, _math(nt, "MULTIPLY", curv_val, 0.68, clamp=True), clamp=True)
        cur_col = _mix_col(nt, curv_m, cur_col, (0.34, 0.36, 0.40, 1.0))
        cur_met = _mix_f(nt, curv_m, cur_met, 0.90)
        cur_rgh = _mix_f(nt, curv_m, cur_rgh, 0.24)

    # 2. PanelColor 逐块微色差与深凹金属槽底
    if col_img is not None:
        t_col = _new(nt, "ShaderNodeTexImage", (-680, -680), image=col_img, extension="CLIP")
        _in(nt, t_col.inputs["Vector"], uv)
        col_a = _math(nt, "MULTIPLY", t_col.outputs["Alpha"], face_mask, clamp=True)
        cur_col = _mix_col(nt, col_a, cur_col, t_col.outputs["Color"])

    # 3. TechDecal 双侧工业丝印
    if decal_img is not None:
        t_dec = _new(nt, "ShaderNodeTexImage", (-680, -940), image=decal_img, extension="CLIP")
        _in(nt, t_dec.inputs["Vector"], uv)
        dec_a = _math(nt, "MULTIPLY", t_dec.outputs["Alpha"], face_mask, clamp=True)
        cur_col = _mix_col(nt, dec_a, cur_col, t_dec.outputs["Color"])
        cur_rgh = _mix_f(nt, dec_a, cur_rgh, 0.46)

    # 4. 可选单侧右舷专属不对称 Logo（仅 +X 侧显示，不镜像）
    if logo_r_img is not None:
        t_log = _new(nt, "ShaderNodeTexImage", (-680, -1200), image=logo_r_img, extension="CLIP")
        _in(nt, t_log.inputs["Vector"], uv)
        log_a = _math(nt, "MULTIPLY", t_log.outputs["Alpha"], right_only_mask, clamp=True)
        cur_col = _mix_col(nt, log_a, cur_col, t_log.outputs["Color"])
        cur_rgh = _mix_f(nt, log_a, cur_rgh, 0.42)

    # 5. 可选轨道 B 4K 嵌槽自发光微光层（与 45° SDF 凹缝/斜百叶像素级重合，支持多层叠加不覆盖）
    if emissive_img is not None and "Emission Color" in bsdf.inputs:
        t_em = _new(nt, "ShaderNodeTexImage", (-680, -1460), image=emissive_img, extension="CLIP")
        _in(nt, t_em.inputs["Vector"], uv)
        em_mask = _math(nt, "MULTIPLY", face_mask, t_em.outputs["Alpha"], clamp=True)
        em_scaled = _cscale(nt, t_em.outputs["Color"], _math(nt, "MULTIPLY", em_mask, emissive_strength))
        sock_ec = bsdf.inputs["Emission Color"]
        if sock_ec.is_linked:
            prev_ec = sock_ec.links[0].from_socket
            nt.links.remove(sock_ec.links[0])
            add_ec = _new(nt, "ShaderNodeVectorMath", (-240, -1460), operation="ADD")
            _in(nt, add_ec.inputs[0], prev_ec)
            _in(nt, add_ec.inputs[1], em_scaled)
            _in(nt, sock_ec, add_ec.outputs[0])
        else:
            _in(nt, sock_ec, em_scaled)
        _in(nt, bsdf.inputs["Emission Strength"], 1.0)

    _in(nt, bsdf.inputs["Base Color"], cur_col)
    _in(nt, bsdf.inputs["Metallic"], cur_met)
    _in(nt, bsdf.inputs["Roughness"], cur_rgh)
    if cur_nor is not None:
        _in(nt, bsdf.inputs["Normal"], cur_nor)


def _reload_packed_image(path, colorspace="sRGB"):
    """彻底移除旧同名缓存图后从磁盘全新载入并 pack()，100% 杜绝旧 packed 缓存残留或 [0, 0] 空图。"""
    if not os.path.isfile(path):
        return None
    name = os.path.basename(path)
    for old in list(bpy.data.images):
        if old.name == name or old.name.startswith(name + "."):
            bpy.data.images.remove(old, do_unlink=True)
    img = bpy.data.images.load(path, check_existing=False)
    img.name = name
    _ = img.size[0]
    img.colorspace_settings.name = colorspace
    if img.size[0] > 0 and img.size[1] > 0:
        try:
            img.pack()
        except Exception:
            pass
    return img


def _load_detail_set(prefix):
    return (
        _reload_packed_image(os.path.join(TEX_DIR, f"{prefix}_relief.png"), "Non-Color"),
        _reload_packed_image(os.path.join(TEX_DIR, f"{prefix}_col.png"), "sRGB"),
        _reload_packed_image(os.path.join(TEX_DIR, f"{prefix}_decal.png"), "sRGB"),
    )


def apply_top_detail_maps(damaged=False):
    """全船 5 大区域 4K 2.5D 表面工程细节总接入器（顶视 top_fwd/top_spd + 侧视 side_fwd_pod/side_cargo/side_eng）。
    支持在 GUI 中原地无损热更，100% 保留手 K 动画与 MID_08 标杆。
    """
    stats = {
        "fwd_top_slots": 0, "spd_top_slots": 0,
        "pod_a1a_slots": 0, "cargo_slots": 0,
        "eng_upper_orange_slots": 0, "eng_dark_side_slots": 0,
    }
    decals = generate_a1a_decals()
    img_fwd_a1a = _load_packed_image(decals["fwd_a1a"], "sRGB")
    img_aft_a1a = _load_packed_image(decals["aft_a1a"], "sRGB")

    fwd_top = _load_detail_set("top_fwd")
    spd_top = _load_detail_set("top_spd")
    side_fwd_pod = _load_detail_set("side_fwd_pod")
    side_cargo = _load_detail_set("side_cargo")
    side_eng = _load_detail_set("side_eng")
    side_eng_logo_r = _reload_packed_image(os.path.join(TEX_DIR, "side_eng_logo_r.png"), "sRGB")
    fwd_top_em = _reload_packed_image(os.path.join(TEX_DIR, "top_fwd_emissive.png"), "sRGB")
    spd_top_em = _reload_packed_image(os.path.join(TEX_DIR, "top_spd_emissive.png"), "sRGB")
    side_fwd_pod_em = _reload_packed_image(os.path.join(TEX_DIR, "side_fwd_pod_emissive.png"), "sRGB")

    # 1. FWD 橙甲（顶面 top_fwd + 翼肩侧壁 side_fwd_pod 双正交无冲突叠加 + 45° 嵌槽自发光）
    if any(fwd_top) or any(side_fwd_pod):
        m_fwd = bpy.data.materials.get("M_Orange_FwdTop") or bpy.data.materials.new("M_Orange_FwdTop")
        build_orange_mat(m_fwd, damaged=damaged)
        bsdf = next(n for n in m_fwd.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        if any(fwd_top):
            _inject_ortho_detail_layer(
                m_fwd.node_tree, bsdf, *fwd_top,
                bounds=(-23.0, 8.4, -6.8, 6.8), axis="TOP_XY", bump_str=0.88, bump_dist=0.036,
                emissive_img=fwd_top_em, emissive_strength=7.5,
            )
        if any(side_fwd_pod):
            _inject_ortho_detail_layer(
                m_fwd.node_tree, bsdf, *side_fwd_pod,
                bounds=(-17.5, -5.0, -3.5, 5.2), axis="SIDE_YZ", bump_str=0.88, bump_dist=0.036,
                emissive_img=side_fwd_pod_em, emissive_strength=9.0,
            )
        for ob in bpy.data.objects:
            if ob.type == "MESH" and ob.name.startswith("FWD_"):
                for slot in ob.material_slots:
                    if slot.material and slot.material.name in ("M_Orange", "M_Orange_FwdTop"):
                        slot.material = m_fwd
                        stats["fwd_top_slots"] += 1

    # 2. SPD 中轴背脊顶甲（top_spd + 局部 45° 短槽微光）
    if any(spd_top):
        m_spd = bpy.data.materials.get("M_Dark_Armor_SpdTop") or bpy.data.materials.new("M_Dark_Armor_SpdTop")
        build_gunmetal_mat(m_spd, damaged=damaged, variant="armor_matte")
        bsdf = next(n for n in m_spd.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        _inject_ortho_detail_layer(
            m_spd.node_tree, bsdf, *spd_top,
            bounds=(-11.5, 22.0, -4.2, 4.2), axis="TOP_XY", bump_str=0.90, bump_dist=0.038,
            emissive_img=spd_top_em, emissive_strength=7.0,
        )
        for ob in bpy.data.objects:
            if ob.type == "MESH" and ob.name.startswith("SPD_"):
                for slot in ob.material_slots:
                    if slot.material and slot.material.name in ("M_Dark_Armor_Matte", "M_Gunmetal", "M_Dark_Armor_SpdTop"):
                        slot.material = m_spd
                        stats["spd_top_slots"] += 1

    # 3. POD_a1a 前橙舱（保留 A1.A 丝印 + 叠加 side_fwd_pod 45°硬折线细节）
    if any(side_fwd_pod):
        m_pod = bpy.data.materials.get("M_Orange_POD_A1A") or bpy.data.materials.new("M_Orange_POD_A1A")
        build_orange_mat(m_pod, damaged=damaged, decal_img=img_fwd_a1a, decal_bounds=(-15.95, -9.90, -3.00, 2.65))
        bsdf = next(n for n in m_pod.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        _inject_ortho_detail_layer(
            m_pod.node_tree, bsdf, *side_fwd_pod,
            bounds=(-17.5, -5.0, -3.5, 5.2), axis="SIDE_YZ", bump_str=0.88, bump_dist=0.036,
        )
        for ob in bpy.data.objects:
            if ob.type == "MESH" and ob.name.startswith("POD_a1a"):
                for slot in ob.material_slots:
                    if slot.material and slot.material.name in ("M_Orange", "M_Orange_POD_A1A"):
                        slot.material = m_pod
                        stats["pod_a1a_slots"] += 1

    # 4. POD_cargo & POD_waist_upper 烤漆合金货箱（去糊波纹 + 4K SDF 硬边冲压集装箱细节）
    if any(side_cargo):
        m_cargo_pro = bpy.data.materials.get("M_Cargo_Container") or bpy.data.materials.new("M_Cargo_Container")
        build_gunmetal_mat(m_cargo_pro, damaged=damaged, variant="cargo_composite")
        bsdf = next(n for n in m_cargo_pro.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        _inject_ortho_detail_layer(
            m_cargo_pro.node_tree, bsdf, *side_cargo,
            bounds=(-10.0, 1.6, -4.5, 3.4), axis="SIDE_YZ", bump_str=0.92, bump_dist=0.040,
        )
        cargo_targets = {"POD_cargo_01", "POD_cargo_02", "POD_cargo_03", "POD_waist_upper_01", "POD_waist_blocks_01"}
        for ob in bpy.data.objects:
            if ob.type == "MESH" and ob.name in cargo_targets:
                for slot in ob.material_slots:
                    if slot.material and slot.material.name in ("M_Cargo_Composite", "M_Cargo_Container", "M_Dark_Armor_Matte", "M_Gunmetal"):
                        slot.material = m_cargo_pro
                        stats["cargo_slots"] += 1

    # 5. ENG_upper（橙舱 + 深灰领口）与 ENG_pod（上下暗甲 + 单侧右舷 Logo 4）
    if any(side_eng):
        m_eng_or = bpy.data.materials.get("M_Orange_EngUpper") or bpy.data.materials.new("M_Orange_EngUpper")
        build_orange_mat(m_eng_or, damaged=damaged)
        bsdf_eo = next(n for n in m_eng_or.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        _inject_ortho_detail_layer(
            m_eng_or.node_tree, bsdf_eo, *side_eng,
            bounds=(10.2, 23.2, -3.5, 7.0), axis="SIDE_YZ", bump_str=0.88, bump_dist=0.036,
            logo_r_img=side_eng_logo_r,
        )

        m_eng_dk = bpy.data.materials.get("M_Dark_Armor_EngSide") or bpy.data.materials.new("M_Dark_Armor_EngSide")
        build_gunmetal_mat(m_eng_dk, damaged=damaged, variant="armor_matte")
        bsdf_ed = next(n for n in m_eng_dk.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        _inject_ortho_detail_layer(
            m_eng_dk.node_tree, bsdf_ed, *side_eng,
            bounds=(10.2, 23.2, -3.5, 7.0), axis="SIDE_YZ", bump_str=0.90, bump_dist=0.038,
        )

        # 尾暗下舱 ENG_pod_lower_01 保留 A1.A 丝印并叠加 side_eng 45°折线
        m_gun_a1a = bpy.data.materials.get("M_Gunmetal_ENG_A1A") or bpy.data.materials.new("M_Gunmetal_ENG_A1A")
        build_gunmetal_mat(m_gun_a1a, damaged=damaged, decal_img=img_aft_a1a, decal_bounds=(13.70, 20.55, -3.25, -0.75), variant="armor_matte")
        bsdf_ga = next(n for n in m_gun_a1a.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        _inject_ortho_detail_layer(
            m_gun_a1a.node_tree, bsdf_ga, *side_eng,
            bounds=(10.2, 23.2, -3.5, 7.0), axis="SIDE_YZ", bump_str=0.90, bump_dist=0.038,
        )

        for ob in bpy.data.objects:
            if ob.type != "MESH":
                continue
            if ob.name.startswith("ENG_upper"):
                for slot in ob.material_slots:
                    if not slot.material:
                        continue
                    if slot.material.name in ("M_Orange", "M_Orange_EngUpper"):
                        slot.material = m_eng_or
                        stats["eng_upper_orange_slots"] += 1
                    elif slot.material.name in ("M_Dark_Armor_Matte", "M_Gunmetal", "M_Dark_Armor_EngSide"):
                        slot.material = m_eng_dk
                        stats["eng_dark_side_slots"] += 1
            elif ob.name == "ENG_pod_upper_01":
                for slot in ob.material_slots:
                    if slot.material and slot.material.name in ("M_Dark_Armor_Matte", "M_Gunmetal", "M_Dark_Armor_EngSide"):
                        slot.material = m_eng_dk
                        stats["eng_dark_side_slots"] += 1
            elif ob.name == "ENG_pod_lower_01":
                for slot in ob.material_slots:
                    if slot.material and slot.material.name in ("M_Dark_Armor_Matte", "M_Gunmetal", "M_Gunmetal_ENG_A1A"):
                        slot.material = m_gun_a1a
                        stats["eng_dark_side_slots"] += 1

    # F2 / D052：本函数重建了 5 大区材质，末尾必须重新接左舷 port 图
    stats["portflip"] = apply_port_text_flip()
    return stats


def fix_mid08_mirror_normals():
    """D049: 修复预烘焙 MID08_* 材质在左舷 (-X) 镜像面上 out_mask=MapRange(Normal.X, 0.25..0.50) 归零问题。"""
    mirror_obj = bpy.data.objects.get("MIRROR_ORIGIN_X0")
    patched = 0
    for mat in bpy.data.materials:
        if not (mat.name.startswith("MID08_") and mat.use_nodes and mat.node_tree):
            continue
        nt = mat.node_tree
        for n in list(nt.nodes):
            if n.type != "MAP_RANGE" or not n.inputs[0].is_linked:
                continue
            if abs(n.inputs[1].default_value - 0.25) > 0.02 or abs(n.inputs[2].default_value - 0.50) > 0.02:
                continue
            src_sock = n.inputs[0].links[0].from_socket
            nsep = src_sock.node
            if nsep.type != "SEPXYZ" or src_sock.name != "X" or not nsep.inputs[0].is_linked:
                continue
            norm_src = nsep.inputs[0].links[0].from_socket
            if norm_src.name != "Normal":
                continue
            # 若原法线来自世界空间 NewGeometry，顺手升级为对象空间 TexCoord.Normal（D042）
            if norm_src.node.type == "NEW_GEOMETRY":
                tc_n = _new(nt, "ShaderNodeTexCoord")
                _in(nt, nsep.inputs[0], tc_n.outputs["Normal"])
            tc_ref = _new(nt, "ShaderNodeTexCoord")
            if mirror_obj is not None:
                tc_ref.object = mirror_obj
            sep_x = _new(nt, "ShaderNodeSeparateXYZ")
            _in(nt, sep_x.inputs[0], tc_ref.outputs["Object"])
            x_sign = _math(nt, "SIGN", sep_x.outputs["X"])
            nx_out = _math(nt, "MULTIPLY", x_sign, nsep.outputs["X"])
            _in(nt, n.inputs[0], nx_out)
            patched += 1
    return patched


# ------------------------------------------------------------------ 总入口
def apply_ship_materials(scene, damaged=False, with_plumes=True):
    """对当前全船合龙场景执行材质升级（MID_08 保持已封版标杆材质不动）。"""
    decals = generate_a1a_decals()
    img_fwd = _load_packed_image(decals["fwd_a1a"], "sRGB")
    img_aft = _load_packed_image(decals["aft_a1a"], "sRGB")

    # 1. 先隔离 MID_08 已封版标杆材质，防止被全局通用槽覆盖，并补齐左舷 (-X) 镜像法线修复（D049）
    mid_coll = bpy.data.collections.get("ASM_MID_08")
    mid_objs = set(mid_coll.objects) if mid_coll else set()
    mid_mats = {}
    for ob in mid_objs:
        if ob.type != "MESH":
            continue
        for slot in ob.material_slots:
            if slot.material and not slot.material.name.startswith("MID08_"):
                old_m = slot.material
                if old_m.name not in mid_mats:
                    nm = old_m.copy()
                    nm.name = "MID08_" + old_m.name
                    mid_mats[old_m.name] = nm
                slot.material = mid_mats[old_m.name]
    fix_mid08_mirror_normals()

    # 2. 为其余 5 大总成构建统一且按功能分化的重工物理材质
    m_orange = bpy.data.materials.get("M_Orange") or bpy.data.materials.new("M_Orange")
    build_orange_mat(m_orange, damaged=damaged)

    m_orange_a1a = bpy.data.materials.get("M_Orange_POD_A1A") or bpy.data.materials.new("M_Orange_POD_A1A")
    build_orange_mat(m_orange_a1a, damaged=damaged, decal_img=img_fwd, decal_bounds=(-15.95, -9.90, -3.00, 2.65))

    m_gun = bpy.data.materials.get("M_Gunmetal") or bpy.data.materials.new("M_Gunmetal")
    build_gunmetal_mat(m_gun, damaged=damaged)

    m_gun_a1a = bpy.data.materials.get("M_Gunmetal_ENG_A1A") or bpy.data.materials.new("M_Gunmetal_ENG_A1A")
    build_gunmetal_mat(m_gun_a1a, damaged=damaged, decal_img=img_aft, decal_bounds=(13.70, 20.55, -3.25, -0.75))

    m_nozzle = bpy.data.materials.get("M_Nozzle_Titanium") or bpy.data.materials.new("M_Nozzle_Titanium")
    build_gunmetal_mat(m_nozzle, damaged=damaged, nozzle_heat=True)

    m_steel = bpy.data.materials.get("M_LabelGrey") or bpy.data.materials.new("M_LabelGrey")
    build_steel_mat(m_steel, damaged=damaged)

    m_black = bpy.data.materials.get("M_Black") or bpy.data.materials.new("M_Black")
    build_black_mat(m_black)

    m_glass = bpy.data.materials.get("M_Glass_Canopy") or bpy.data.materials.new("M_Glass_Canopy")
    build_glass_mat(m_glass, damaged=damaged)

    m_em = bpy.data.materials.get("M_Emissive_Core") or bpy.data.materials.new("M_Emissive_Core")
    build_emissive_core_mat(m_em)

    m_red = bpy.data.materials.get("M_RedLamp") or bpy.data.materials.new("M_RedLamp")
    build_redlamp_mat(m_red)

    # 3. 按构件功能精准挂载专属材质（喷口热回火钛 / 前尾 A1.A 贴花）
    nozzle_names = {"ENG_upper_nozzle_01", "ENG_lower_nozzle_01", "ENG_aft_nozzle_01", "ENG_aft_collar_01"}
    for ob in bpy.data.objects:
        if ob.type != "MESH" or ob in mid_objs or ob.name.startswith("FX_"):
            continue
        for slot in ob.material_slots:
            if not slot.material:
                continue
            mn = slot.material.name
            if ob.name == "POD_a1a_shell_01" and mn == "M_Orange":
                slot.material = m_orange_a1a
            elif ob.name == "ENG_pod_lower_01" and mn == "M_Gunmetal":
                slot.material = m_gun_a1a
            elif ob.name in nozzle_names and mn == "M_Gunmetal":
                slot.material = m_nozzle
            elif mn == "M_Glass":
                slot.material = m_glass

    # 3b. 深灰 5 级功能分化（哑光装甲 / 铸钢骨架 / 复合货箱 / 钛银管线 / 磨耗黑铁）
    dark_diff = apply_dark_grey_differentiation(damaged=damaged)

    # 3c. 顶视 4K 2.5D 表面工程细节层（前船体顶甲板 + 中轴背脊）
    top_detail = apply_top_detail_maps(damaged=damaged)

    # 3d. F2 / D052：末尾统一接左舷 port 图（本函数前面的 build_* 会 nodes.clear()，
    # 挂在别处会被无声抹掉；必须放在所有材质重建之后、pack_all 之前）
    portflip = apply_port_text_flip()

    # 4. 科幻引擎双层体积等离子喷焰 + 合成器 Fog Glow
    plumes = build_thruster_plumes(scene) if with_plumes else []
    setup_compositor_glow(scene)

    # 5. 确保全部外部贴图 pack() 进 .blend
    try:
        bpy.ops.file.pack_all()
    except Exception:
        pass
    return {"plumes": len(plumes), "damaged": damaged, "portflip": portflip,
            "packed_images": sum(1 for i in bpy.data.images if i.packed_file)}
