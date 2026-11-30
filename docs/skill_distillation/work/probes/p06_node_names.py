"""P06 / doc03 #8 + D051: 节点按显示名 vs 按类型查找。"""
import json, bpy
def make_mat(tag):
    m = bpy.data.materials.new(tag)
    m.use_nodes = True
    return m
res = {}
v = bpy.context.preferences.view
lang0 = v.language
res["language_default"] = lang0
m1 = make_mat("M_en")
bsdf1 = [n for n in m1.node_tree.nodes if n.type == "BSDF_PRINCIPLED"][0]
res["en_node_name"] = bsdf1.name
res["en_bl_idname"] = bsdf1.bl_idname
res["en_type"] = bsdf1.type
try:
    m1.node_tree.nodes["Principled BSDF"]
    res["en_lookup_by_name"] = "ok"
except KeyError as e:
    res["en_lookup_by_name"] = "KeyError: " + str(e)
try:
    v.language = "zh_HANS"
    res["language_set"] = v.language
except Exception as e:
    res["language_set_error"] = type(e).__name__ + ": " + str(e)
m2 = make_mat("M_zh")
bsdf2 = [n for n in m2.node_tree.nodes if n.type == "BSDF_PRINCIPLED"][0]
res["zh_node_name"] = bsdf2.name
res["zh_type"] = bsdf2.type
for key in ("Principled BSDF", "原理化 BSDF"):
    tag = "en" if key.isascii() else "zh"
    try:
        m2.node_tree.nodes[key]
        res["zh_lookup_" + tag] = "ok"
    except KeyError as e:
        res["zh_lookup_" + tag] = "KeyError: " + str(e)
res["zh_lookup_by_type"] = len([n for n in m2.node_tree.nodes if n.type == "BSDF_PRINCIPLED"])
# 还原语言，避免影响后续探测
try:
    v.language = lang0
    res["language_restored"] = v.language
except Exception as e:
    res["language_restore_error"] = type(e).__name__ + ": " + str(e)
print("PROBE_JSON " + json.dumps({"id": "P06", "result": res}, ensure_ascii=False))
