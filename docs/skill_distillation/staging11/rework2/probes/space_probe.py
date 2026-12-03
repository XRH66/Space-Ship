"""MF1 返工2 · 空间探针：世界空间算下坡方向，再换回局部。

为什么不能「把 g 换到局部再投影」：局部空间的垂直，在非等比缩放下换回世界就不再垂直。
所以按法线与切向量分别变换：
  n_w  = normalize( (M^-1)^T · n_l )        ← 法线用逆转置
  t_w  = normalize( g - (g·n_w) n_w )        ← 在世界空间投影
  t_l  = normalize( M^-1 · t_w )             ← 切向量用逆矩阵换回局部

用法：blender -b --factory-startup --python-exit-code 1 \
        --python-expr "import sys; sys.dont_write_bytecode=True" \
        --python space_probe.py -- --out <json>

注意：本文件被 lead_scale_probe.py 用 exec 截取到 build_group_old 之前为止，
      因此 build_group 之前只放导入与常量，不依赖后面的函数。
"""
import bpy, json, sys, math, os
from mathutils import Vector, Matrix, Euler

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[argv.index("--out") + 1] if "--out" in argv else None
EPS = 1e-9
G = Vector((0.0, 0.0, -1.0))


def build_group(debug_nw=False):
    """世界空间计算版。属性存**物体空间**（消费侧用 M 换回世界即得真值）。

    debug_nw=True 时额外存 slope_nw（GN 的世界法线），只用于对账；
    默认 False，保证「最后一个 FACE 向量属性」仍是 slope_t_face
    ——主控的 lead_scale_probe.py 正是按这个规则取属性的。
    """
    ng = bpy.data.node_groups.new("MF1_SlopeWorld2", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi = ng.nodes.new("NodeGroupInput"); gi.location = (-1400, 0)
    go = ng.nodes.new("NodeGroupOutput"); go.location = (1100, 0)

    # ---- 世界矩阵与它的逆转置
    so = ng.nodes.new("GeometryNodeSelfObject"); so.location = (-1400, -300)
    oi = ng.nodes.new("GeometryNodeObjectInfo"); oi.location = (-1200, -300)
    oi.inputs["As Instance"].default_value = False
    ng.links.new(so.outputs["Self Object"], oi.inputs["Object"])
    inv = ng.nodes.new("FunctionNodeInvertMatrix"); inv.location = (-1000, -300)
    ng.links.new(oi.outputs["Transform"], inv.inputs["Matrix"])
    invt = ng.nodes.new("FunctionNodeTransposeMatrix"); invt.location = (-820, -300)
    ng.links.new(inv.outputs["Matrix"], invt.inputs["Matrix"])

    # ---- 世界法线
    nrm = ng.nodes.new("GeometryNodeInputNormal"); nrm.location = (-1000, -560)
    nw_raw = ng.nodes.new("FunctionNodeTransformDirection"); nw_raw.location = (-650, -560)
    ng.links.new(nrm.outputs["Normal"], nw_raw.inputs["Direction"])
    ng.links.new(invt.outputs["Matrix"], nw_raw.inputs["Transform"])
    nw = ng.nodes.new("ShaderNodeVectorMath"); nw.operation = "NORMALIZE"; nw.location = (-470, -560)
    ng.links.new(nw_raw.outputs["Direction"], nw.inputs[0])

    # ---- 世界空间下坡
    gvec = ng.nodes.new("FunctionNodeInputVector"); gvec.location = (-1000, -760)
    gvec.vector = (G.x, G.y, G.z)
    dotw = ng.nodes.new("ShaderNodeVectorMath"); dotw.operation = "DOT_PRODUCT"; dotw.location = (-290, -660)
    ng.links.new(gvec.outputs["Vector"], dotw.inputs[0])
    ng.links.new(nw.outputs["Vector"], dotw.inputs[1])
    mulw = ng.nodes.new("ShaderNodeVectorMath"); mulw.operation = "SCALE"; mulw.location = (-110, -660)
    ng.links.new(nw.outputs["Vector"], mulw.inputs[0])
    ng.links.new(dotw.outputs["Value"], mulw.inputs[3])
    subw = ng.nodes.new("ShaderNodeVectorMath"); subw.operation = "SUBTRACT"; subw.location = (70, -660)
    ng.links.new(gvec.outputs["Vector"], subw.inputs[0])
    ng.links.new(mulw.outputs["Vector"], subw.inputs[1])
    lenw = ng.nodes.new("ShaderNodeVectorMath"); lenw.operation = "LENGTH"; lenw.location = (250, -780)
    ng.links.new(subw.outputs["Vector"], lenw.inputs[0])
    gtw = ng.nodes.new("ShaderNodeMath"); gtw.operation = "GREATER_THAN"; gtw.location = (430, -780)
    ng.links.new(lenw.outputs["Value"], gtw.inputs[0]); gtw.inputs[1].default_value = EPS
    mxw = ng.nodes.new("ShaderNodeMath"); mxw.operation = "MAXIMUM"; mxw.location = (430, -900)
    ng.links.new(lenw.outputs["Value"], mxw.inputs[0]); mxw.inputs[1].default_value = EPS
    dvw = ng.nodes.new("ShaderNodeMath"); dvw.operation = "DIVIDE"; dvw.location = (610, -900)
    dvw.inputs[0].default_value = 1.0
    ng.links.new(mxw.outputs["Value"], dvw.inputs[1])
    scw = ng.nodes.new("ShaderNodeVectorMath"); scw.operation = "SCALE"; scw.location = (610, -660)
    ng.links.new(subw.outputs["Vector"], scw.inputs[0])
    ng.links.new(dvw.outputs["Value"], scw.inputs[3])
    mskw = ng.nodes.new("ShaderNodeVectorMath"); mskw.operation = "SCALE"; mskw.location = (790, -660)
    ng.links.new(scw.outputs["Vector"], mskw.inputs[0])
    ng.links.new(gtw.outputs["Value"], mskw.inputs[3])

    # ---- 换回局部（切向量用 M^-1）并归一
    tloc = ng.nodes.new("FunctionNodeTransformDirection"); tloc.location = (970, -660)
    ng.links.new(mskw.outputs["Vector"], tloc.inputs["Direction"])
    ng.links.new(inv.outputs["Matrix"], tloc.inputs["Transform"])
    tlocn = ng.nodes.new("ShaderNodeVectorMath"); tlocn.operation = "NORMALIZE"; tlocn.location = (1150, -660)
    ng.links.new(tloc.outputs["Direction"], tlocn.inputs[0])
    # 再乘一次 valid：归零点的归一化结果仍应是 0
    tfin = ng.nodes.new("ShaderNodeVectorMath"); tfin.operation = "SCALE"; tfin.location = (1330, -660)
    ng.links.new(tlocn.outputs["Vector"], tfin.inputs[0])
    ng.links.new(gtw.outputs["Value"], tfin.inputs[3])

    # ---- 存属性（点域 + 面域）
    sp = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    sp.data_type = "FLOAT_VECTOR"; sp.domain = "POINT"; sp.location = (700, 320)
    sp.inputs["Name"].default_value = "slope_t"
    ng.links.new(gi.outputs["Geometry"], sp.inputs["Geometry"])
    ng.links.new(tfin.outputs["Vector"], sp.inputs["Value"])
    sv = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    sv.data_type = "FLOAT"; sv.domain = "POINT"; sv.location = (700, 140)
    sv.inputs["Name"].default_value = "slope_valid"
    ng.links.new(sp.outputs["Geometry"], sv.inputs["Geometry"])
    ng.links.new(gtw.outputs["Value"], sv.inputs["Value"])
    sf = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    sf.data_type = "FLOAT_VECTOR"; sf.domain = "FACE"; sf.location = (700, -40)
    sf.inputs["Name"].default_value = "slope_t_face"
    ng.links.new(sv.outputs["Geometry"], sf.inputs["Geometry"])
    ng.links.new(tfin.outputs["Vector"], sf.inputs["Value"])
    svf = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    svf.data_type = "FLOAT"; svf.domain = "FACE"; svf.location = (700, -220)
    svf.inputs["Name"].default_value = "slope_valid_face"
    ng.links.new(sf.outputs["Geometry"], svf.inputs["Geometry"])
    ng.links.new(gtw.outputs["Value"], svf.inputs["Value"])
    if debug_nw:
        sn = ng.nodes.new("GeometryNodeStoreNamedAttribute")
        sn.data_type = "FLOAT_VECTOR"; sn.domain = "FACE"; sn.location = (700, -400)
        sn.inputs["Name"].default_value = "slope_nw"
        ng.links.new(svf.outputs["Geometry"], sn.inputs["Geometry"])
        ng.links.new(nw.outputs["Vector"], sn.inputs["Value"])
        ng.links.new(sn.outputs["Geometry"], go.inputs["Geometry"])
    else:
        ng.links.new(svf.outputs["Geometry"], go.inputs["Geometry"])
    return ng


def build_group_old():
    """返工 1 的做法：把 g 换到局部、在局部空间投影。非等比缩放下会错，用作对照。"""
    ng = bpy.data.node_groups.new("MF1_SlopeLocal", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi = ng.nodes.new("NodeGroupInput")
    go = ng.nodes.new("NodeGroupOutput"); go.location = (700, 0)
    so = ng.nodes.new("GeometryNodeSelfObject")
    oi = ng.nodes.new("GeometryNodeObjectInfo"); oi.inputs["As Instance"].default_value = False
    ng.links.new(so.outputs["Self Object"], oi.inputs["Object"])
    inv = ng.nodes.new("FunctionNodeInvertMatrix")
    ng.links.new(oi.outputs["Transform"], inv.inputs["Matrix"])
    gvec = ng.nodes.new("FunctionNodeInputVector"); gvec.location = (-900, -400)
    gvec.vector = (G.x, G.y, G.z)
    gdir = ng.nodes.new("FunctionNodeTransformDirection")
    ng.links.new(gvec.outputs["Vector"], gdir.inputs["Direction"])
    ng.links.new(inv.outputs["Matrix"], gdir.inputs["Transform"])
    gn = ng.nodes.new("ShaderNodeVectorMath"); gn.operation = "NORMALIZE"
    ng.links.new(gdir.outputs["Direction"], gn.inputs[0])
    nrm = ng.nodes.new("GeometryNodeInputNormal"); nrm.location = (-900, -600)
    d = ng.nodes.new("ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"
    ng.links.new(gn.outputs["Vector"], d.inputs[0])
    ng.links.new(nrm.outputs["Normal"], d.inputs[1])
    mul = ng.nodes.new("ShaderNodeVectorMath"); mul.operation = "SCALE"
    ng.links.new(nrm.outputs["Normal"], mul.inputs[0])
    ng.links.new(d.outputs["Value"], mul.inputs[3])
    sub = ng.nodes.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"
    ng.links.new(gn.outputs["Vector"], sub.inputs[0])
    ng.links.new(mul.outputs["Vector"], sub.inputs[1])
    nn = ng.nodes.new("ShaderNodeVectorMath"); nn.operation = "NORMALIZE"
    ng.links.new(sub.outputs["Vector"], nn.inputs[0])
    sf = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    sf.data_type = "FLOAT_VECTOR"; sf.domain = "FACE"
    sf.inputs["Name"].default_value = "slope_t_face"
    ng.links.new(gi.outputs["Geometry"], sf.inputs["Geometry"])
    ng.links.new(nn.outputs["Vector"], sf.inputs["Value"])
    sp = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    sp.data_type = "FLOAT_VECTOR"; sp.domain = "POINT"
    sp.inputs["Name"].default_value = "slope_t"
    ng.links.new(sf.outputs["Geometry"], sp.inputs["Geometry"])
    ng.links.new(nn.outputs["Vector"], sp.inputs["Value"])
    ng.links.new(sp.outputs["Geometry"], go.inputs["Geometry"])
    return ng


def truth_world(n_world):
    d = G.dot(n_world)
    raw = G - n_world * d
    L = raw.length
    return (Vector((0, 0, 0)) if L < 1e-7 else raw / L)


def analyse(obj, label, out, group_face_name="slope_t_face", group_point_name="slope_t"):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    M = obj.matrix_world.to_3x3()
    NM = M.inverted_safe().transposed()

    res = {"label": label, "verts": len(me.vertices), "faces": len(me.polygons), "domains": {}}

    def run(attr_name, normal_getter, count):
        at = me.attributes.get(attr_name)
        if at is None:
            return None
        errs = []; downs = []; deg = 0
        errs_well = []
        errs_safe = []
        worst_proj = 9.0
        for i in range(count):
            nw = (NM @ Vector(normal_getter(i))).normalized()
            d_raw = G.dot(nw)
            proj_len = (G - nw * d_raw).length   # |t_w| 未归一前的长度 = 面与水平的「夹角正弦」
            tw = truth_world(nw)
            if tw.length < 1e-7:
                deg += 1
                continue
            c = M @ Vector(at.data[i].vector)
            c = c.normalized() if c.length > 0 else Vector((0, 0, 0))
            e = (c - tw).length
            errs.append(e)
            if proj_len >= 1e-2:
                errs_well.append(e)
            if proj_len >= 0.1:
                errs_safe.append(e)
            if e > 0 and proj_len < worst_proj:
                pass
            if e >= max(errs) if errs else False:
                worst_proj = min(worst_proj, proj_len)
            downs.append(c.dot(G))
        errs.sort()
        n = len(errs)
        return {"n": n, "degenerate": deg,
                "n_well_conditioned": len(errs_well),
                "max_err_excl_near_tangent": (max(errs_well) if errs_well else 0.0),
                "n_proj_ge_0_1": len(errs_safe),
                "max_err_proj_ge_0_1": (max(errs_safe) if errs_safe else 0.0),
                "max_err": (errs[-1] if n else 0.0),
                "p50": (errs[n // 2] if n else 0.0),
                "over_5deg": sum(1 for e in errs if e > 0.087),
                "uphill": sum(1 for v in downs if v < -1e-6)}

    res["domains"]["FACE"] = run(group_face_name, lambda i: me.polygons[i].normal, len(me.polygons))

    # GN 的路面法线 vs Blender 多边形的面法线：两条计算路径的差异
    an = me.attributes.get("slope_nw")
    if an is not None:
        worst_ang = 0.0
        for i in range(len(me.polygons)):
            a = Vector(an.data[i].vector)
            b = (NM @ Vector(me.polygons[i].normal)).normalized()
            if a.length < 0.5:
                continue
            ang = math.degrees(math.acos(max(-1.0, min(1.0, a.normalized().dot(b)))))
            worst_ang = max(worst_ang, ang)
        res["normal_path_deg"] = {"max_deg": worst_ang, "max_rad": math.radians(worst_ang)}

        # 决定性复核：用 GN 自己存下的世界法线当基准，再算一次真值。
        # 若这里降到 1e-7 量级，说明变换与投影公式精确，残差来自「两条法线来源」的差异。
        worst_self = 0.0
        for i in range(len(me.polygons)):
            nw_s = Vector(an.data[i].vector)
            if nw_s.length < 0.5:
                continue
            nw_s.normalize()
            tw_s = truth_world(nw_s)
            if tw_s.length < 1e-7:
                continue
            c = M @ Vector(me.attributes[group_face_name].data[i].vector)
            c = c.normalized() if c.length > 0 else Vector((0, 0, 0))
            worst_self = max(worst_self, (c - tw_s).length)
        res["max_err_self_normal"] = worst_self
    res["domains"]["POINT"] = run(group_point_name, lambda i: me.vertices[i].normal, len(me.vertices))

    # 顶点法线与邻接面法线的夹角（端棱诊断）
    tilt = []
    for i in range(len(me.vertices)):
        nv = (NM @ Vector(me.vertices[i].normal)).normalized()
        best = 0.0
        for poly in me.polygons:
            if i in poly.vertices:
                nf = (NM @ Vector(poly.normal)).normalized()
                ang = math.degrees(math.acos(max(-1.0, min(1.0, nv.dot(nf)))))
                best = max(best, ang)
        tilt.append(best)
    if tilt:
        res["vertex_normal_vs_face_deg"] = {"max_deg": max(tilt), "mean_deg": sum(tilt) / len(tilt)}
    ev.to_mesh_clear()
    out[label] = res


def new_obj(factory):
    bpy.ops.object.select_all(action="DESELECT")
    factory()
    return bpy.context.object


def cyl_side():
    return new_obj(lambda: bpy.ops.mesh.primitive_cylinder_add(
        vertices=32, radius=1.0, depth=2.0, end_fill_type="NOTHING"))


def cyl_capped():
    return new_obj(lambda: bpy.ops.mesh.primitive_cylinder_add(
        vertices=32, radius=1.0, depth=2.0, end_fill_type="NGON"))


def sphere():
    return new_obj(lambda: bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1.0))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ng = build_group(debug_nw=True)   # 本探针要对账法线源，开调试属性
    ng_old = build_group_old()
    res = {"blender": bpy.app.version_string, "eps": EPS, "g_world": list(G), "cases": {}}

    # 基础五例（返工 1 的回归集）
    a = cyl_side(); a.name = "A_no_rot"
    b = cyl_side(); b.name = "B_rotX90"; b.rotation_euler = Euler((math.radians(90), 0, 0), "XYZ")
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.object.empty_add(type="PLAIN_AXES"); empty = bpy.context.object; empty.name = "P_yaw30"
    empty.rotation_euler = Euler((0, math.radians(30), 0), "XYZ")
    c = cyl_side(); c.name = "C_parented"; c.parent = empty
    c.rotation_euler = Euler((0, 0, math.radians(45)), "XYZ"); c.location = (1.0, 0.0, 0.5)
    e = cyl_side(); e.name = "D_scaled_rot"
    e.rotation_euler = Euler((0, math.radians(20), 0), "XYZ"); e.scale = (1.0, 1.0, 2.0)
    f = cyl_capped(); f.name = "E_capped"

    # 非等比缩放（本轮重点）
    s1 = sphere(); s1.name = "F_sphere_ns_tilt"; s1.rotation_euler = Euler((math.radians(30), 0, 0), "XYZ"); s1.scale = (1, 1, 3)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.object.empty_add(type="PLAIN_AXES"); empty2 = bpy.context.object; empty2.name = "P_yaw40"
    empty2.rotation_euler = Euler((0, math.radians(40), 0), "XYZ")
    s2 = sphere(); s2.name = "G_sphere_ns_parent"; s2.parent = empty2
    s2.rotation_euler = Euler((0, 0, math.radians(45)), "XYZ"); s2.scale = (2, 1, 1)
    m1 = cyl_side(); m1.name = "H_cyl_mirror"
    m1.rotation_euler = Euler((math.radians(60), 0, 0), "XYZ"); m1.scale = (-1, 1, 1)
    s3 = sphere(); s3.name = "I_sphere_uniform"; s3.rotation_euler = Euler((math.radians(30), 0, 0), "XYZ"); s3.scale = (2, 2, 2)

    # 对照：同样的非等比球，挂旧做法
    s1o = sphere(); s1o.name = "F_OLD_sphere_ns_tilt"; s1o.rotation_euler = Euler((math.radians(30), 0, 0), "XYZ"); s1o.scale = (1, 1, 3)
    b_old = cyl_side(); b_old.name = "B_OLD_rotX90"; b_old.rotation_euler = Euler((math.radians(90), 0, 0), "XYZ")

    for o in (a, b, c, e, f, s1, s2, m1, s3):
        o.modifiers.new("slope", "NODES").node_group = ng
    for o in (s1o, b_old):
        o.modifiers.new("slope_old", "NODES").node_group = ng_old
    bpy.context.view_layer.update()

    for o, lab in ((a, "no_rot"), (b, "rot_x90"), (c, "parented"), (e, "scaled_rot_cyl"),
                   (f, "capped_pointdiag"), (s1, "sphere_ns_tilt"), (s2, "sphere_ns_parent"),
                   (m1, "cyl_mirror"), (s3, "sphere_uniform_tilt"),
                   (s1o, "OLD_sphere_ns_tilt"), (b_old, "OLD_rot_x90")):
        analyse(o, lab, res["cases"])

    print("DSH_RESULT " + json.dumps(res, ensure_ascii=False))
    if OUT:
        os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
        with open(OUT, "w", encoding="utf-8") as fh:
            json.dump(res, fh, ensure_ascii=False, indent=2)
        print("WROTE " + os.path.abspath(OUT))


main()