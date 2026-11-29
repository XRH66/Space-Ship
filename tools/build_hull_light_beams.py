# -*- coding: utf-8 -*-
"""
tools/build_hull_light_beams.py
为船体 6 对暖金探照灯（HL_S1a/S1b/S2a/S2b/S3/S4）创建局部物理体积光束域，
并通过 Blender 4.5 Cycles Light Linking 仅允许探照灯照亮空气域，避免棚灯/环境光起雾发灰。

特性：
  - 独立集合 `08_HULL_LIGHT_BEAMS`（大纲视图一键隐藏/显示，调动画零负担）
  - 挂在 `SHIP_ROOT` 下随 20s 动画实时移动，外壳边界平滑归零（0 硬边）
  - `world.cycles_visibility.scatter = False` + `volume_bounces = 0`（单次散射，干净高效）
"""
import json
import bpy
import bmesh

DOMAIN_NAME = "HL_VOL_BEAM_DOMAIN"
COL_NAME = "08_HULL_LIGHT_BEAMS"
LL_COL_NAME = "LL_EXCLUDE_BEAM_DOMAIN"
MAT_NAME = "M_Hull_Beam_Volume"

BEAM_LIGHT_PREFIXES = (
    "HL_S1a_",
    "HL_S1b_",
    "HL_S2a_",
    "HL_S2b_",
    "HL_S3_",
    "HL_S4_",
)


def build_volume_material(density=0.0045, anisotropy=0.72):
    old = bpy.data.materials.get(MAT_NAME)
    if old:
        bpy.data.materials.remove(old, do_unlink=True)

    mat = bpy.data.materials.new(MAT_NAME)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    out_n.location = (600, 0)

    vol = nt.nodes.new("ShaderNodeVolumeScatter")
    vol.location = (340, 0)
    vol.inputs["Color"].default_value = (1.0, 0.96, 0.90, 1.0)
    vol.inputs["Anisotropy"].default_value = anisotropy

    # 1. Soft fade to 0.0 near the outer 15% of the bounding box (Generated 0..1)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-780, 120)

    sub_half = nt.nodes.new("ShaderNodeVectorMath")
    sub_half.operation = "SUBTRACT"
    sub_half.inputs[1].default_value = (0.5, 0.5, 0.5)
    sub_half.location = (-580, 220)

    abs_v = nt.nodes.new("ShaderNodeVectorMath")
    abs_v.operation = "ABSOLUTE"
    abs_v.location = (-400, 220)

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-220, 220)

    max_xy = nt.nodes.new("ShaderNodeMath")
    max_xy.operation = "MAXIMUM"
    max_xy.location = (-40, 260)

    max_xyz = nt.nodes.new("ShaderNodeMath")
    max_xyz.operation = "MAXIMUM"
    max_xyz.location = (120, 220)

    edge_fade = nt.nodes.new("ShaderNodeMapRange")
    edge_fade.interpolation_type = "SMOOTHSTEP"
    edge_fade.clamp = True
    edge_fade.inputs["From Min"].default_value = 0.40   # 80% of half-extent
    edge_fade.inputs["From Max"].default_value = 0.50   # Box wall
    edge_fade.inputs["To Min"].default_value = 1.0
    edge_fade.inputs["To Max"].default_value = 0.0
    edge_fade.location = (280, 220)

    # 2. Subtle 3D dusty-air noise variation
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.09
    noise.inputs["Detail"].default_value = 3.0
    noise.inputs["Roughness"].default_value = 0.55
    noise.location = (-400, -80)

    noise_map = nt.nodes.new("ShaderNodeMapRange")
    noise_map.clamp = True
    noise_map.inputs["From Min"].default_value = 0.28
    noise_map.inputs["From Max"].default_value = 0.72
    noise_map.inputs["To Min"].default_value = 0.72
    noise_map.inputs["To Max"].default_value = 1.28
    noise_map.location = (-160, -80)

    mul_dens = nt.nodes.new("ShaderNodeMath")
    mul_dens.operation = "MULTIPLY"
    mul_dens.inputs[1].default_value = float(density)
    mul_dens.location = (60, -80)

    mul_final = nt.nodes.new("ShaderNodeMath")
    mul_final.operation = "MULTIPLY"
    mul_final.location = (180, 20)

    nt.links.new(tc.outputs["Generated"], sub_half.inputs[0])
    nt.links.new(sub_half.outputs["Vector"], abs_v.inputs[0])
    nt.links.new(abs_v.outputs["Vector"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["X"], max_xy.inputs[0])
    nt.links.new(sep.outputs["Y"], max_xy.inputs[1])
    nt.links.new(max_xy.outputs["Value"], max_xyz.inputs[0])
    nt.links.new(sep.outputs["Z"], max_xyz.inputs[1])
    nt.links.new(max_xyz.outputs["Value"], edge_fade.inputs["Value"])

    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], noise_map.inputs["Value"])
    nt.links.new(noise_map.outputs["Result"], mul_dens.inputs[0])

    nt.links.new(mul_dens.outputs["Value"], mul_final.inputs[0])
    nt.links.new(edge_fade.outputs["Result"], mul_final.inputs[1])
    nt.links.new(mul_final.outputs["Value"], vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], out_n.inputs["Volume"])
    return mat


