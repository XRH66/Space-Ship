"""P16 / doc03 #18 + D051: 新建相机与启动场景相机的 clip 默认值。"""
import json, bpy
res = {}
new_cam = bpy.data.cameras.new("P_new_cam")
res["new_camera_clip_start"] = new_cam.clip_start
res["new_camera_clip_end"] = new_cam.clip_end
res["new_camera_lens"] = new_cam.lens
sc = bpy.context.scene
res["scene_camera"] = sc.camera.name if sc.camera else None
if sc.camera:
    res["scene_camera_clip_start"] = sc.camera.data.clip_start
    res["scene_camera_clip_end"] = sc.camera.data.clip_end
    res["scene_camera_type"] = sc.camera.data.type
res["object_count_factory"] = len(bpy.data.objects)
print("PROBE_JSON " + json.dumps({"id": "P16", "result": res}, ensure_ascii=False))
