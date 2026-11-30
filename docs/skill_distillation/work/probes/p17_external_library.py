"""P17 / doc03 #19 + D051: 外部库引用的检查方法是否可测。"""
import json, os, tempfile, bpy
tmp = tempfile.gettempdir()
lib_path = os.path.join(tmp, "probe_lib.blend")
res = {"factory_libraries": len(bpy.data.libraries)}
# 造一个只含一个物体的库文件
bpy.ops.mesh.primitive_cube_add()
cube = bpy.context.object
cube.name = "LIB_CUBE"
bpy.ops.wm.save_as_mainfile(filepath=lib_path, copy=True)
res["lib_written"] = os.path.exists(lib_path)
with bpy.data.libraries.load(lib_path, link=True) as (src, dst):
    dst.objects = ["LIB_CUBE"]
res["libraries_after_link"] = len(bpy.data.libraries)
res["library_filepath"] = [l.filepath for l in bpy.data.libraries]
res["linked_object_names"] = [o.name for o in bpy.data.objects if o.library is not None]
# 能否摘掉库引用
for l in list(bpy.data.libraries):
    bpy.data.libraries.remove(l)
res["libraries_after_remove"] = len(bpy.data.libraries)
res["linked_objects_after_remove"] = [o.name for o in bpy.data.objects if o.library is not None]
print("PROBE_JSON " + json.dumps({"id": "P17", "result": res}, ensure_ascii=False))
