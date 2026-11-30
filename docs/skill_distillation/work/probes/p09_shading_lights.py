"""P09 / doc03 #11: 视口/材质预览的灯光开关与灯光尺寸属性。"""
import json, bpy
sc = bpy.context.scene
sh = sc.display.shading
res = {"display_shading_light_enum": [], "use_scene_lights": getattr(sh, "use_scene_lights", "<none>"),
       "use_scene_world": getattr(sh, "use_scene_world", "<none>"),
       "use_scene_lights_render": getattr(sh, "use_scene_lights_render", "<no such attr>"),
       "use_scene_world_render": getattr(sh, "use_scene_world_render", "<no such attr>")}
try:
    res["display_shading_light_enum"] = [i.identifier for i in sh.bl_rna.properties["light"].enum_items]
except Exception as e:
    res["light_enum_error"] = type(e).__name__ + ": " + str(e)
spot = bpy.data.lights.new("P_spot", "SPOT")
area = bpy.data.lights.new("P_area", "AREA")
res["spot_shadow_soft_size"] = spot.shadow_soft_size
res["spot_spot_size_deg"] = spot.spot_size
res["area_size"] = area.size
res["area_shape"] = area.shape
print("PROBE_JSON " + json.dumps({"id": "P09", "result": res}, ensure_ascii=False))