def build_beams(density=0.0045, anisotropy=0.72, include_extra_lights=()):
    sc = bpy.context.scene

    # 1. Clean previous domain & helper collection
    old_ob = bpy.data.objects.get(DOMAIN_NAME)
    if old_ob:
        old_me = old_ob.data
        bpy.data.objects.remove(old_ob, do_unlink=True)
        if old_me and old_me.users == 0:
            bpy.data.meshes.remove(old_me)

    old_ll = bpy.data.collections.get(LL_COL_NAME)
    if old_ll:
        bpy.data.collections.remove(old_ll)

    col = bpy.data.collections.get(COL_NAME)
    if not col:
        col = bpy.data.collections.new(COL_NAME)
        sc.collection.children.link(col)

    # 2. Build local volume box around ship (X: ±38m, Y: ±52m, Z: -28..+24m)
    me = bpy.data.meshes.new(DOMAIN_NAME + "_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= 76.0
        v.co.y *= 104.0
        v.co.z = v.co.z * 52.0 - 2.0
    bm.to_mesh(me)
    bm.free()

    dom = bpy.data.objects.new(DOMAIN_NAME, me)
    col.objects.link(dom)

    # Parent to SHIP_ROOT so volume domain follows ship animation cleanly
    ship_root = bpy.data.objects.get("SHIP_ROOT")
    if ship_root:
        dom.parent = ship_root
        dom.location = (0.0, 0.0, 0.0)

    # Non-intrusive viewport display & clean Cycles ray visibility
    dom.display_type = "WIRE"
    dom.hide_select = True
    dom.visible_camera = True
    dom.visible_diffuse = False
    dom.visible_glossy = False
    dom.visible_transmission = False
    dom.visible_shadow = False
    dom.visible_volume_scatter = True

    mat = build_volume_material(density=density, anisotropy=anisotropy)
    dom.data.materials.append(mat)

    # 3. Light Linking: ONLY searchlights (+ optional extra lights) illuminate HL_VOL_BEAM_DOMAIN
    ll_excl = bpy.data.collections.new(LL_COL_NAME)
    ll_excl.objects.link(dom)
    ll_excl.collection_objects[0].light_linking.link_state = "EXCLUDE"

    beam_lights = []
    excluded_lights = []
    for ob in bpy.data.objects:
        if ob.type != "LIGHT":
            continue
        is_beam = ob.name.startswith(BEAM_LIGHT_PREFIXES) or (ob.name in include_extra_lights)
        if is_beam:
            ob.light_linking.receiver_collection = None
            ob.visible_volume_scatter = True
            beam_lights.append(ob.name)
        else:
            ob.light_linking.receiver_collection = ll_excl
            excluded_lights.append(ob.name)

    # 4. World never scatters inside volume; Single Scattering for crisp, fast, clean beams
    if sc.world and hasattr(sc.world, "cycles_visibility"):
        sc.world.cycles_visibility.scatter = False

    sc.cycles.volume_bounces = 0
    sc.cycles.volume_step_rate = 1.5
    sc.cycles.volume_preview_step_rate = 2.0
    sc.cycles.volume_max_steps = 256

    return {
        "ok": True,
        "domain": dom.name,
        "collection": col.name,
        "density": density,
        "anisotropy": anisotropy,
        "beam_lights_count": len(beam_lights),
        "beam_lights": sorted(beam_lights),
        "excluded_lights_count": len(excluded_lights),
    }


if __name__ == "__main__":
    res = build_beams()
    print("DSH_RESULT " + json.dumps(res, ensure_ascii=False))
