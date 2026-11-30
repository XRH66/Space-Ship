"""P24 / D050: 集合成员的 light_linking.link_state（EXCLUDE 到底挂在哪）。"""
import json, bpy
sc = bpy.context.scene
col = bpy.data.collections.new("P_LL")
sc.collection.children.link(col)
names = []
for i in range(2):
    ob = bpy.data.objects.new("P_member_%d" % i, None)
    col.objects.link(ob)
    names.append(ob.name)
res = {"members": names, "collection_objects_len": len(col.collection_objects)}
co = col.collection_objects[0]
res["collection_object_props"] = [p for p in co.bl_rna.properties.keys()]
res["has_light_linking_on_member"] = hasattr(co, "light_linking")
if hasattr(co, "light_linking"):
    ll = co.light_linking
    res["member_light_linking_props"] = [p for p in ll.bl_rna.properties.keys() if p != "rna_type"]
    res["link_state_default"] = ll.link_state
    res["link_state_enum"] = [i.identifier for i in ll.bl_rna.properties["link_state"].enum_items]
    ll.link_state = "EXCLUDE"
    res["link_state_after_set"] = ll.link_state
    res["second_member_state"] = col.collection_objects[1].light_linking.link_state
# 该集合作为接收集合挂到灯上
ld = bpy.data.lights.new("P_LL_lamp", "SPOT")
lo = bpy.data.objects.new("P_LL_lamp_obj", ld)
sc.collection.objects.link(lo)
lo.light_linking.receiver_collection = col
res["receiver_collection_set"] = lo.light_linking.receiver_collection.name
print("PROBE_JSON " + json.dumps({"id": "P24", "result": res}, ensure_ascii=False))
