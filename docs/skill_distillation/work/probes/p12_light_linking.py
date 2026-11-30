"""P12 / doc03 #14 + D050: Light Linking 的作用对象、槽位与「排除集合」的有无。"""
import json, bpy
sc = bpy.context.scene
res = {}
obj = bpy.data.objects.new("P_obj", None)
sc.collection.objects.link(obj)
res["object_light_linking_props"] = [p for p in obj.light_linking.bl_rna.properties.keys() if p != "rna_type"]
col_a = bpy.data.collections.new("P_receivers")
col_b = bpy.data.collections.new("P_blockers")
sc.collection.children.link(col_a)
sc.collection.children.link(col_b)
obj.light_linking.receiver_collection = col_a
obj.light_linking.blocker_collection = col_b
res["object_assign_ok"] = {"receiver": obj.light_linking.receiver_collection.name,
                           "blocker": obj.light_linking.blocker_collection.name}
res["collection_has_light_linking"] = hasattr(col_a, "light_linking")
res["collection_props_with_light"] = [p for p in col_a.bl_rna.properties.keys() if "light" in p.lower()]
# 灯光对象也能挂 receiver/blocker？
lamp_data = bpy.data.lights.new("P_lamp", "SPOT")
lamp_obj = bpy.data.objects.new("P_lamp_obj", lamp_data)
sc.collection.objects.link(lamp_obj)
res["light_object_has_light_linking"] = hasattr(lamp_obj, "light_linking")
lamp_obj.light_linking.receiver_collection = col_a
res["light_object_receiver_ok"] = lamp_obj.light_linking.receiver_collection.name
res["light_data_has_light_linking"] = hasattr(lamp_data, "light_linking")
# 有没有「排除」这种语义：找 exclude/block 相关 API
res["collection_api_with_exclude"] = [p for p in dir(bpy.types.Collection) if "exclud" in p.lower()]
res["object_api_with_exclud"] = [p for p in dir(bpy.types.Object) if "exclud" in p.lower()]
print("PROBE_JSON " + json.dumps({"id": "P12", "result": res}, ensure_ascii=False))
