# -*- coding: utf-8 -*-
"""
tools/build_env_presets.py (v3 — 暗调低照度电影级精修版)
统一遵循「低照度暗调重工科幻」视觉口径：环境深邃克制、保留飞船偏暗硬朗光照与强穿透暖金探照灯光束。
  1. deep_space  : 星空 Power+3D噪波动态星等 + 80%暗面克制钢蓝新月巨行星 + 颗粒冰尘/3D微粒星环 + 暗调深空船体光
  2. storm_cloud : 暗夜超级单体风暴体积云海（深靛重云 + 微弱云顶暮光 + 云内冷蓝雷暴 + 暗调船体光）
  3. deep_abyss  : 压暗一档的深邃热液海沟（幽暗玄武岩裂谷 + 克制海面光幕 + 微光海雪 + 强穿透暖金光束）
"""
import math
import os
import random
import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

TEX_DIR = r"X:\General-Project\Space-Ship\build\textures\env"
LL_COL_NAME = "LL_EXCLUDE_BEAM_DOMAIN"
BEAM_MAT_NAME = "M_Hull_Beam_Volume"


def _load_img(filename_or_path, colorspace="sRGB"):
    path = filename_or_path if os.path.isabs(filename_or_path) else os.path.join(TEX_DIR, filename_or_path)
    assert os.path.isfile(path), f"Missing env texture: {path}"
    name = os.path.basename(path)
    old = bpy.data.images.get(name)
    if old:
        bpy.data.images.remove(old, do_unlink=True)
    img = bpy.data.images.load(path, check_existing=False)
    img.name = name
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    try:
        img.pack()
    except Exception:
        pass
    return img


def _clean_collection(col_name):
    col = bpy.data.collections.get(col_name)
    if col:
        for ob in list(col.objects):
            data = ob.data
            bpy.data.objects.remove(ob, do_unlink=True)
            if data and data.users == 0:
                if isinstance(data, bpy.types.Mesh):
                    bpy.data.meshes.remove(data)
                elif isinstance(data, bpy.types.Light):
                    bpy.data.lights.remove(data)
        bpy.data.collections.remove(col)
    col = bpy.data.collections.new(col_name)
    bpy.context.scene.collection.children.link(col)
    return col


def _exclude_from_beam_volume(light_ob):
    ll = bpy.data.collections.get(LL_COL_NAME)
    if ll:
        light_ob.light_linking.receiver_collection = ll


def _set_beam_params(density=0.0045, anisotropy=0.74):
    mat = bpy.data.materials.get(BEAM_MAT_NAME)
    if not (mat and mat.use_nodes and mat.node_tree):
        return
    for n in mat.node_tree.nodes:
        if n.type == "VOLUME_SCATTER":
            n.inputs["Anisotropy"].default_value = anisotropy
        elif n.type == "MATH" and n.operation == "MULTIPLY" and not n.inputs[1].is_linked:
            n.inputs[1].default_value = density


def _hide_base_scene_helpers():
    for name in ("平面", "LIGHT_SHOWCASE_KEY", "LIGHT_SHOWCASE_RIM", "LIGHT_SHOWCASE_FILL", "聚光", "点光"):
        ob = bpy.data.objects.get(name)
        if ob:
            ob.hide_render = True
            ob.hide_viewport = True


def _add_area_light(col, name, loc, target, energy, color, size_x, size_y=None):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.color = color
    ld.shape = "RECTANGLE" if size_y else "SQUARE"
    ld.size = size_x
    if size_y:
        ld.size_y = size_y
    ob = bpy.data.objects.new(name, ld)
    col.objects.link(ob)
    ob.location = Vector(loc)
    direction = (Vector(target) - Vector(loc)).normalized()
    ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    ob.visible_camera = False
    ob.visible_glossy = True
    _exclude_from_beam_volume(ob)
    return ob


def _add_sun_light(col, name, direction_vec, energy, color, angle_deg=0.6):
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy = energy
    ld.color = color
    ld.angle = math.radians(angle_deg)
    ob = bpy.data.objects.new(name, ld)
    col.objects.link(ob)
    ob.location = Vector((0, 0, 120))
    d = Vector(direction_vec).normalized()
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    _exclude_from_beam_volume(ob)
    return ob


def _set_compositor(glare_thresh=3.0, glare_str=0.22, lift=(1.0, 1.0, 1.0), gamma=(1.0, 1.0, 1.0), gain=(1.0, 1.0, 1.0)):
    sc = bpy.context.scene
    sc.use_nodes = True
    ct = sc.node_tree
    ct.nodes.clear()
    n_rl = ct.nodes.new("CompositorNodeRLayers")
    n_gl = ct.nodes.new("CompositorNodeGlare")
    n_gl.glare_type = "FOG_GLOW"
    n_gl.quality = "HIGH"
    if "Threshold" in n_gl.inputs:
        n_gl.inputs["Threshold"].default_value = glare_thresh
    if "Strength" in n_gl.inputs:
        n_gl.inputs["Strength"].default_value = glare_str
    if "Size" in n_gl.inputs:
        n_gl.inputs["Size"].default_value = 0.36

    n_cb = ct.nodes.new("CompositorNodeColorBalance")
    n_cb.correction_method = "LIFT_GAMMA_GAIN"
    n_cb.lift = lift
    n_cb.gamma = gamma
    n_cb.gain = gain

    n_comp = ct.nodes.new("CompositorNodeComposite")
    ct.links.new(n_rl.outputs["Image"], n_gl.inputs["Image"])
    ct.links.new(n_gl.outputs["Image"], n_cb.inputs["Image"])
    ct.links.new(n_cb.outputs["Image"], n_comp.inputs["Image"])


