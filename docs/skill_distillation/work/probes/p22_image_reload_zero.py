"""P22 / doc03 #9 续: 什么情况下才真的留下 [0, 0] 空图。"""
import json, os, tempfile, bpy
tmp = tempfile.gettempdir()
res = {}
p1 = os.path.join(tmp, "probe_z1.png")
a = bpy.data.images.new("z1", 8, 8, alpha=True)
a.filepath_raw = p1
a.file_format = "PNG"
a.save()
res["case1_new_file_size"] = list(a.size)
# case 2: 从磁盘 load，再删源文件，再 reload
p2 = os.path.join(tmp, "probe_z2.png")
b = bpy.data.images.new("z2", 8, 8, alpha=True)
b.filepath_raw = p2
b.file_format = "PNG"
b.save()
bpy.data.images.remove(b)
b = bpy.data.images.load(p2, check_existing=False)
res["case2_loaded_size"] = list(b.size)
os.remove(p2)
try:
    b.reload()
    res["case2_reload"] = "ok"
except Exception as e:
    res["case2_reload"] = type(e).__name__ + ": " + str(e)
res["case2_size_after_source_removed"] = list(b.size)
res["case2_has_data"] = bool(b.has_data)
# case 3: datablock 的 filepath 指向不存在的文件，直接 reload
c = bpy.data.images.new("z3", 8, 8, alpha=True)
c.filepath = os.path.join(tmp, "probe_z3_missing.png")
try:
    c.reload()
    res["case3_reload"] = "ok"
except Exception as e:
    res["case3_reload"] = type(e).__name__ + ": " + str(e)
res["case3_size"] = list(c.size)
res["case3_has_data"] = bool(c.has_data)
# case 4: 缺图时 pack 会怎样
try:
    c.pack()
    res["case4_pack"] = {"ok": True, "packed": bool(c.packed_file), "size": list(c.size)}
except Exception as e:
    res["case4_pack"] = {"ok": False, "error": type(e).__name__ + ": " + str(e), "size": list(c.size)}
print("PROBE_JSON " + json.dumps({"id": "P22", "result": res}, ensure_ascii=False))
