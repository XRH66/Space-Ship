"""P07 / doc03 #9 + D046: 打包贴图热更的三条机理（分步 try/except）。"""
import json, os, tempfile, bpy
tmp = tempfile.gettempdir()
res = {}
src = os.path.join(tmp, "probe_hotswap_src.png")
img = bpy.data.images.new("probe_src", 8, 8, alpha=True)
img.filepath_raw = src
img.file_format = "PNG"
img.save()
img.pack()
m = bpy.data.materials.new("M_hot")
m.use_nodes = True
tex = m.node_tree.nodes.new("ShaderNodeTexImage")
tex.image = img
res["step1_pack"] = {"packed": bool(img.packed_file), "size": list(img.size),
                     "source": img.source, "node_image": tex.image.name if tex.image else None}
# 1) 直接 remove：节点 image 是否被清空
bpy.data.images.remove(img)
res["step2_after_remove_node_image"] = tex.image.name if tex.image is not None else None
# 2) 无效路径 load 会怎样
bad_path = os.path.join(tmp, "no_such_file_1234.png")
try:
    bad = bpy.data.images.load(bad_path, check_existing=False)
    res["step3_invalid_load"] = {"no_exception": True, "size": list(bad.size), "has_data": bool(bad.has_data)}
except Exception as e:
    res["step3_invalid_load"] = {"no_exception": False, "error": type(e).__name__ + ": " + str(e)}
# 3) 打包后源文件失效 + unpack + reload
img2 = bpy.data.images.new("probe_src2", 8, 8, alpha=True)
src2 = os.path.join(tmp, "probe_hotswap_src2.png")
img2.filepath_raw = src2
img2.file_format = "PNG"
img2.save()
img2.pack()
os.remove(src2)
res["step4_source_removed"] = not os.path.exists(src2)
try:
    img2.unpack(method="WRITE_ORIGINAL")
    res["step4_unpack"] = "ok"
except Exception as e:
    res["step4_unpack"] = type(e).__name__ + ": " + str(e)
try:
    img2.reload()
    res["step4_reload"] = "ok"
except Exception as e:
    res["step4_reload"] = type(e).__name__ + ": " + str(e)
res["step4_size_after_reload"] = list(img2.size)
res["step4_has_data_after_reload"] = bool(img2.has_data)
res["step4_packed_after_reload"] = bool(img2.packed_file)
# 4) 正确姿势：先记节点引用，remove 后 load+pack 再回绑
tex2 = m.node_tree.nodes.new("ShaderNodeTexImage")
tex2.image = img2
node_ref = tex2
bpy.data.images.remove(img2)
res["step5_node_image_after_remove"] = tex2.image.name if tex2.image is not None else None
fresh = bpy.data.images.load(src, check_existing=False)
fresh.pack()
node_ref.image = fresh
res["step5_rebind"] = {"node_image": node_ref.image.name, "size": list(node_ref.image.size),
                       "packed": bool(node_ref.image.packed_file)}
print("PROBE_JSON " + json.dumps({"id": "P07", "result": res}, ensure_ascii=False))
