"""P11 / doc03 #13 + D047: 4.5 CompositorNodeGlare 的弃用属性与端口真身。"""
import json, bpy
sc = bpy.context.scene
sc.use_nodes = True
g = sc.node_tree.nodes.new("CompositorNodeGlare")
res = {}
res["input_names"] = [i.name for i in g.inputs]
res["indexed_inputs"] = [[i, s.name] for i, s in enumerate(g.inputs)]
res["glare_type_default"] = g.glare_type
res["legacy_props"] = [p for p in ("threshold", "mix", "size", "streaks", "quality", "iterations",
                                    "color_modulation", "fade", "angle_offset", "use_rotate_45")
                        if hasattr(g, p)]
# 写弃用属性，看是否回读、是否改到端口
before = {s.name: s.default_value for s in g.inputs if hasattr(s, "default_value") and not hasattr(s.default_value, "__len__")}
g.threshold = 0.75
g.mix = 0.25
g.size = 7
after = {s.name: s.default_value for s in g.inputs if hasattr(s, "default_value") and not hasattr(s.default_value, "__len__")}
res["legacy_readback"] = {"threshold": g.threshold, "mix": g.mix, "size": g.size}
res["ports_before"] = before
res["ports_after"] = after
res["ports_changed_by_legacy_write"] = {k: (before[k], after[k]) for k in before if before.get(k) != after.get(k)}
# 端口写法
ports = {}
for port, val in (("Threshold", 0.33), ("Strength", 0.66)):
    try:
        g.inputs[port].default_value = val
        ports[port] = g.inputs[port].default_value
    except Exception as e:
        ports[port] = "<%s: %s>" % (type(e).__name__, e)
res["port_writes"] = ports
try:
    g.inputs["Size"].default_value = 8
    res["port_Size_write"] = g.inputs["Size"].default_value
except Exception as e:
    res["port_Size_write"] = "<%s: %s>" % (type(e).__name__, e)
res["size_socket_index"] = [i for i, s in enumerate(g.inputs) if s.name == "Size"]
if res["size_socket_index"]:
    idx = res["size_socket_index"][0]
    g.inputs[idx].default_value = 9
    res["size_socket_by_index_readback"] = g.inputs[idx].default_value
# mix 到底对应哪个端口：把 mix 写 0 再写 1，看端口变化
g.mix = 0.0
m0 = {s.name: s.default_value for s in g.inputs if hasattr(s, "default_value") and not hasattr(s.default_value, "__len__")}
g.mix = 1.0
m1 = {s.name: s.default_value for s in g.inputs if hasattr(s, "default_value") and not hasattr(s.default_value, "__len__")}
res["mix_0_to_1_port_delta"] = {k: (m0[k], m1[k]) for k in m0 if m0[k] != m1[k]}
g.glare_type = "FOG_GLOW"
res["after_fogglow_inputs"] = [i.name for i in g.inputs]
print("PROBE_JSON " + json.dumps({"id": "P11", "result": res}, ensure_ascii=False))
