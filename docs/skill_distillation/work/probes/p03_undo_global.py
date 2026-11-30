"""P03 / doc03 #3: use_global_undo 的默认值与可控性。"""
import json, bpy
e = bpy.context.preferences.edit
res = {"background": bpy.app.background}
for k in ("use_global_undo", "undo_steps", "undo_memory_limit", "use_undo_gpu_offscreen"):
    res[k] = getattr(e, k, "<no such attr>")
e.use_global_undo = False
res["after_set_false"] = e.use_global_undo
e.use_global_undo = True
res["after_restore_true"] = e.use_global_undo
print("PROBE_JSON " + json.dumps({"id": "P03", "result": res}, ensure_ascii=False))