# ==============================================================================
# PRESET 1 (v4): DARK DEEP SPACE — TRUE VOLUMETRIC ATMOSPHERE + PARTICLE RINGS + DYNAMIC STARFIELD
# ==============================================================================
def build_deep_space(cam_pos, cam_fwd, cam_right, cam_up, ship_center, starfield_path=None):
    sc = bpy.context.scene
    col = _clean_collection("ENV_01_DEEP_SPACE")
    _hide_base_scene_helpers()

    # 1. 360° Dynamic Starfield World (keeps faint Milky Way & dark dust rifts PLUS boosts hero stars to HDR!)
    w = bpy.data.worlds.get("W_ENV_DEEP_SPACE") or bpy.data.worlds.new("W_ENV_DEEP_SPACE")
    w.use_nodes = True
    wt = w.node_tree
    wt.nodes.clear()
    w_out = wt.nodes.new("ShaderNodeOutputWorld")
    w_mix = wt.nodes.new("ShaderNodeMixShader")
    w_lp = wt.nodes.new("ShaderNodeLightPath")

    tc = wt.nodes.new("ShaderNodeTexCoord")
    mp = wt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (math.radians(24), math.radians(-18), math.radians(102))

    tex_star = wt.nodes.new("ShaderNodeTexEnvironment")
    tex_star.image = _load_img(starfield_path or "env_space_starfield_4k.png", "sRGB")

    # Two-branch star luminance:
    # Branch A = preserved soft Milky Way dust & dim stars (0.85x)
    # Branch B = bright hero stars raised to HDR (Color^3.0 * 9.0) so bright stars gleam while dark rifts stay deep!
    sep_rgb = wt.nodes.new("ShaderNodeSeparateColor")
    comb_hdr = wt.nodes.new("ShaderNodeCombineColor")
    for ch_name in ("Red", "Green", "Blue"):
        pw = wt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 3.0
        sc_h = wt.nodes.new("ShaderNodeMath"); sc_h.operation = "MULTIPLY"; sc_h.inputs[1].default_value = 9.0
        wt.links.new(sep_rgb.outputs[ch_name], pw.inputs[0])
        wt.links.new(pw.outputs["Value"], sc_h.inputs[0])
        wt.links.new(sc_h.outputs["Value"], comb_hdr.inputs[ch_name])

    # Add base starfield + HDR bright star peaks
    add_star = wt.nodes.new("ShaderNodeMix"); add_star.data_type = "RGBA"; add_star.blend_type = "ADD"; add_star.inputs["Factor"].default_value = 1.0

    # Large-scale 3D noise brightness variation (0.38..1.65 -> rich dark-dust vs bright-cluster sky patches!)
    star_n = wt.nodes.new("ShaderNodeTexNoise")
    star_n.inputs["Scale"].default_value = 2.6
    star_n.inputs["Detail"].default_value = 4.0
    star_n.inputs["Roughness"].default_value = 0.62
    star_mr = wt.nodes.new("ShaderNodeMapRange"); star_mr.clamp = True
    star_mr.inputs["From Min"].default_value = 0.24
    star_mr.inputs["From Max"].default_value = 0.76
    star_mr.inputs["To Min"].default_value = 0.36
    star_mr.inputs["To Max"].default_value = 1.75

    star_gain = wt.nodes.new("ShaderNodeMath"); star_gain.operation = "MULTIPLY"; star_gain.inputs[1].default_value = 1.25

    bg_cam = wt.nodes.new("ShaderNodeBackground")
    bg_amb = wt.nodes.new("ShaderNodeBackground")
    bg_amb.inputs["Color"].default_value = (0.08, 0.14, 0.24, 1.0)
    bg_amb.inputs["Strength"].default_value = 0.08

    wt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    wt.links.new(mp.outputs["Vector"], tex_star.inputs["Vector"])
    wt.links.new(tex_star.outputs["Color"], sep_rgb.inputs["Color"])
    wt.links.new(tex_star.outputs["Color"], add_star.inputs["A"])
    wt.links.new(comb_hdr.outputs["Color"], add_star.inputs["B"])
    wt.links.new(add_star.outputs["Result"], bg_cam.inputs["Color"])

    wt.links.new(mp.outputs["Vector"], star_n.inputs["Vector"])
    wt.links.new(star_n.outputs["Fac"], star_mr.inputs["Value"])
    wt.links.new(star_mr.outputs["Result"], star_gain.inputs[0])
    wt.links.new(star_gain.outputs["Value"], bg_cam.inputs["Strength"])

    wt.links.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
    wt.links.new(bg_amb.outputs["Background"], w_mix.inputs[1])
    wt.links.new(bg_cam.outputs["Background"], w_mix.inputs[2])
    wt.links.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])
    if hasattr(w, "cycles_visibility"):
        w.cycles_visibility.scatter = False
    sc.world = w

    # 2. Authentic Cassini SATURN — HIGH-IMPACT SINGLE UNIFIED HARSH SOLAR KEY (Rogue One / Interstellar look!)
    #    - One blazingly crisp 0.35° Solar Key from upper-left-front (~42° off axis) lighting Ship + Saturn + Rings + Moon!
    #    - Razor-sharp sunlit golden Saturnian bands + dramatic diagonal terminator + crisp planet shadow across right rings!
    D_p = 2750.0
    R_p = 1440.0
    R_atmo = R_p * 1.026
    planet_pos = cam_pos + cam_fwd * D_p + cam_right * (-0.36 * 1980.0) + cam_up * (-1.78 * 958.0)

    ring_n = (cam_up * 0.82 + cam_right * 0.36 - cam_fwd * 0.44).normalized()
    ring_rot = ring_n.to_track_quat("Z", "X")

    # HIGH-DRAMA UNIFIED SOLAR DIRECTION: crisp side-raking upper-left-front!
    sun_to_light = (-cam_right * 0.78 + cam_up * 0.50 - cam_fwd * 0.36).normalized()
    sun_ray_dir = -sun_to_light

    # Saturn Core Sphere (256x128 razor-smooth horizon + strictly aligned equator + 0.92 polar oblateness!)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=256, v_segments=128, radius=R_p)
    for v in bm.verts:
        v.co.z *= 0.92
    me_p = bpy.data.meshes.new("ENV1_Saturn_Core_Mesh")
    bm.to_mesh(me_p); bm.free()
    for poly in me_p.polygons:
        poly.use_smooth = True
    ob_p = bpy.data.objects.new("ENV1_Saturn_Core", me_p)
    col.objects.link(ob_p)
    ob_p.location = planet_pos
    ob_p.rotation_euler = ring_rot.to_euler()

    # HYBRID 4K MACRO + INFINITE-RESOLUTION 3D PROCEDURAL FLUID SATURNIAN CLOUD SHADER (razor-sharp at 8K zoom!)
    mat_p = bpy.data.materials.new("M_ENV1_Saturn_Core")
    mat_p.use_nodes = True
    pt = mat_p.node_tree
    pt.nodes.clear()
    p_out = pt.nodes.new("ShaderNodeOutputMaterial")
    p_bsdf = pt.nodes.new("ShaderNodeBsdfPrincipled")
    p_bsdf.inputs["Roughness"].default_value = 0.92
    p_bsdf.inputs["Specular IOR Level"].default_value = 0.05

    p_tc = pt.nodes.new("ShaderNodeTexCoord")
    p_norm = pt.nodes.new("ShaderNodeVectorMath"); p_norm.operation = "NORMALIZE"

    # Anisotropic east-west zonal jet domain warp (stretched 6x along latitude Z!)
    p_map_w1 = pt.nodes.new("ShaderNodeMapping"); p_map_w1.inputs["Scale"].default_value = (2.6, 2.6, 15.0)
    p_w1 = pt.nodes.new("ShaderNodeTexNoise")
    p_w1.inputs["Scale"].default_value = 1.8
    p_w1.inputs["Detail"].default_value = 10.0
    p_w1.inputs["Roughness"].default_value = 0.66
    p_w1.inputs["Distortion"].default_value = 0.9

    # Ultra-fine Kelvin-Helmholtz fluid eddies (infinite procedural resolution!)
    p_map_w2 = pt.nodes.new("ShaderNodeMapping"); p_map_w2.inputs["Scale"].default_value = (6.0, 6.0, 38.0)
    p_w2 = pt.nodes.new("ShaderNodeTexNoise")
    p_w2.inputs["Scale"].default_value = 3.2
    p_w2.inputs["Detail"].default_value = 15.0
    p_w2.inputs["Roughness"].default_value = 0.72
    p_w2.inputs["Distortion"].default_value = 1.6

    # Perturb macro 4K texture lookup slightly with micro fluid swirl so macro band edges never look blurry!
    p_w_sub = pt.nodes.new("ShaderNodeVectorMath"); p_w_sub.operation = "SUBTRACT"; p_w_sub.inputs[1].default_value = (0.5, 0.5, 0.5)
    p_w_sc = pt.nodes.new("ShaderNodeVectorMath"); p_w_sc.operation = "SCALE"; p_w_sc.inputs["Scale"].default_value = 0.022
    p_uv_warped = pt.nodes.new("ShaderNodeVectorMath"); p_uv_warped.operation = "ADD"

    p_tex = pt.nodes.new("ShaderNodeTexEnvironment")
    p_tex.image = _load_img("env_planet_gas_giant_4k.png", "sRGB")

    # High-frequency procedural fine atmospheric striations & swirling cloud wisps
    p_map_fine = pt.nodes.new("ShaderNodeMapping"); p_map_fine.inputs["Scale"].default_value = (4.2, 4.2, 52.0)
    p_fine_n = pt.nodes.new("ShaderNodeTexNoise")
    p_fine_n.inputs["Scale"].default_value = 2.4
    p_fine_n.inputs["Detail"].default_value = 15.0
    p_fine_n.inputs["Roughness"].default_value = 0.74
    p_fine_n.inputs["Distortion"].default_value = 1.8

    # Contrast ramp for fine cloud wisps -> overlay onto 4K Saturn macro bands!
    p_fine_cr = pt.nodes.new("ShaderNodeValToRGB")
    p_fine_cr.color_ramp.elements[0].position = 0.24
    p_fine_cr.color_ramp.elements[0].color = (0.28, 0.24, 0.20, 1.0)
    p_fine_cr.color_ramp.elements[1].position = 0.76
    p_fine_cr.color_ramp.elements[1].color = (0.78, 0.74, 0.66, 1.0)

    p_overlay = pt.nodes.new("ShaderNodeMix"); p_overlay.data_type = "RGBA"; p_overlay.blend_type = "OVERLAY"
    p_overlay.inputs["Factor"].default_value = 0.62

    # Calibrated for blazing 6.8 Sun so sunlit Saturn bands glow rich golden-cream without clipping!
    p_hsv = pt.nodes.new("ShaderNodeHueSaturation")
    p_hsv.inputs["Saturation"].default_value = 0.96
    p_hsv.inputs["Value"].default_value = 0.44

    # Crisp infinite-resolution cloud-top micro-bump along terminator!
    p_bump = pt.nodes.new("ShaderNodeBump")
    p_bump.inputs["Strength"].default_value = 0.26
    p_bump.inputs["Distance"].default_value = 2.0

    pt.links.new(p_tc.outputs["Object"], p_norm.inputs[0])
    pt.links.new(p_norm.outputs["Vector"], p_map_w1.inputs["Vector"])
    pt.links.new(p_map_w1.outputs["Vector"], p_w1.inputs["Vector"])
    pt.links.new(p_norm.outputs["Vector"], p_map_w2.inputs["Vector"])
    pt.links.new(p_map_w2.outputs["Vector"], p_w2.inputs["Vector"])

    pt.links.new(p_w1.outputs["Color"], p_w_sub.inputs[0])
    pt.links.new(p_w_sub.outputs["Vector"], p_w_sc.inputs[0])
    pt.links.new(p_norm.outputs["Vector"], p_uv_warped.inputs[0])
    pt.links.new(p_w_sc.outputs["Vector"], p_uv_warped.inputs[1])

    pt.links.new(p_uv_warped.outputs["Vector"], p_tex.inputs["Vector"])
    pt.links.new(p_uv_warped.outputs["Vector"], p_map_fine.inputs["Vector"])
    pt.links.new(p_map_fine.outputs["Vector"], p_fine_n.inputs["Vector"])
    pt.links.new(p_fine_n.outputs["Fac"], p_fine_cr.inputs["Fac"])

    pt.links.new(p_tex.outputs["Color"], p_overlay.inputs["A"])
    pt.links.new(p_fine_cr.outputs["Color"], p_overlay.inputs["B"])
    pt.links.new(p_overlay.outputs["Result"], p_hsv.inputs["Color"])
    pt.links.new(p_hsv.outputs["Color"], p_bsdf.inputs["Base Color"])

    pt.links.new(p_fine_n.outputs["Fac"], p_bump.inputs["Height"])
    pt.links.new(p_bump.outputs["Normal"], p_bsdf.inputs["Normal"])
    pt.links.new(p_bsdf.outputs["BSDF"], p_out.inputs["Surface"])
    ob_p.data.materials.append(mat_p)

    # Delicate thin physical Rayleigh Volumetric Haze (256x128 razor-smooth silhouette!)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=256, v_segments=128, radius=R_atmo)
    for v in bm.verts:
        v.co.z *= 0.92
    me_a = bpy.data.meshes.new("ENV1_Saturn_Atmo_Mesh")
    bm.to_mesh(me_a); bm.free()
    for poly in me_a.polygons:
        poly.use_smooth = True
    ob_a = bpy.data.objects.new("ENV1_Saturn_Atmo", me_a)
    col.objects.link(ob_a)
    ob_a.location = planet_pos
    ob_a.rotation_euler = ring_rot.to_euler()
    ob_a.visible_shadow = False
    ob_a.visible_diffuse = False
    ob_a.visible_glossy = False

    mat_a = bpy.data.materials.new("M_ENV1_Saturn_Atmo_Vol")
    mat_a.use_nodes = True
    at = mat_a.node_tree
    at.nodes.clear()
    a_out = at.nodes.new("ShaderNodeOutputMaterial")
    a_vol = at.nodes.new("ShaderNodeVolumeScatter")
    a_vol.inputs["Color"].default_value = (0.58, 0.68, 0.84, 1.0)
    a_vol.inputs["Anisotropy"].default_value = 0.52

    a_tc = at.nodes.new("ShaderNodeTexCoord")
    a_unflat = at.nodes.new("ShaderNodeVectorMath"); a_unflat.operation = "MULTIPLY"; a_unflat.inputs[1].default_value = (1.0, 1.0, 1.0 / 0.92)
    a_len = at.nodes.new("ShaderNodeVectorMath"); a_len.operation = "LENGTH"
    a_alt = at.nodes.new("ShaderNodeMapRange"); a_alt.clamp = True
    a_alt.inputs["From Min"].default_value = R_p * 0.998
    a_alt.inputs["From Max"].default_value = R_atmo
    a_alt.inputs["To Min"].default_value = 1.0
    a_alt.inputs["To Max"].default_value = 0.0
    a_exp = at.nodes.new("ShaderNodeMath"); a_exp.operation = "POWER"; a_exp.inputs[1].default_value = 5.2
    a_dens = at.nodes.new("ShaderNodeMath"); a_dens.operation = "MULTIPLY"; a_dens.inputs[1].default_value = 0.00065

    at.links.new(a_tc.outputs["Object"], a_unflat.inputs[0])
    at.links.new(a_unflat.outputs["Vector"], a_len.inputs[0])
    at.links.new(a_len.outputs["Value"], a_alt.inputs["Value"])
    at.links.new(a_alt.outputs["Result"], a_exp.inputs[0])
    at.links.new(a_exp.outputs["Value"], a_dens.inputs[0])
    at.links.new(a_dens.outputs["Value"], a_vol.inputs["Density"])
    at.links.new(a_vol.outputs["Volume"], a_out.inputs["Volume"])
    ob_a.data.materials.append(mat_a)

    # 3. LUMINOUS GRANULAR SATURN RINGS (Shimmering sunlit champagne-ice rings + crisp Cassini gap + 4,500 3D ice grains!)
    r_in, r_out = R_p * 1.24, R_p * 2.48
    segs = 180
    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.new("UVMap")
    v_in, v_out = [], []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        ca, sa = math.cos(ang), math.sin(ang)
        v_in.append(bm.verts.new((r_in * ca, r_in * sa, 0.0)))
        v_out.append(bm.verts.new((r_out * ca, r_out * sa, 0.0)))
    for i in range(segs):
        j = (i + 1) % segs
        f = bm.faces.new((v_in[i], v_out[i], v_out[j], v_in[j]))
        for loop in f.loops:
            is_outer = loop.vert in (v_out[i], v_out[j])
            loop[uv_lay].uv = (1.0 if is_outer else 0.0, 0.5)
    me_r = bpy.data.meshes.new("ENV1_Saturn_Rings_Mesh")
    bm.to_mesh(me_r); bm.free()
    ob_r = bpy.data.objects.new("ENV1_Saturn_Rings", me_r)
    col.objects.link(ob_r)
    ob_r.location = planet_pos
    ob_r.rotation_euler = ring_rot.to_euler()

    mat_r = bpy.data.materials.new("M_ENV1_Saturn_Rings")
    mat_r.use_nodes = True
    rt = mat_r.node_tree
    rt.nodes.clear()
    r_out_n = rt.nodes.new("ShaderNodeOutputMaterial")
    r_mix = rt.nodes.new("ShaderNodeMixShader")
    r_trans = rt.nodes.new("ShaderNodeBsdfTransparent")
    r_add = rt.nodes.new("ShaderNodeAddShader")
    r_bsdf = rt.nodes.new("ShaderNodeBsdfPrincipled")
    r_tlu = rt.nodes.new("ShaderNodeBsdfTranslucent")

    r_tex = rt.nodes.new("ShaderNodeTexImage")
    r_tex.image = _load_img("env_planet_rings_2k.png", "sRGB")
    r_tex.extension = "CLIP"

    r_tc = rt.nodes.new("ShaderNodeTexCoord")
    r_clump = rt.nodes.new("ShaderNodeTexNoise")
    r_clump.inputs["Scale"].default_value = 0.022
    r_clump.inputs["Detail"].default_value = 8.0
    r_clump.inputs["Roughness"].default_value = 0.72
    r_clump_mr = rt.nodes.new("ShaderNodeMapRange"); r_clump_mr.clamp = True
    r_clump_mr.inputs["From Min"].default_value = 0.28; r_clump_mr.inputs["From Max"].default_value = 0.72
    r_clump_mr.inputs["To Min"].default_value = 0.62; r_clump_mr.inputs["To Max"].default_value = 1.28

    r_grain = rt.nodes.new("ShaderNodeTexVoronoi")
    r_grain.inputs["Scale"].default_value = 0.16
    r_grain_mr = rt.nodes.new("ShaderNodeMapRange"); r_grain_mr.clamp = True
    r_grain_mr.inputs["From Min"].default_value = 0.04; r_grain_mr.inputs["From Max"].default_value = 0.48
    r_grain_mr.inputs["To Min"].default_value = 1.52; r_grain_mr.inputs["To Max"].default_value = 0.56

    r_gmul = rt.nodes.new("ShaderNodeMath"); r_gmul.operation = "MULTIPLY"
    r_amul1 = rt.nodes.new("ShaderNodeMath"); r_amul1.operation = "MULTIPLY"
    r_amul2 = rt.nodes.new("ShaderNodeMath"); r_amul2.operation = "MULTIPLY"; r_amul2.inputs[1].default_value = 0.86

    r_sparkle_col = rt.nodes.new("ShaderNodeMix"); r_sparkle_col.data_type = "RGBA"; r_sparkle_col.blend_type = "MULTIPLY"; r_sparkle_col.inputs["Factor"].default_value = 0.45

    r_rgh_mr = rt.nodes.new("ShaderNodeMapRange"); r_rgh_mr.clamp = True
    r_rgh_mr.inputs["From Min"].default_value = 0.0; r_rgh_mr.inputs["From Max"].default_value = 0.35
    r_rgh_mr.inputs["To Min"].default_value = 0.16; r_rgh_mr.inputs["To Max"].default_value = 0.82

    r_bump = rt.nodes.new("ShaderNodeBump"); r_bump.inputs["Strength"].default_value = 0.42; r_bump.inputs["Distance"].default_value = 2.0

    # Calibrated for blazing 6.8 Sun -> crisp sunlit sparkle without blowing out!
    r_hsv = rt.nodes.new("ShaderNodeHueSaturation")
    r_hsv.inputs["Saturation"].default_value = 0.88
    r_hsv.inputs["Value"].default_value = 0.56
    r_tlu_hsv = rt.nodes.new("ShaderNodeHueSaturation")
    r_tlu_hsv.inputs["Saturation"].default_value = 0.82
    r_tlu_hsv.inputs["Value"].default_value = 0.34

    rt.links.new(r_tc.outputs["Object"], r_clump.inputs["Vector"])
    rt.links.new(r_tc.outputs["Object"], r_grain.inputs["Vector"])
    rt.links.new(r_clump.outputs["Fac"], r_clump_mr.inputs["Value"])
    rt.links.new(r_grain.outputs["Distance"], r_grain_mr.inputs["Value"])
    rt.links.new(r_clump_mr.outputs["Result"], r_gmul.inputs[0])
    rt.links.new(r_grain_mr.outputs["Result"], r_gmul.inputs[1])

    rt.links.new(r_tex.outputs["Alpha"], r_amul1.inputs[0])
    rt.links.new(r_gmul.outputs["Value"], r_amul1.inputs[1])
    rt.links.new(r_amul1.outputs["Value"], r_amul2.inputs[0])

    rt.links.new(r_tex.outputs["Color"], r_hsv.inputs["Color"])
    rt.links.new(r_hsv.outputs["Color"], r_sparkle_col.inputs["A"])
    rt.links.new(r_grain_mr.outputs["Result"], r_sparkle_col.inputs["B"])
    rt.links.new(r_sparkle_col.outputs["Result"], r_bsdf.inputs["Base Color"])
    rt.links.new(r_sparkle_col.outputs["Result"], r_tlu_hsv.inputs["Color"])
    rt.links.new(r_tlu_hsv.outputs["Color"], r_tlu.inputs["Color"])

    rt.links.new(r_grain.outputs["Distance"], r_rgh_mr.inputs["Value"])
    rt.links.new(r_rgh_mr.outputs["Result"], r_bsdf.inputs["Roughness"])
    rt.links.new(r_grain.outputs["Distance"], r_bump.inputs["Height"])
    rt.links.new(r_bump.outputs["Normal"], r_bsdf.inputs["Normal"])

    rt.links.new(r_bsdf.outputs["BSDF"], r_add.inputs[0])
    rt.links.new(r_tlu.outputs["BSDF"], r_add.inputs[1])
    rt.links.new(r_amul2.outputs["Value"], r_mix.inputs["Fac"])
    rt.links.new(r_trans.outputs["BSDF"], r_mix.inputs[1])
    rt.links.new(r_add.outputs["Shader"], r_mix.inputs[2])
    rt.links.new(r_mix.outputs["Shader"], r_out_n.inputs["Surface"])
    ob_r.data.materials.append(mat_r)

    # Layer 2: 4,500 Fine 3D Ice Ring Particles embedded strictly INSIDE Saturn's dense B & A rings!
    rng = random.Random(202629)
    ring_mat4 = Matrix.Translation(planet_pos) @ ring_rot.to_matrix().to_4x4()
    bm = bmesh.new()
    for _ in range(4500):
        rad_t = rng.uniform(0.24, 0.60) if rng.random() < 0.65 else rng.uniform(0.68, 0.93)
        rr = r_in + rad_t * (r_out - r_in)
        ang = rng.uniform(0.0, 2.0 * math.pi)
        thick = rng.gauss(0.0, 7.5)
        p_w = ring_mat4 @ Vector((rr * math.cos(ang), rr * math.sin(ang), thick))
        sz = rng.uniform(1.6, 4.8) * (0.55 + 0.8 * (rng.random() ** 2.4))
        ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=sz)
        sx, sy, sz_s = rng.uniform(0.6, 1.5), rng.uniform(0.6, 1.4), rng.uniform(0.4, 1.1)
        for v in ret["verts"]:
            v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz_s)) + p_w

    me_rp = bpy.data.meshes.new("ENV1_Ring_IceParticles_Mesh")
    bm.to_mesh(me_rp); bm.free()
    ob_rp = bpy.data.objects.new("ENV1_Ring_IceParticles", me_rp)
    col.objects.link(ob_rp)
    ob_rp.visible_shadow = False

    mat_rp = bpy.data.materials.new("M_ENV1_Ring_IceParticles")
    mat_rp.use_nodes = True
    bs_rp = next(n for n in mat_rp.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bs_rp.inputs["Base Color"].default_value = (0.62, 0.56, 0.46, 1.0)
    bs_rp.inputs["Roughness"].default_value = 0.24
    bs_rp.inputs["Metallic"].default_value = 0.16
    ob_rp.data.materials.append(mat_rp)

    # 4. Distant Shepherd Moon (lit by the EXACT same 5.2 Sun -> matches Saturn's crescent!)
    moon_pos = cam_pos + cam_fwd * 4400.0 + cam_right * (0.62 * 3168.0) + cam_up * (0.54 * 1534.0)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=56.0)
    me_m = bpy.data.meshes.new("ENV1_Saturn_Moon_Mesh")
    bm.to_mesh(me_m); bm.free()
    for poly in me_m.polygons:
        poly.use_smooth = True
    ob_m = bpy.data.objects.new("ENV1_Saturn_Moon", me_m)
    col.objects.link(ob_m)
    ob_m.location = moon_pos
    mat_m = bpy.data.materials.new("M_ENV1_Moon")
    mat_m.use_nodes = True
    bs_m = next(n for n in mat_m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bs_m.inputs["Base Color"].default_value = (0.36, 0.33, 0.28, 1.0)
    bs_m.inputs["Roughness"].default_value = 0.92
    ob_m.data.materials.append(mat_m)

    # 5. HIGH-IMPACT UNIFIED CINEMATIC LIGHTING RIG:
    #    A) ONE BLAZING HARSH SOLAR KEY (6.8, 0.32° sharp space shadows!) lighting Ship, Saturn, Rings & Moon identically!
    _add_sun_light(col, "ENV1_STAR_SUN", sun_ray_dir, energy=6.8, color=(1.0, 0.94, 0.84), angle_deg=0.32)
    #    B) PHYSICALLY MOTIVATED SATURN-SHINE BOUNCE from Saturn's sunlit left-lower golden disk up onto ship belly & dark cargo!
    planet_bounce_pos = ship_center + cam_right * (-16.0) - cam_up * 26.0 - cam_fwd * 14.0
    _add_area_light(col, "ENV1_SATURN_BOUNCE", planet_bounce_pos, ship_center, energy=11000.0, color=(0.90, 0.76, 0.54), size_x=48.0, size_y=40.0)
    #    C) PHYSICALLY MOTIVATED AFT CYAN THRUSTER SPILL RIM (matches blazing blue-white plasma exhaust, carves aft armor chamfers!)
    thruster_rim_pos = ship_center + Vector((14.0, 29.0, 4.0))
    _add_area_light(col, "ENV1_THRUSTER_SPILL_RIM", thruster_rim_pos, ship_center + Vector((6.0, 12.0, 2.0)), energy=11500.0, color=(0.24, 0.80, 1.0), size_x=14.0, size_y=12.0)

    # Boost forward/skid searchlights slightly so golden beams punch boldly even under strong solar key!
    for name, mult in [
        ("HL_S1a_cpk_roof_SPOT", 1.45), ("HL_S1a_cpk_roof_SPOT_L", 1.45),
        ("HL_S1b_cpk_chin_SPOT", 1.45), ("HL_S1b_cpk_chin_SPOT_L", 1.45),
        ("HL_S2a_ldg_bottom_SPOT", 1.35), ("HL_S2a_ldg_bottom_SPOT_L", 1.35),
    ]:
        ob_l = bpy.data.objects.get(name)
        if ob_l and ob_l.type == "LIGHT":
            ob_l.data.energy = min(ob_l.data.energy * mult, 22000.0)

    _set_beam_params(density=0.0056, anisotropy=0.76)
    sc.cycles.volume_bounces = 0
    sc.cycles.volume_step_rate = 1.5
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    sc.view_settings.exposure = -0.02
    _set_compositor(glare_thresh=2.6, glare_str=0.28, lift=(0.992, 0.996, 1.006), gamma=(1.004, 1.002, 1.000), gain=(1.025, 1.010, 0.988))
    return col


# ==============================================================================
# PRESET 2 (v4): NIGHT SUPERCELL STORM — DARK BROODING VOLUMETRIC CLOUDS + LIGHTNING
# ==============================================================================
def _make_true_vol_cloud_sea_mat(name):
    old = bpy.data.materials.get(name)
    if old:
        bpy.data.materials.remove(old, do_unlink=True)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    # Dark stormy slate-indigo cloud albedo & deep absorption (brooding night storm, NOT bright grey!)
    vol.inputs["Color"].default_value = (0.22, 0.34, 0.44, 1.0)
    vol.inputs["Absorption Color"].default_value = (0.012, 0.036, 0.068, 1.0)
    vol.inputs["Anisotropy"].default_value = 0.64

    tc = nt.nodes.new("ShaderNodeTexCoord")
    geo = nt.nodes.new("ShaderNodeNewGeometry")

    sep_g = nt.nodes.new("ShaderNodeSeparateXYZ")
    sub_xy = nt.nodes.new("ShaderNodeVectorMath"); sub_xy.operation = "SUBTRACT"; sub_xy.inputs[1].default_value = (0.5, 0.5, 0.0)
    mul_xy = nt.nodes.new("ShaderNodeVectorMath"); mul_xy.operation = "MULTIPLY"; mul_xy.inputs[1].default_value = (1.0, 1.0, 0.0)
    len_xy = nt.nodes.new("ShaderNodeVectorMath"); len_xy.operation = "LENGTH"
    rad_fade = nt.nodes.new("ShaderNodeMapRange"); rad_fade.interpolation_type = "SMOOTHSTEP"; rad_fade.clamp = True
    rad_fade.inputs["From Min"].default_value = 0.34
    rad_fade.inputs["From Max"].default_value = 0.49
    rad_fade.inputs["To Min"].default_value = 1.0
    rad_fade.inputs["To Max"].default_value = 0.0

    warp_n = nt.nodes.new("ShaderNodeTexNoise")
    warp_n.inputs["Scale"].default_value = 0.0045
    warp_n.inputs["Detail"].default_value = 4.0
    warp_n.inputs["Roughness"].default_value = 0.58
    warp_scale = nt.nodes.new("ShaderNodeVectorMath"); warp_scale.operation = "SCALE"; warp_scale.inputs["Scale"].default_value = 75.0
    pos_warped = nt.nodes.new("ShaderNodeVectorMath"); pos_warped.operation = "ADD"

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 0.0078
    n_macro.inputs["Detail"].default_value = 6.0
    n_macro.inputs["Roughness"].default_value = 0.65

    n_detail = nt.nodes.new("ShaderNodeTexNoise")
    n_detail.inputs["Scale"].default_value = 0.028
    n_detail.inputs["Detail"].default_value = 6.0
    n_detail.inputs["Roughness"].default_value = 0.68

    mix_n = nt.nodes.new("ShaderNodeMix"); mix_n.data_type = "FLOAT"; mix_n.inputs["Factor"].default_value = 0.32

    inv_z = nt.nodes.new("ShaderNodeMath"); inv_z.operation = "SUBTRACT"; inv_z.inputs[0].default_value = 1.0
    z_w = nt.nodes.new("ShaderNodeMath"); z_w.operation = "MULTIPLY"; z_w.inputs[1].default_value = 0.78
    n_w = nt.nodes.new("ShaderNodeMath"); n_w.operation = "MULTIPLY"; n_w.inputs[1].default_value = 0.92
    add_h = nt.nodes.new("ShaderNodeMath"); add_h.operation = "ADD"

    z_top_fade = nt.nodes.new("ShaderNodeMapRange"); z_top_fade.interpolation_type = "SMOOTHSTEP"; z_top_fade.clamp = True
    z_top_fade.inputs["From Min"].default_value = 0.84
    z_top_fade.inputs["From Max"].default_value = 0.99
    z_top_fade.inputs["To Min"].default_value = 1.0
    z_top_fade.inputs["To Max"].default_value = 0.0

    dens_mr = nt.nodes.new("ShaderNodeMapRange"); dens_mr.interpolation_type = "SMOOTHSTEP"; dens_mr.clamp = True
    dens_mr.inputs["From Min"].default_value = 0.80
    dens_mr.inputs["From Max"].default_value = 0.96
    dens_mr.inputs["To Min"].default_value = 0.0
    dens_mr.inputs["To Max"].default_value = 0.34

    m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = "MULTIPLY"
    m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = "MULTIPLY"

    nt.links.new(tc.outputs["Generated"], sep_g.inputs["Vector"])
    nt.links.new(tc.outputs["Generated"], sub_xy.inputs[0])
    nt.links.new(sub_xy.outputs["Vector"], mul_xy.inputs[0])
    nt.links.new(mul_xy.outputs["Vector"], len_xy.inputs[0])
    nt.links.new(len_xy.outputs["Value"], rad_fade.inputs["Value"])

    nt.links.new(geo.outputs["Position"], warp_n.inputs["Vector"])
    nt.links.new(warp_n.outputs["Color"], warp_scale.inputs[0])
    nt.links.new(geo.outputs["Position"], pos_warped.inputs[0])
    nt.links.new(warp_scale.outputs["Vector"], pos_warped.inputs[1])

    nt.links.new(pos_warped.outputs["Vector"], n_macro.inputs["Vector"])
    nt.links.new(pos_warped.outputs["Vector"], n_detail.inputs["Vector"])
    nt.links.new(n_macro.outputs["Fac"], mix_n.inputs["A"])
    nt.links.new(n_detail.outputs["Fac"], mix_n.inputs["B"])

    nt.links.new(sep_g.outputs["Z"], inv_z.inputs[1])
    nt.links.new(inv_z.outputs["Value"], z_w.inputs[0])
    nt.links.new(mix_n.outputs["Result"], n_w.inputs[0])
    nt.links.new(z_w.outputs["Value"], add_h.inputs[0])
    nt.links.new(n_w.outputs["Value"], add_h.inputs[1])
    nt.links.new(add_h.outputs["Value"], dens_mr.inputs["Value"])

    nt.links.new(sep_g.outputs["Z"], z_top_fade.inputs["Value"])
    nt.links.new(dens_mr.outputs["Result"], m1.inputs[0])
    nt.links.new(rad_fade.outputs["Result"], m1.inputs[1])
    nt.links.new(m1.outputs["Value"], m2.inputs[0])
    nt.links.new(z_top_fade.outputs["Result"], m2.inputs[1])
    nt.links.new(m2.outputs["Value"], vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], out_n.inputs["Volume"])
    return mat


