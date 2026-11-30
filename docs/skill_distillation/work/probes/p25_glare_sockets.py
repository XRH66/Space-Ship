"""P25 / doc03 #13 补: 端口按名可用性是否随 glare_type 变；legacy size 与 Size 端口的映射。"""
import json, bpy
sc = bpy.context.scene
sc.use_nodes = True
res = {}
g = sc.node_tree.nodes.new("CompositorNodeGlare")
types = [i.identifier for i in g.glare_type.bl_rna.properties["glare_type"].enum_items] if False else ["BLOOM", "GHOSTS", "STREAKS", "FOG_GLOW", "SIMPLE_STAR"]
by_type = {}
for t in types:
    g.glare_type = t
    names = [s.name for s in g.inputs]
    ok = []
    bad = []
    for nm in names:
        try:
            g.inputs[nm]
            ok.append(nm)
        except Exception:
            bad.append(nm)
    by_type[t] = {"ok": ok, "unreachable_by_name": bad}
res["by_glare_type"] = by_type
# legacy size -> 端口 Size 的映射
mapping = []
for sz in (1, 5, 6, 7, 8, 9):
    n = sc.node_tree.nodes.new("CompositorNodeGlare")
    n.size = sz
    sock = [s for s in n.inputs if s.name == "Size"][0]
    mapping.append({"legacy_size": sz, "legacy_readback": n.size, "port_value": sock.default_value})
res["legacy_size_to_port"] = mapping
# 反向：写端口后 legacy 读数是啥（同一节点已测 0.9 -> 9）
print("PROBE_JSON " + json.dumps({"id": "P25", "result": res}, ensure_ascii=False))
