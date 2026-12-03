"""导出 layered_material 全部预设的节点图签名（节点类型/名字/输入默认值/连线），用于改前改后逐项对比。
blender -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python graph_dump.py -- <scripts目录> <out.json>"""
import sys, json
a = sys.argv[sys.argv.index("--") + 1:]
sys.path.insert(0, a[0])
import bpy, layered_material as lm
def val(s):
    v = getattr(s, "default_value", None)
    try: return [round(float(x), 6) for x in v]
    except TypeError:
        try: return round(float(v), 6)
        except Exception: return str(v)
out = {}
for k in lm.KINDS:
    m = lm.build(k, "D_" + k); nt = m.node_tree
    nodes = sorted([[n.type, n.name, getattr(n, "operation", ""), [[i.identifier, val(i)] for i in n.inputs if not i.is_linked]] for n in nt.nodes], key=lambda x: x[1])
    links = sorted([[l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier] for l in nt.links])
    out[k] = {"nodes": nodes, "links": links}
json.dump(out, open(a[1], "w"), ensure_ascii=False)
print("DUMP_OK", len(out))