def _make_true_vol_supercell_mat(name, max_density=0.32):
    old = bpy.data.materials.get(name)
    if old:
        bpy.data.materials.remove(old, do_unlink=True)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.26, 0.38, 0.48, 1.0)
    vol.inputs["Absorption Color"].default_value = (0.012, 0.036, 0.070, 1.0)
    vol.inputs["Anisotropy"].default_value = 0.66

    tc = nt.nodes.new("ShaderNodeTexCoord")
    geo = nt.nodes.new("ShaderNodeNewGeometry")

    sub_c = nt.nodes.new("ShaderNodeVectorMath"); sub_c.operation = "SUBTRACT"; sub_c.inputs[1].default_value = (0.5, 0.5, 0.5)
    sc2 = nt.nodes.new("ShaderNodeVectorMath"); sc2.operation = "SCALE"; sc2.inputs["Scale"].default_value = 2.0
    r_len = nt.nodes.new("ShaderNodeVectorMath"); r_len.operation = "LENGTH"

    warp = nt.nodes.new("ShaderNodeTexNoise")
    warp.inputs["Scale"].default_value = 0.008
    warp.inputs["Detail"].default_value = 4.0
    warp.inputs["Roughness"].default_value = 0.6
    w_sc = nt.nodes.new("ShaderNodeVectorMath"); w_sc.operation = "SCALE"; w_sc.inputs["Scale"].default_value = 55.0
    p_w = nt.nodes.new("ShaderNodeVectorMath"); p_w.operation = "ADD"

    n_cloud = nt.nodes.new("ShaderNodeTexNoise")
    n_cloud.inputs["Scale"].default_value = 0.020
    n_cloud.inputs["Detail"].default_value = 10.0
    n_cloud.inputs["Roughness"].default_value = 0.70

    inv_r = nt.nodes.new("ShaderNodeMath"); inv_r.operation = "SUBTRACT"; inv_r.inputs[0].default_value = 1.0
    wall_mask = nt.nodes.new("ShaderNodeMapRange"); wall_mask.interpolation_type = "SMOOTHSTEP"; wall_mask.clamp = True
    wall_mask.inputs["From Min"].default_value = 0.74
    wall_mask.inputs["From Max"].default_value = 0.98
    wall_mask.inputs["To Min"].default_value = 1.0
    wall_mask.inputs["To Max"].default_value = 0.0

    n_off = nt.nodes.new("ShaderNodeMath"); n_off.operation = "SUBTRACT"; n_off.inputs[1].default_value = 0.46
    n_amp = nt.nodes.new("ShaderNodeMath"); n_amp.operation = "MULTIPLY"; n_amp.inputs[1].default_value = 1.35
    comb = nt.nodes.new("ShaderNodeMath"); comb.operation = "ADD"

    dens_mr = nt.nodes.new("ShaderNodeMapRange"); dens_mr.interpolation_type = "SMOOTHSTEP"; dens_mr.clamp = True
    dens_mr.inputs["From Min"].default_value = 0.28
    dens_mr.inputs["From Max"].default_value = 0.44
    dens_mr.inputs["To Min"].default_value = 0.0
    dens_mr.inputs["To Max"].default_value = max_density

    final_d = nt.nodes.new("ShaderNodeMath"); final_d.operation = "MULTIPLY"

    nt.links.new(tc.outputs["Generated"], sub_c.inputs[0])
    nt.links.new(sub_c.outputs["Vector"], sc2.inputs[0])
    nt.links.new(sc2.outputs["Vector"], r_len.inputs[0])
    nt.links.new(r_len.outputs["Value"], inv_r.inputs[1])
    nt.links.new(r_len.outputs["Value"], wall_mask.inputs["Value"])

    nt.links.new(geo.outputs["Position"], warp.inputs["Vector"])
    nt.links.new(warp.outputs["Color"], w_sc.inputs[0])
    nt.links.new(geo.outputs["Position"], p_w.inputs[0])
    nt.links.new(w_sc.outputs["Vector"], p_w.inputs[1])
    nt.links.new(p_w.outputs["Vector"], n_cloud.inputs["Vector"])

    nt.links.new(n_cloud.outputs["Fac"], n_off.inputs[0])
    nt.links.new(n_off.outputs["Value"], n_amp.inputs[0])
    nt.links.new(inv_r.outputs["Value"], comb.inputs[0])
    nt.links.new(n_amp.outputs["Value"], comb.inputs[1])
    nt.links.new(comb.outputs["Value"], dens_mr.inputs["Value"])
    nt.links.new(dens_mr.outputs["Result"], final_d.inputs[0])
    nt.links.new(wall_mask.outputs["Result"], final_d.inputs[1])
    nt.links.new(final_d.outputs["Value"], vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], out_n.inputs["Volume"])
    return mat


