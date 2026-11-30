"""P23 / doc03 #13 续: 逐条隔离 threshold / mix / size 的落点。"""
import json, bpy
sc = bpy.context.scene
sc.use_nodes = True
res = {}
def ports(node):
    return {s.name: s.default_value for s in node.inputs
            if hasattr(s, "default_value") and not hasattr(s.default_value, "__len__")}
def legacy(node):
    return {p: getattr(node, p) for p in ("threshold", "mix", "size")}
for step, val in (("threshold", 0.75), ("mix", 0.25), ("size", 7)):
    g = sc.node_tree.nodes.new("CompositorNodeGlare")
    p0 = ports(g)
    l0 = legacy(g)
    setattr(g, step, val)
    p1 = ports(g)
    l1 = legacy(g)
    res["isolate_" + step] = {
        "ports_changed": {k: (p0[k], p1[k]) for k in p0 if p0[k] != p1[k]},
        "legacy_before": l0,
        "legacy_after": l1,
    }
g = sc.node_tree.nodes.new("CompositorNodeGlare")
res["socket_names"] = [s.name for s in g.inputs]
res["inputs_get_Size"] = "ok" if g.inputs.get("Size") is not None else "None"
lookups = {}
for nm in ("Threshold", "Strength", "Size", "Smoothness"):
    try:
        lookups[nm] = "ok:" + str(g.inputs[nm].default_value)
    except Exception as e:
        lookups[nm] = type(e).__name__ + ": " + str(e).splitlines()[0]
res["lookup_by_name"] = lookups
size_sockets = [s for s in g.inputs if s.name == "Size"]
res["Size_socket_count"] = len(size_sockets)
res["Size_socket_bl_idname"] = size_sockets[0].bl_idname if size_sockets else None
res["Size_socket_index"] = [i for i, s in enumerate(g.inputs) if s.name == "Size"]
if size_sockets:
    size_sockets[0].default_value = 0.75
    res["Size_port_write_readback"] = size_sockets[0].default_value
    res["legacy_size_after_port_write"] = g.size
g2 = sc.node_tree.nodes.new("CompositorNodeGlare")
g2.inputs[8].default_value = 0.9
res["g2_legacy_size_after_port_write"] = g2.size
res["g2_port_size_after_write"] = g2.inputs[8].default_value
print("PROBE_JSON " + json.dumps({"id": "P23", "result": res}, ensure_ascii=False))
