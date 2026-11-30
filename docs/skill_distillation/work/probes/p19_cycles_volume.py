"""P19 / D050: world 体积可见性开关与 volume_bounces 默认值。"""
import json, bpy
sc = bpy.context.scene
w = sc.world or bpy.data.worlds.new("P_world")
sc.world = w
res = {"volume_bounces": sc.cycles.volume_bounces,
       "max_bounces": sc.cycles.max_bounces}
res["world_has_cycles_visibility"] = hasattr(w, "cycles_visibility")
if hasattr(w, "cycles_visibility"):
    cv = w.cycles_visibility
    res["world_cycles_visibility_props"] = [p for p in cv.bl_rna.properties.keys()]
    res["world_scatter_default"] = getattr(cv, "scatter", "<none>")
res["world_use_nodes"] = w.use_nodes
res["world_props_with_vis"] = [p for p in w.bl_rna.properties.keys() if "vis" in p.lower()]
# 让 world 有自己的体积节点，确认 world 能承载 volume scatter
w.use_nodes = True
nt = w.node_tree
vol = nt.nodes.new("ShaderNodeVolumeScatter")
res["volume_scatter_inputs"] = [i.name for i in vol.inputs]
# Object 上的可见性开关（Light Linking / ray visibility）对照
ob = bpy.data.objects.new("P_o", None)
sc.collection.objects.link(ob)
res["object_has_visible_volume_scatter"] = hasattr(ob, "visible_volume_scatter")
res["object_visible_props"] = [p for p in ob.bl_rna.properties.keys() if p.startswith("visible_")]
print("PROBE_JSON " + json.dumps({"id": "P19", "result": res}, ensure_ascii=False))