def _add_vol_box(col, name, center, dims, mat, rot_z=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= dims[0]
        v.co.y *= dims[1]
        v.co.z *= dims[2]
    me = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    ob.location = Vector(center)
    ob.rotation_euler = (0.0, 0.0, rot_z)
    ob.display_type = "WIRE"
    ob.visible_shadow = True
    ob.data.materials.append(mat)
    return ob


def build_storm_cloud(cam_pos, cam_fwd, cam_right, cam_up, ship_center):
    sc = bpy.context.scene
    col = _clean_collection("ENV_02_GAS_GIANT_STORM")
    _hide_base_scene_helpers()

    # 1. Dark Midnight Stratospheric Twilight Sky Dome (4x darker than v3!)
    w = bpy.data.worlds.get("W_ENV_STORM") or bpy.data.worlds.new("W_ENV_STORM")
    w.use_nodes = True
    wt = w.node_tree
    wt.nodes.clear()
    w_out = wt.nodes.new("ShaderNodeOutputWorld")
    bg = wt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.24
    tc = wt.nodes.new("ShaderNodeTexCoord")
    mp = wt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(38))
    tex = wt.nodes.new("ShaderNodeTexEnvironment")
    tex.image = _load_img("env_storm_sky_4k.png", "sRGB")
    wt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    wt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    wt.links.new(tex.outputs["Color"], bg.inputs["Color"])
    wt.links.new(bg.outputs["Background"], w_out.inputs["Surface"])
    if hasattr(w, "cycles_visibility"):
        w.cycles_visibility.scatter = False
    sc.world = w

    # 2. 360° Dark Brooding Volumetric Cloud Sea Slab safely below ship
    mat_sea = _make_true_vol_cloud_sea_mat("M_ENV2_Vol_CloudSea")
    _add_vol_box(col, "ENV2_Vol_Cloud_Sea", (ship_center.x, ship_center.y, -90.0), (1800.0, 1800.0, 110.0), mat_sea)

    # 3. Towering Dark Supercell Thunderheads
    mat_cell = _make_true_vol_supercell_mat("M_ENV2_Vol_Supercell", max_density=0.34)
    mat_wisp = _make_true_vol_supercell_mat("M_ENV2_Vol_HighWisp", max_density=0.05)

    supercells = [
        (390.0, -0.74, -0.04, (300.0, 270.0, 185.0)),
        (560.0, -0.14,  0.04, (380.0, 340.0, 230.0)),
        (420.0,  0.76,  0.00, (310.0, 280.0, 195.0)),
        (260.0, -0.46, -0.42, (220.0, 190.0,  75.0)),
        (290.0,  0.38, -0.40, (240.0, 200.0,  78.0)),
    ]
    lightning_spots = []
    for i, (D, u, v, dims) in enumerate(supercells):
        pos = cam_pos + cam_fwd * D + cam_right * (u * D * 0.72) + cam_up * (v * D * 0.3487)
        _add_vol_box(col, f"ENV2_Vol_Supercell_{i:02d}", pos, dims, mat_cell, rot_z=i * 0.75)
        if i in (0, 1):
            lightning_spots.append(pos + Vector((0, 0, dims[2] * 0.02)))

    for wi, (D, u, v, dims) in enumerate([
        (490.0, -0.52, 0.56, (440.0, 280.0, 48.0)),
        (540.0,  0.48, 0.52, (460.0, 260.0, 44.0)),
    ]):
        pos = cam_pos + cam_fwd * D + cam_right * (u * D * 0.72) + cam_up * (v * D * 0.3487)
        _add_vol_box(col, f"ENV2_Vol_Cirrus_{wi}", pos, dims, mat_wisp, rot_z=wi * 1.1)

    rng = random.Random(202622)
    for bi in range(6):
        ang = math.radians(150 + bi * 40)
        dist = rng.uniform(360.0, 500.0)
        bpos = ship_center + Vector((math.cos(ang) * dist, math.sin(ang) * dist, rng.uniform(-18.0, 18.0)))
        _add_vol_box(col, f"ENV2_Vol_BackCloud_{bi}", bpos, (290.0, 250.0, 170.0), mat_cell, rot_z=ang)

    # 4. Brooding Distant Internal Sheet Lightning glowing from deep inside the dark storm thunderheads!
    for idx, (lpos, lcol, lpow) in enumerate([
        (lightning_spots[1], (0.34, 0.78, 1.0), 680000.0),   # Cold electric blue glow deep inside far center thunderhead
        (lightning_spots[0], (1.0, 0.62, 0.32), 280000.0),   # Faint brooding amber storm spark inside left cloud wall
    ]):
        ld = bpy.data.lights.new(f"ENV2_Lightning_{idx}", type="POINT")
        ld.energy = lpow
        ld.color = lcol
        ld.shadow_soft_size = 20.0
        ob_l = bpy.data.objects.new(f"ENV2_Lightning_{idx}", ld)
        col.objects.link(ob_l)
        ob_l.location = lpos
        _exclude_from_beam_volume(ob_l)

    # 5. Low-Key Night Storm Lighting (keeps clouds dark & heavy, ship dark & dramatic!)
    sun_dir = (-cam_right * 0.42 - cam_up * 0.58 + cam_fwd * 0.70).normalized()
    _add_sun_light(col, "ENV2_STORM_SUN", sun_dir, energy=0.78, color=(0.76, 0.88, 1.0), angle_deg=3.0)
    key_pos = ship_center + cam_right * 22.0 + cam_up * 26.0 - cam_fwd * 30.0
    _add_area_light(col, "ENV2_SHIP_KEY", key_pos, ship_center, energy=5800.0, color=(0.82, 0.90, 1.0), size_x=26.0, size_y=18.0)
    _add_area_light(col, "ENV2_CLOUD_BOUNCE", ship_center - Vector((0, 0, 26)), ship_center, energy=6800.0, color=(0.18, 0.52, 0.72), size_x=50.0, size_y=50.0)

    _set_beam_params(density=0.0056, anisotropy=0.74)
    sc.cycles.volume_bounces = 1
    sc.cycles.volume_step_rate = 1.4
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = -0.22
    _set_compositor(glare_thresh=2.5, glare_str=0.22, lift=(0.988, 0.996, 1.010), gamma=(1.00, 1.00, 1.00), gain=(1.02, 1.006, 0.988))
    return col


