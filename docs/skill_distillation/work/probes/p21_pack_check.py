"""P21 / D051 + 框架检查点 D: 打包自检的可测口径（pack_all / packed_file / size>0 / 外部库计数）。"""
import json, os, tempfile, bpy
tmp = tempfile.gettempdir()
src = os.path.join(tmp, "probe_pack_a.png")
img = bpy.data.images.new("P_pack", 16, 16, alpha=True)
img.filepath_raw = src
img.file_format = "PNG"
img.save()
res = {"pack_all_operator": hasattr(bpy.ops.file, "pack_all")}
res["before_pack"] = {"source": img.source, "packed": bool(img.packed_file), "size": list(img.size)}
try:
    r = bpy.ops.file.pack_all()
    res["pack_all_ret"] = list(r)
except Exception as e:
    res["pack_all_error"] = type(e).__name__ + ": " + str(e)
img = bpy.data.images.get("P_pack")
res["after_pack"] = {"source": img.source, "packed": bool(img.packed_file), "size": list(img.size)}
# 口径：统计 source==FILE 的图，packed_file 非空且 size>0
file_imgs = [i for i in bpy.data.images if i.source == "FILE"]
res["file_image_count"] = len(file_imgs)
res["packed_ok_count"] = len([i for i in file_imgs if i.packed_file and i.size[0] > 0])
res["empty_images"] = [i.name for i in file_imgs if i.size[0] == 0]
res["external_libraries"] = len(bpy.data.libraries)
res["filepath_after_pack_keeps_abs_path"] = img.filepath
print("PROBE_JSON " + json.dumps({"id": "P21", "result": res}, ensure_ascii=False))
