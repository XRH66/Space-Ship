"""P13 / doc03 #15 + D042: TexCoord.Object/Normal vs NewGeometry.Position/Normal。"""
import json, bpy
m = bpy.data.materials.new("M_tc")
m.use_nodes = True
nt = m.node_tree
tc = nt.nodes.new("ShaderNodeTexCoord")
ng = nt.nodes.new("ShaderNodeNewGeometry")
res = {
    "texcoord_outputs": [o.name for o in tc.outputs],
    "newgeometry_outputs": [o.name for o in ng.outputs],
    "texcoord_has_object": "Object" in [o.name for o in tc.outputs],
    "texcoord_has_normal": "Normal" in [o.name for o in tc.outputs],
    "newgeometry_has_position": "Position" in [o.name for o in ng.outputs],
    "newgeometry_has_normal": "Normal" in [o.name for o in ng.outputs],
    "newgeometry_has_pointiness": "Pointiness" in [o.name for o in ng.outputs],
}
print("PROBE_JSON " + json.dumps({"id": "P13", "result": res}, ensure_ascii=False))