# ==============================================================================
# PRESET 3 (v4): DARK DEEP ABYSS — DEEPER MOODIER ABYSSAL TRENCH + PIERCING BEAMS
# ==============================================================================
def build_deep_abyss(cam_pos, cam_fwd, cam_right, cam_up, ship_center):
    sc = bpy.context.scene
    col = _clean_collection("ENV_03_DEEP_ABYSS")
    _hide_base_scene_helpers()

    # 1. Deeper, Darker Abyssal Ocean Vertical World (2.4x darker for immense deep-sea pressure & texture!)
    w = bpy.data.worlds.get("W_ENV_DEEP_ABYSS") or bpy.data.worlds.new("W_ENV_DEEP_ABYSS")
    w.use_nodes = True
    wt = w.node_tree
    wt.nodes.clear()
    w_out = wt.nodes.new("ShaderNodeOutputWorld")
    bg = wt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.42

    tc = wt.nodes.new("ShaderNodeTexCoord")
    sep = wt.nodes.new("ShaderNodeSeparateXYZ")
    mr = wt.nodes.new("ShaderNodeMapRange"); mr.clamp = True
    mr.inputs["From Min"].default_value = -0.35
    mr.inputs["From Max"].default_value = 0.72

    cr = wt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.0
    cr.color_ramp.elements[0].color = (0.0008, 0.0030, 0.0068, 1.0)
    e1 = cr.color_ramp.elements.new(0.42)
    e1.color = (0.0035, 0.016, 0.029, 1.0)
    e2 = cr.color_ramp.elements.new(0.76)
    e2.color = (0.014, 0.068, 0.100, 1.0)
    cr.color_ramp.elements[3].position = 1.0
    cr.color_ramp.elements[3].color = (0.042, 0.175, 0.220, 1.0)

    wt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    wt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    wt.links.new(mr.outputs["Result"], cr.inputs["Fac"])
    wt.links.new(cr.outputs["Color"], bg.inputs["Color"])
    wt.links.new(bg.outputs["Background"], w_out.inputs["Surface"])
    if hasattr(w, "cycles_visibility"):
        w.cycles_visibility.scatter = False
    sc.world = w

    # 2. Dark Basalt Abyssal Trench with Deeper Abyssal Beer-Lambert Visibility Falloff
    mat_sea = bpy.data.materials.new("M_ENV3_Basalt_Trench")
    mat_sea.use_nodes = True
    st = mat_sea.node_tree
    st.nodes.clear()
    s_out = st.nodes.new("ShaderNodeOutputMaterial")
    s_mix_fog = st.nodes.new("ShaderNodeMixShader")
    s_bsdf = st.nodes.new("ShaderNodeBsdfPrincipled")
    s_fog_emit = st.nodes.new("ShaderNodeEmission")
    s_fog_emit.inputs["Color"].default_value = (0.0022, 0.0115, 0.021, 1.0)
    s_fog_emit.inputs["Strength"].default_value = 0.42

    s_cam = st.nodes.new("ShaderNodeCameraData")
    s_fog_mr = st.nodes.new("ShaderNodeMapRange"); s_fog_mr.clamp = True
    s_fog_mr.interpolation_type = "SMOOTHSTEP"
    s_fog_mr.inputs["From Min"].default_value = 55.0
    s_fog_mr.inputs["From Max"].default_value = 280.0

    s_geo = st.nodes.new("ShaderNodeNewGeometry")
    s_n = st.nodes.new("ShaderNodeTexNoise")
    s_n.inputs["Scale"].default_value = 0.07
    s_n.inputs["Detail"].default_value = 9.0
    s_n.inputs["Roughness"].default_value = 0.80
    s_vor = st.nodes.new("ShaderNodeTexVoronoi")
    s_vor.feature = "DISTANCE_TO_EDGE"
    s_vor.inputs["Scale"].default_value = 0.14
    s_cr = st.nodes.new("ShaderNodeValToRGB")
    s_cr.color_ramp.elements[0].position = 0.25
    s_cr.color_ramp.elements[0].color = (0.009, 0.018, 0.026, 1.0)
    s_cr.color_ramp.elements[1].position = 0.78
    s_cr.color_ramp.elements[1].color = (0.042, 0.075, 0.092, 1.0)
    s_bump = st.nodes.new("ShaderNodeBump")
    s_bump.inputs["Strength"].default_value = 0.70
    s_bump.inputs["Distance"].default_value = 0.45
    s_bsdf.inputs["Roughness"].default_value = 0.74

    st.links.new(s_geo.outputs["Position"], s_n.inputs["Vector"])
    st.links.new(s_geo.outputs["Position"], s_vor.inputs["Vector"])
    st.links.new(s_n.outputs["Fac"], s_cr.inputs["Fac"])
    st.links.new(s_cr.outputs["Color"], s_bsdf.inputs["Base Color"])
    st.links.new(s_vor.outputs["Distance"], s_bump.inputs["Height"])
    st.links.new(s_bump.outputs["Normal"], s_bsdf.inputs["Normal"])
    st.links.new(s_cam.outputs["View Z Depth"], s_fog_mr.inputs["Value"])
    st.links.new(s_fog_mr.outputs["Result"], s_mix_fog.inputs["Fac"])
    st.links.new(s_bsdf.outputs["BSDF"], s_mix_fog.inputs[1])
    st.links.new(s_fog_emit.outputs["Emission"], s_mix_fog.inputs[2])
    st.links.new(s_mix_fog.outputs["Shader"], s_out.inputs["Surface"])

    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=140, y_segments=140, size=560.0)
    for v in bm.verts:
        x, y = v.co.x, v.co.y
        canyon_cx = -10.0 + 28.0 * math.sin(y * 0.015 + 0.5)
        dist_c = abs(x - canyon_cx)
        wall = min(1.0, max(0.0, (dist_c - 38.0) / 96.0)) ** 1.40 * 92.0
        r1 = 16.0 * abs(math.sin(x * 0.023 + math.cos(y * 0.019) * 1.5))
        r2 = 10.5 * abs(math.cos(y * 0.029 - math.sin(x * 0.021) * 1.3))
        r3 = 5.2 * math.sin((x * 0.052 + y * 0.038) + math.cos(x * 0.031))
        terr = (r1 + r2 + r3) + 3.0 * math.sin((r1 + r2) * 0.85)
        r_ship = math.hypot(x - ship_center.x, y - ship_center.y)
        safe_dip = max(0.0, 1.0 - r_ship / 52.0) * 18.0
        v.co.z = -54.0 + wall + terr - safe_dip
    me_sea = bpy.data.meshes.new("ENV3_Abyssal_Trench_Mesh")
    bm.to_mesh(me_sea); bm.free()
    for poly in me_sea.polygons:
        poly.use_smooth = True
    ob_sea = bpy.data.objects.new("ENV3_Abyssal_Trench", me_sea)
    col.objects.link(ob_sea)
    ob_sea.data.materials.append(mat_sea)

    rng = random.Random(202633)

    # Whisper-subtle warm trench fissure glow deep below-left
    for vi, (D, u, v) in enumerate([(155.0, -0.52, -0.66), (220.0, -0.12, -0.62)]):
        vpos = cam_pos + cam_fwd * D + cam_right * (u * D * 0.72) + cam_up * (v * D * 0.3487)
        ld = bpy.data.lights.new(f"ENV3_TrenchFissure_{vi}", type="POINT")
        ld.energy = 18000.0
        ld.color = (1.0, 0.34, 0.08)
        ld.shadow_soft_size = 6.0
        ob_vl = bpy.data.objects.new(f"ENV3_TrenchFissure_{vi}", ld)
        col.objects.link(ob_vl)
        ob_vl.location = vpos
        _exclude_from_beam_volume(ob_vl)

    # 3. Hauntingly Subtle Seamless Underwater Surface Sun Shafts
    mat_ray = bpy.data.materials.new("M_ENV3_GodRay_Seamless")
    mat_ray.use_nodes = True
    gt = mat_ray.node_tree
    gt.nodes.clear()
    g_out = gt.nodes.new("ShaderNodeOutputMaterial")
    g_add = gt.nodes.new("ShaderNodeAddShader")
    g_trans = gt.nodes.new("ShaderNodeBsdfTransparent")
    g_em = gt.nodes.new("ShaderNodeEmission")
    g_em.inputs["Color"].default_value = (0.10, 0.56, 0.72, 1.0)

    g_lw = gt.nodes.new("ShaderNodeLayerWeight"); g_lw.inputs["Blend"].default_value = 0.5
    g_inv = gt.nodes.new("ShaderNodeMath"); g_inv.operation = "SUBTRACT"; g_inv.inputs[0].default_value = 1.0
    g_rad = gt.nodes.new("ShaderNodeMath"); g_rad.operation = "POWER"; g_rad.inputs[1].default_value = 3.0

    g_tc = gt.nodes.new("ShaderNodeTexCoord")
    g_sep = gt.nodes.new("ShaderNodeSeparateXYZ")
    g_v_mr = gt.nodes.new("ShaderNodeMapRange"); g_v_mr.interpolation_type = "SMOOTHSTEP"; g_v_mr.clamp = True
    g_v_mr.inputs["From Min"].default_value = 0.10
    g_v_mr.inputs["From Max"].default_value = 0.92
    g_v_mr.inputs["To Min"].default_value = 0.0
    g_v_mr.inputs["To Max"].default_value = 1.0
    g_v_pow = gt.nodes.new("ShaderNodeMath"); g_v_pow.operation = "POWER"; g_v_pow.inputs[1].default_value = 1.9

    g_geo = gt.nodes.new("ShaderNodeNewGeometry")
    g_map = gt.nodes.new("ShaderNodeMapping"); g_map.inputs["Scale"].default_value = (0.12, 0.12, 0.006)
    g_noise = gt.nodes.new("ShaderNodeTexNoise"); g_noise.inputs["Scale"].default_value = 1.6; g_noise.inputs["Detail"].default_value = 3.0
    g_nmr = gt.nodes.new("ShaderNodeMapRange"); g_nmr.clamp = True
    g_nmr.inputs["From Min"].default_value = 0.34; g_nmr.inputs["From Max"].default_value = 0.72
    g_nmr.inputs["To Min"].default_value = 0.16; g_nmr.inputs["To Max"].default_value = 1.0

    g_m1 = gt.nodes.new("ShaderNodeMath"); g_m1.operation = "MULTIPLY"
    g_m2 = gt.nodes.new("ShaderNodeMath"); g_m2.operation = "MULTIPLY"
    g_str = gt.nodes.new("ShaderNodeMath"); g_str.operation = "MULTIPLY"; g_str.inputs[1].default_value = 0.095

    gt.links.new(g_lw.outputs["Facing"], g_inv.inputs[1])
    gt.links.new(g_inv.outputs["Value"], g_rad.inputs[0])
    gt.links.new(g_tc.outputs["Generated"], g_sep.inputs["Vector"])
    gt.links.new(g_sep.outputs["Z"], g_v_mr.inputs["Value"])
    gt.links.new(g_v_mr.outputs["Result"], g_v_pow.inputs[0])
    gt.links.new(g_geo.outputs["Position"], g_map.inputs["Vector"])
    gt.links.new(g_map.outputs["Vector"], g_noise.inputs["Vector"])
    gt.links.new(g_noise.outputs["Fac"], g_nmr.inputs["Value"])
    gt.links.new(g_rad.outputs["Value"], g_m1.inputs[0])
    gt.links.new(g_v_pow.outputs["Value"], g_m1.inputs[1])
    gt.links.new(g_m1.outputs["Value"], g_m2.inputs[0])
    gt.links.new(g_nmr.outputs["Result"], g_m2.inputs[1])
    gt.links.new(g_m2.outputs["Value"], g_str.inputs[0])
    gt.links.new(g_str.outputs["Value"], g_em.inputs["Strength"])
    gt.links.new(g_trans.outputs["BSDF"], g_add.inputs[0])
    gt.links.new(g_em.outputs["Emission"], g_add.inputs[1])
    gt.links.new(g_add.outputs["Shader"], g_out.inputs["Surface"])

    shaft_specs = [
        (170.0, -0.66,  0.55, 16.0, 34.0, 320.0),
        (225.0, -0.26,  0.60, 22.0, 44.0, 360.0),
        (260.0,  0.24,  0.62, 24.0, 48.0, 380.0),
        (210.0,  0.70,  0.58, 18.0, 36.0, 340.0),
    ]
    for ri, (D, u, v, r_top, r_bot, sh_h) in enumerate(shaft_specs):
        rpos = cam_pos + cam_fwd * D + cam_right * (u * D * 0.72) + cam_up * (v * D * 0.3487)
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=False, cap_tris=False, segments=32, radius1=r_bot, radius2=r_top, depth=sh_h)
        me_sh = bpy.data.meshes.new(f"ENV3_SunShaft_{ri}_Mesh")
        bm.to_mesh(me_sh); bm.free()
        for poly in me_sh.polygons:
            poly.use_smooth = True
        ob_sh = bpy.data.objects.new(f"ENV3_SunShaft_{ri}", me_sh)
        col.objects.link(ob_sh)
        ob_sh.location = rpos
        ob_sh.rotation_euler = Euler((math.radians(12), math.radians(-18), 0.0), "XYZ")
        ob_sh.visible_shadow = False
        ob_sh.visible_diffuse = False
        ob_sh.visible_glossy = False
        ob_sh.data.materials.append(mat_ray)

    # 4. Delicate Translucent 3D Marine Snow
    bm = bmesh.new()
    for _ in range(360):
        px = ship_center.x + rng.uniform(-78.0, 78.0)
        py = ship_center.y + rng.uniform(-85.0, 85.0)
        pz = ship_center.z + rng.uniform(-34.0, 38.0)
        p = Vector((px, py, pz))
        if (p - cam_pos).length < 14.0:
            continue
        sz = rng.uniform(0.014, 0.048)
        ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=sz)
        for vert in ret["verts"]:
            vert.co += p
    me_snow = bpy.data.meshes.new("ENV3_Marine_Snow_Mesh")
    bm.to_mesh(me_snow); bm.free()
    ob_snow = bpy.data.objects.new("ENV3_Marine_Snow", me_snow)
    col.objects.link(ob_snow)
    ob_snow.visible_shadow = False

    mat_snow = bpy.data.materials.new("M_ENV3_Marine_Snow")
    mat_snow.use_nodes = True
    nt_s = mat_snow.node_tree
    nt_s.nodes.clear()
    s_o = nt_s.nodes.new("ShaderNodeOutputMaterial")
    s_mix = nt_s.nodes.new("ShaderNodeMixShader"); s_mix.inputs["Fac"].default_value = 0.36
    s_tr = nt_s.nodes.new("ShaderNodeBsdfTransparent")
    s_b = nt_s.nodes.new("ShaderNodeBsdfPrincipled")
    s_b.inputs["Base Color"].default_value = (0.42, 0.72, 0.80, 1.0)
    s_b.inputs["Roughness"].default_value = 0.85
    s_b.inputs["Emission Color"].default_value = (0.08, 0.36, 0.46, 1.0)
    s_b.inputs["Emission Strength"].default_value = 0.08
    nt_s.links.new(s_tr.outputs["BSDF"], s_mix.inputs[1])
    nt_s.links.new(s_b.outputs["BSDF"], s_mix.inputs[2])
    nt_s.links.new(s_mix.outputs["Shader"], s_o.inputs["Surface"])
    ob_snow.data.materials.append(mat_snow)

    # 5. Underwater MHD Thruster adaptation
    for m_name, new_col, new_str in [
        ("M_FX_Plasma_Core", (0.16, 0.78, 0.96, 1.0), 8.5),
        ("M_FX_Plasma_Volume", (0.10, 0.64, 0.88, 1.0), 1.4),
    ]:
        m = bpy.data.materials.get(m_name)
        if m and m.use_nodes and m.node_tree:
            for n in m.node_tree.nodes:
                if n.type == "EMISSION":
                    n.inputs["Color"].default_value = new_col
                    if not n.inputs["Strength"].is_linked:
                        n.inputs["Strength"].default_value = new_str

    # 6. Dark Low-Key Abyssal Lighting (rich moody contrast, piercing warm-gold searchlights!)
    sun_dir = (-cam_right * 0.25 - cam_up * 0.92 + cam_fwd * 0.28).normalized()
    _add_sun_light(col, "ENV3_SURFACE_DOWNLIGHT", sun_dir, energy=0.68, color=(0.32, 0.80, 0.94), angle_deg=12.0)
    fill_pos = ship_center + cam_right * 24.0 + cam_up * 12.0 - cam_fwd * 28.0
    _add_area_light(col, "ENV3_WATER_FILL", fill_pos, ship_center, energy=5800.0, color=(0.20, 0.58, 0.74), size_x=38.0, size_y=28.0)
    belly_pos = ship_center - Vector((0, 0, 22.0)) - cam_fwd * 10.0
    _add_area_light(col, "ENV3_TRENCH_BOUNCE", belly_pos, ship_center, energy=3600.0, color=(0.12, 0.40, 0.54), size_x=44.0, size_y=44.0)

    _set_beam_params(density=0.0066, anisotropy=0.75)
    sc.cycles.volume_bounces = 0
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = -0.20
    _set_compositor(glare_thresh=2.4, glare_str=0.25, lift=(0.984, 0.998, 1.012), gamma=(0.996, 1.004, 1.008), gain=(1.016, 1.005, 0.990))
    return col


PRESETS = {
    "deep_space": build_deep_space,
    "storm_cloud": build_storm_cloud,
    "deep_abyss": build_deep_abyss,
}
