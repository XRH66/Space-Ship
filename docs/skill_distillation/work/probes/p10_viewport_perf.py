"""P10 / doc03 #12 + D048: 视口降载相关属性在 4.5.12 上的真实位置。"""
import json, bpy
sc = bpy.context.scene
cy = sc.cycles
sh = sc.display.shading
res = {}
def probe(name, fn):
    try:
        res[name] = fn()
    except Exception as e:
        res[name] = "<%s: %s>" % (type(e).__name__, e)
probe("cycles_samples", lambda: cy.samples)
probe("cycles_preview_samples", lambda: cy.preview_samples)
probe("cycles_use_preview_denoising", lambda: cy.use_preview_denoising)
probe("cycles_bounces_5", lambda: [cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transmission_bounces, cy.volume_bounces])
probe("scene_props_with_comp", lambda: [p for p in sc.bl_rna.properties.keys() if "comp" in p.lower()])
probe("render_props_with_comp", lambda: [p for p in sc.render.bl_rna.properties.keys() if "comp" in p.lower()])
probe("scene_use_nodes", lambda: sc.use_nodes)
probe("shading_props_with_scene", lambda: [p for p in sh.bl_rna.properties.keys() if "scene" in p.lower()])
probe("shading_props_with_tex", lambda: [p for p in sh.bl_rna.properties.keys() if "tex" in p.lower() or "limit" in p.lower()])
probe("prefs_system_props_with_tex", lambda: [p for p in bpy.context.preferences.system.bl_rna.properties.keys() if "tex" in p.lower()])
m = bpy.data.materials.new("M_ao")
m.use_nodes = True
ao = m.node_tree.nodes.new("ShaderNodeAmbientOcclusion")
probe("ao_samples_default", lambda: ao.samples)
ao.samples = 2
probe("ao_samples_after_set", lambda: ao.samples)
print("PROBE_JSON " + json.dumps({"id": "P10", "result": res}, ensure_ascii=False))
