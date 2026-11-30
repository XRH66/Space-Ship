"""P05 / doc03 #7 + D047: bpy.ops.ed.undo_push 在无头下的行为。"""
import json, bpy
res = {"has_undo_push": hasattr(bpy.ops.ed, "undo_push"), "has_undo": hasattr(bpy.ops.ed, "undo")}
try:
    r = bpy.ops.ed.undo_push(message="probe push")
    res["undo_push_ret"] = list(r)
except Exception as e:
    res["undo_push_error"] = type(e).__name__ + ": " + str(e)
# 造两步：push 后再加物体，看 undo 能否回到 push 点
bpy.ops.mesh.primitive_cube_add()
try:
    bpy.ops.ed.undo_push(message="step1")
except Exception as e:
    res["undo_push_2_error"] = type(e).__name__ + ": " + str(e)
n_after_cube = len(bpy.data.objects)
bpy.ops.mesh.primitive_uv_sphere_add()
n_after_sphere = len(bpy.data.objects)
try:
    bpy.ops.ed.undo()
    res["undo_ret"] = "ok"
except Exception as e:
    res["undo_error"] = type(e).__name__ + ": " + str(e)
res.update({"objects_after_cube": n_after_cube, "objects_after_sphere": n_after_sphere,
            "objects_after_undo": len(bpy.data.objects)})
print("PROBE_JSON " + json.dumps({"id": "P05", "result": res}, ensure_ascii=False))
