"""MF1 返工1 · 空间变换探针：世界常量（重力）进 GN 前换算到物体局部。

节点链：Self Object -> Object Info(Transform=世界矩阵，含父级) -> Invert Matrix
        -> Transform Direction(g_world) -> Normalize -> 下坡公式 -> Store Named Attribute。

验证：每个物体把存下的方向用世界矩阵换回世界坐标，与「按世界法线算的真值」逐面/逐点比。

用法：blender -b --factory-startup --python-exit-code 1 \
        --python-expr "import sys; sys.dont_write_bytecode=True" \
        --python space_probe.py -- --out <json>
"""
import bpy, json, sys, math, os
from mathutils import Matrix, Vector, Euler

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[argv.index("--out") + 1] if "--out" in argv else None
EPS = 1e-9
G = Vector((0.0, 0.0, -1.0))


def build_group():
    ng = bpy.data.node_groups.new("MF1_SlopeWorld", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi = ng.nodes.new("NodeGroupInput"); gi.location = (-1200, 0)
    go = ng.nodes.new("NodeGroupOutput"); go.location = (900, 0)

    # --- 世界矩阵（含父级）
    so = ng.nodes.new("GeometryNodeSelfObject"); so.location = (-1200, -300)
    oi = ng.nodes.new("GeometryNodeObjectInfo"); oi.location = (-1000, -300)
    oi.inputs["As Instance"].default_value = False
    ng.links.new(so.outputs["Self Object"], oi.inputs["Object"])
    inv = ng.nodes.new("FunctionNodeInvertMatrix"); inv.location = (-820, -300)
    ng.links.new(oi.outputs["Transform"], inv.inputs["Matrix"])

    # --- g_world -> g_local
    gvec = ng.nodes.new("FunctionNodeInputVector"); gvec.location = (-1000, -520)
    gvec.vector = (G.x, G.y, G.z)
    gdir = ng.nodes.new("FunctionNodeTransformDirection"); gdir.location = (-640, -520)
    ng.links.new(gvec.outputs["Vector"], gdir.inputs["Direction"])
    ng.links.new(inv.outputs["Matrix"], gdir.inputs["Transform"])
    gn = ng.nodes.new("ShaderNodeVectorMath"); gn.operation = "NORMALIZE"; gn.location = (-460, -520)
    ng.links.new(gdir.outputs["Direction"], gn.inputs[0])

    nrm = ng.nodes.new("GeometryNodeInputNormal"); nrm.location = (-1000, -740)

    d = ng.nodes.new("ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"; d.location = (-260, -640)
    ng.links.new(gn.outputs["Vector"], d.inputs[0])
    ng.links.new(nrm.outputs["Normal"], d.inputs[1])

    mul = ng.nodes.new("ShaderNodeVectorMath"); mul.operation = "SCALE"; mul.location = (-80, -640)
    ng.links.new(nrm.outputs["Normal"], mul.inputs[0])
    ng.links.new(d.outputs["Value"], mul.inputs[3])

    sub = ng.nodes.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"; sub.location = (110, -640)
    ng.links.new(gn.outputs["Vector"], sub.inputs[0])
    ng.links.new(mul.outputs["Vector"], sub.inputs[1])

    ln = ng.nodes.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; ln.location = (300, -760)
    ng.links.new(sub.outputs["Vector"], ln.inputs[0])

    gt = ng.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.location = (480, -760)
    ng.links.new(ln.outputs["Value"], gt.inputs[0]); gt.inputs[1].default_value = EPS

    mx = ng.nodes.new("ShaderNodeMath"); mx.operation = "MAXIMUM"; mx.location = (480, -880)
    ng.links.new(ln.outputs["Value"], mx.inputs[0]); mx.inputs[1].default_value = EPS

    dv = ng.nodes.new("ShaderNodeMath"); dv.operation = "DIVIDE"; dv.location = (660, -880)
    dv.inputs[0].default_value = 1.0
    ng.links.new(mx.outputs["Value"], dv.inputs[1])

    sc = ng.nodes.new("ShaderNodeVectorMath"); sc.operation = "SCALE"; sc.location = (300, -520)
    ng.links.new(sub.outputs["Vector"], sc.inputs[0])
    ng.links.new(dv.outputs["Value"], sc.inputs[3])

    msk = ng.nodes.new("ShaderNodeVectorMath"); msk.operation = "SCALE"; msk.location = (480, -520)
    ng.links.new(sc.outputs["Vector"], msk.inputs[0])
    ng.links.new(gt.outputs["Value"], msk.inputs[3])

    sp = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    sp.data_type = "FLOAT_VECTOR"; sp.domain = "POINT"; sp.location = (300, 300)
    sp.inputs["Name"].default_value = "slope_t"
    ng.links.new(gi.outputs["Geometry"], sp.inputs["Geometry"])
    ng.links.new(msk.outputs["Vector"], sp.inputs["Value"])

    sv = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    sv.data_type = "FLOAT"; sv.domain = "POINT"; sv.location = (300, 120)
    sv.inputs["Name"].default_value = "slope_valid"
    ng.links.new(sp.outputs["Geometry"], sv.inputs["Geometry"])
    ng.links.new(gt.outputs["Value"], sv.inputs["Value"])

    sf = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    sf.data_type = "FLOAT_VECTOR"; sf.domain = "FACE"; sf.location = (300, -60)
    sf.inputs["Name"].default_value = "slope_t_face"
    ng.links.new(sv.outputs["Geometry"], sf.inputs["Geometry"])
    ng.links.new(msk.outputs["Vector"], sf.inputs["Value"])

    svf = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    svf.data_type = "FLOAT"; svf.domain = "FACE"; svf.location = (300, -240)
    svf.inputs["Name"].default_value = "slope_valid_face"
    ng.links.new(sf.outputs["Geometry"], svf.inputs["Geometry"])
    ng.links.new(gt.outputs["Value"], svf.inputs["Value"])

    ng.links.new(svf.outputs["Geometry"], go.inputs["Geometry"])
    return ng


def build_group_old():
    """返工前的做法：把 g 当作物体内常量，不换空间。用作对照。"""
    ng = bpy.data.node_groups.new("MF1_SlopeOld", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi = ng.nodes.new("NodeGroupInput")
    go = ng.nodes.new("NodeGroupOutput"); go.location = (700, 0)
    gvec = ng.nodes.new("FunctionNodeInputVector"); gvec.location = (-900, -400)
    gvec.vector = (G.x, G.y, G.z)
    nrm = ng.nodes.new("GeometryNodeInputNormal"); nrm.location = (-900, -600)
    d = ng.nodes.new("ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"; d.location = (-700, -500)
    ng.links.new(gvec.outputs["Vector"], d.inputs[0])
    ng.links.new(nrm.outputs["Normal"], d.inputs[1])
    mul = ng.nodes.new("ShaderNodeVectorMath"); mul.operation = "SCALE"; mul.location = (-500, -500)
    ng.links.new(nrm.outputs["Normal"], mul.inputs[0])
    ng.links.new(d.outputs["Value"], mul.inputs[3])
    sub = ng.nodes.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"; sub.location = (-300, -500)
    ng.links.new(gvec.outputs["Vector"], sub.inputs[0])
    ng.links.new(mul.outputs["Vector"], sub.inputs[1])
    nn = ng.nodes.new("ShaderNodeVectorMath"); nn.operation = "NORMALIZE"; nn.location = (-100, -500)
    ng.links.new(sub.outputs["Vector"], nn.inputs[0])
    sf = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    sf.data_type = "FLOAT_VECTOR"; sf.domain = "FACE"; sf.location = (100, 0)
    sf.inputs["Name"].default_value = "slope_t_face"
    ng.links.new(gi.outputs["Geometry"], sf.inputs["Geometry"])
    ng.links.new(nn.outputs["Vector"], sf.inputs["Value"])
    sp = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    sp.data_type = "FLOAT_VECTOR"; sp.domain = "POINT"; sp.location = (100, -200)
    sp.inputs["Name"].default_value = "slope_t"
    ng.links.new(sf.outputs["Geometry"], sp.inputs["Geometry"])
    ng.links.new(nn.outputs["Vector"], sp.inputs["Value"])
    ng.links.new(sp.outputs["Geometry"], go.inputs["Geometry"])
    return ng


def truth_from_normal(n_world):
    """世界空间解析真值：t = normalize(g - (g.n)n)；|g - (g.n)n| 太小则无定义。"""
    d = G.dot(n_world)
    raw = G - n_world * d
    L = raw.length
    return (Vector((0, 0, 0)), 0.0) if L < 1e-7 else (raw / L, L)


def analyse(obj, label, out):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    M = obj.matrix_world.copy()
    Mlin = M.to_3x3()
    Nmat = Mlin.inverted_safe().transposed()   # 法线的正确变换（非均匀缩放也对）

    res = {"label": label, "verts": len(me.vertices), "faces": len(me.polygons),
           "matrix_world": [round(v, 6) for row in M for v in row],
           "domains": {}}

    # ---- 点域
    at = me.attributes.get("slope_t")
    av = me.attributes.get("slope_valid")
    if at:
        max_err = 0.0; n_valid = 0; deg = 0; worst = None
        for i, dat in enumerate(at.data):
            t_l = Vector(dat.vector)
            t_w = (Mlin @ t_l)
            t_w = t_w.normalized() if t_w.length > 0 else Vector((0, 0, 0))
            n_l = me.vertices[i].normal
            n_w = (Nmat @ Vector(n_l)).normalized()
            t_true, Lraw = truth_from_normal(n_w)
            e = (t_w - t_true).length
            if Lraw < 1e-7:
                deg += 1
                continue
            n_valid += 1
            if e > max_err:
                max_err = e; worst = i
        res["domains"]["POINT"] = {"max_err": max_err, "valid": n_valid, "degenerate": deg, "worst": worst}

    # ---- 面域
    af = me.attributes.get("slope_t_face")
    if af:
        max_err = 0.0; n_valid = 0; deg = 0; worst = None
        for i, dat in enumerate(af.data):
            t_l = Vector(dat.vector)
            t_w = (Mlin @ t_l)
            t_w = t_w.normalized() if t_w.length > 0 else Vector((0, 0, 0))
            n_l = me.polygons[i].normal
            n_w = (Nmat @ Vector(n_l)).normalized()
            t_true, Lraw = truth_from_normal(n_w)
            e = (t_w - t_true).length
            if Lraw < 1e-7:
                deg += 1
                continue
            n_valid += 1
            if e > max_err:
                max_err = e; worst = i
        res["domains"]["FACE"] = {"max_err": max_err, "valid": n_valid, "degenerate": deg, "worst": worst}

    # ---- 端棱平均法线诊断（点域 vs 面域在同一物体上的差）
    if at and af:
        tilt = []
        for i, dat in enumerate(at.data):
            t_l = Vector(dat.vector)
            if t_l.length < 0.5:
                continue
            t_w = (Mlin @ t_l).normalized()
            # 顶点法线 vs 其邻接面法线：角度差（度）。端棱上会出现 ~45°
            best_deg = 0.0
            n_vw = (Nmat @ Vector(me.vertices[i].normal)).normalized()
            for poly in me.polygons:
                if i in poly.vertices:
                    n_fw = (Nmat @ Vector(poly.normal)).normalized()
                    ang = math.degrees(math.acos(max(-1.0, min(1.0, n_vw.dot(n_fw)))))
                    best_deg = max(best_deg, ang)
            tilt.append(best_deg)
        if tilt:
            res["vertex_normal_vs_face_deg"] = {"verts_checked": len(tilt),
                                                "max_deg": max(tilt),
                                                "mean_deg": sum(tilt) / len(tilt)}

    ev.to_mesh_clear()
    out[label] = res


def side_cylinder(name):
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=1.0, depth=2.0, end_fill_type="NOTHING")
    o = bpy.context.object; o.name = name; return o


def capped_cylinder(name):
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=1.0, depth=2.0, end_fill_type="NGON")
    o = bpy.context.object; o.name = name; return o


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ng = build_group()
    res = {"blender": bpy.app.version_string, "eps": EPS, "g_world": list(G), "cases": {}}

    # ① 不转
    a = side_cylinder("A_no_rot")
    # ② 绕 X 转 90°
    b = side_cylinder("B_rotX90"); b.rotation_euler = Euler((math.radians(90), 0, 0), "XYZ")
    # ③ 父级绕 Y 30° + 自身绕 Z 45°
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0, 0))
    empty = bpy.context.object; empty.name = "P_yaw30"
    empty.rotation_euler = Euler((0, math.radians(30), 0), "XYZ")
    c = side_cylinder("C_parented")
    c.parent = empty
    c.rotation_euler = Euler((0, 0, math.radians(45)), "XYZ")
    c.location = (1.0, 0.0, 0.5)
    # ④ 非均匀缩放 + 旋转（验证法线的逆转置）
    e = side_cylinder("D_scaled_rot"); e.rotation_euler = Euler((0, math.radians(20), 0), "XYZ")
    e.scale = (1.0, 1.0, 2.0)
    # ⑤ 带端盖（点域端棱平均法线诊断）
    f = capped_cylinder("E_capped")

    ng_old = build_group_old()
    # 对照：同一个绕 X 转 90° 的圆柱，挂旧组（不换空间）
    b_old = side_cylinder("B_rotX90_old"); b_old.rotation_euler = Euler((math.radians(90), 0, 0), "XYZ")

    for o in (b_old,):
        m = o.modifiers.new("slope_old", "NODES"); m.node_group = ng_old
    for o in (a, b, c, e, f):
        m = o.modifiers.new("slope", "NODES"); m.node_group = ng
    bpy.context.view_layer.update()

    for o, lab in ((a, "no_rot"), (b, "rot_x90"), (c, "parented"), (e, "scaled_rot"), (f, "capped_pointdiag"), (b_old, "rot_x90_OLD_approach")):
        analyse(o, lab, res["cases"])

    print("DSH_RESULT " + json.dumps(res, ensure_ascii=False))
    if OUT:
        os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
        with open(OUT, "w", encoding="utf-8") as fh:
            json.dump(res, fh, ensure_ascii=False, indent=2)
        print("WROTE " + os.path.abspath(OUT))


main()