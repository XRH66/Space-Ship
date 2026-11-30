"""P20 / D051: 色彩管理默认值与 view transform 的可读可写。"""
import json, bpy
vs = bpy.context.scene.view_settings
res = {"view_transform": vs.view_transform,
       "display_device": bpy.context.scene.display_settings.display_device,
       "look": vs.look,
       "exposure": vs.exposure,
       "gamma": vs.gamma}
try:
    res["view_transform_enum"] = [i.identifier for i in vs.bl_rna.properties["view_transform"].enum_items]
except Exception as e:
    res["view_transform_enum"] = "<%s: %s>" % (type(e).__name__, e)
try:
    res["look_enum_sample"] = [i.identifier for i in vs.bl_rna.properties["look"].enum_items][:12]
except Exception as e:
    res["look_enum_sample"] = "<%s: %s>" % (type(e).__name__, e)
vs.view_transform = "AgX"
vs.look = "AgX - Very High Contrast"
res["after_set_look"] = vs.look
vs.exposure = 0.5
res["after_set_exposure"] = vs.exposure
print("PROBE_JSON " + json.dumps({"id": "P20", "result": res}, ensure_ascii=False))
