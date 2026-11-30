"""P08 / doc03 #10 + D049: pixel_aspect 默认值与可写入性。"""
import json, bpy
sc = bpy.context.scene
r = sc.render
res = {"pixel_aspect_x": r.pixel_aspect_x, "pixel_aspect_y": r.pixel_aspect_y,
       "resolution_x": r.resolution_x, "resolution_y": r.resolution_y,
       "resolution_percentage": r.resolution_percentage}
r.pixel_aspect_x = 3.0
r.pixel_aspect_y = 2.0
res["after_set_3_2"] = [r.pixel_aspect_x, r.pixel_aspect_y]
res["is_one_to_one"] = (r.pixel_aspect_x == 1.0 and r.pixel_aspect_y == 1.0)
r.pixel_aspect_x = 1.0
r.pixel_aspect_y = 1.0
res["restored_one_to_one"] = (r.pixel_aspect_x == 1.0 and r.pixel_aspect_y == 1.0)
print("PROBE_JSON " + json.dumps({"id": "P08", "result": res}, ensure_ascii=False))
