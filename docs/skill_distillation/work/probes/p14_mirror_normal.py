"""P14 / doc03 #16 + D049: 镜像后法线符号、遮罩公式的前提、内侧面误选。"""
import json, bpy
from mathutils import Vector

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(2.0, 0.0, 0.0))
ob = bpy.context.object
empty = bpy.data.objects.new("MIRROR_ORIGIN", None)
bpy.context.scene.collection.objects.link(empty)
mod = ob.modifiers.new("Mirror_X", "MIRROR")
mod.use_axis[0] = True
mod.mirror_object = empty
bpy.context.view_layer.objects.active = ob
bpy.ops.object.modifier_apply(modifier="Mirror_X")
me = ob.data
res = {"vertex_count_after_mirror": len(me.vertices)}
faces = []
for poly in me.polygons:
    c = poly.center
    n = poly.normal
    if abs(n.x) > 0.9:
        faces.append({"cx": round(c.x, 3), "nx": round(n.x, 3)})
res["x_facing_faces"] = sorted(faces, key=lambda d: (d["cx"], d["nx"]))
res["right_side_max_nx"] = max((f["nx"] for f in faces if f["cx"] > 0), default=None)
res["left_side_max_nx"] = max((f["nx"] for f in faces if f["cx"] < 0), default=None)
selected = [f for f in faces if f["nx"] > 0.65]
res["mask_nx_gt_0_65_hits"] = selected
res["mask_hits_left_side"] = [f for f in selected if f["cx"] < 0]
# 旋转后 object 空间法线不变，world 空间法线变了
obj_normals_before = [round(p.normal.x, 3) for p in me.polygons if abs(p.normal.x) > 0.9]
ob.rotation_euler = (0.0, 0.0, 1.0471975512)
bpy.context.view_layer.update()
mw = ob.matrix_world
world_normals = [tuple(round(v, 3) for v in (mw.to_3x3() @ p.normal).normalized())
                 for p in me.polygons if abs(p.normal.x) > 0.9]
obj_normals_after = [round(p.normal.x, 3) for p in me.polygons if abs(p.normal.x) > 0.9]
res["objspace_normal_x_before_rot"] = obj_normals_before
res["objspace_normal_x_after_rot"] = obj_normals_after
res["world_normal_after_rotZ60"] = world_normals
print("PROBE_JSON " + json.dumps({"id": "P14", "result": res}, ensure_ascii=False))
