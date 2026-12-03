"""MF1 返工1 · 运动方向探针：v = a x (P - c)，再投影到切平面。

对比三方：
  A 新公式（GN 实算）：m = normalize(v - (v.n)n)，v = a x (P - c)，|proj| 太小则 m = 0
  B 旧公式（返工前）：m = normalize(a x n)，只用法线，与位置无关
  C 解析真值：同 A，用 Python 按世界坐标独立算

用例：门板（绕竖直铰轴转，板面内的点沿法线方向运动 -> 无面内滑动）
      销轴（绕自身轴转，外圆面上的点切向运动 -> 有面内滑动）
      滑轨（平移副，v 为常量方向）

用法：blender -b --factory-startup --python-exit-code 1 \
        --python-expr "import sys; sys.dont_write_bytecode=True" \
        --python motion_probe.py -- --out <json>
"""
import bpy, json, sys, math, os
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[argv.index("--out") + 1] if "--out" in argv else None
EPS = 1e-6
A_AXIS = Vector((0.0, 0.0, 1.0))   # 铰轴 / 销轴（竖直）
C_CENTER = Vector((0.0, 0.0, 0.0)) # 轴上一点
D_TRANS = Vector((1.0, 0.0, 0.0))  # 平移副方向（滑轨）


def build_group():
    ng = bpy.data.node_groups.new("MF1_Motion", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi = ng.nodes.new("NodeGroupInput"); gi.location = (-1100, 0)
    go = ng.nodes.new("NodeGroupOutput"); go.location = (900, 0)

    pos = ng.nodes.new("GeometryNodeInputPosition"); pos.location = (-1100, -300)
    cc = ng.nodes.new("FunctionNodeInputVector"); cc.location = (-1100, -460)
    cc.vector = (C_CENTER.x, C_CENTER.y, C_CENTER.z)
    ax = ng.nodes.new("FunctionNodeInputVector"); ax.location = (-1100, -620)
    ax.vector = (A_AXIS.x, A_AXIS.y, A_AXIS.z)

    d = ng.nodes.new("ShaderNodeVectorMath"); d.operation = "SUBTRACT"; d.location = (-900, -380)
    ng.links.new(pos.outputs["Position"], d.inputs[0])
    ng.links.new(cc.outputs["Vector"], d.inputs[1])

    cr = ng.nodes.new("ShaderNodeVectorMath"); cr.operation = "CROSS_PRODUCT"; cr.location = (-720, -440)
    ng.links.new(ax.outputs["Vector"], cr.inputs[0])
    ng.links.new(d.outputs["Vector"], cr.inputs[1])

    nrm = ng.nodes.new("GeometryNodeInputNormal"); nrm.location = (-720, -620)

    dot = ng.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"; dot.location = (-540, -560)
    ng.links.new(cr.outputs["Vector"], dot.inputs[0])
    ng.links.new(nrm.outputs["Normal"], dot.inputs[1])

    mul = ng.nodes.new("ShaderNodeVectorMath"); mul.operation = "SCALE"; mul.location = (-360, -560)
    ng.links.new(nrm.outputs["Normal"], mul.inputs[0])
    ng.links.new(dot.outputs["Value"], mul.inputs[3])

    sub = ng.nodes.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"; sub.location = (-180, -560)
    ng.links.new(cr.outputs["Vector"], sub.inputs[0])
    ng.links.new(mul.outputs["Vector"], sub.inputs[1])

    ln = ng.nodes.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; ln.location = (0, -680)
    ng.links.new(sub.outputs["Vector"], ln.inputs[0])
    gt = ng.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.location = (180, -680)
    ng.links.new(ln.outputs["Value"], gt.inputs[0]); gt.inputs[1].default_value = EPS
    mx = ng.nodes.new("ShaderNodeMath"); mx.operation = "MAXIMUM"; mx.location = (180, -800)
    ng.links.new(ln.outputs["Value"], mx.inputs[0]); mx.inputs[1].default_value = EPS
    dv = ng.nodes.new("ShaderNodeMath"); dv.operation = "DIVIDE"; dv.location = (360, -800)
    dv.inputs[0].default_value = 1.0
    ng.links.new(mx.outputs["Value"], dv.inputs[1])
    sc = ng.nodes.new("ShaderNodeVectorMath"); sc.operation = "SCALE"; sc.location = (360, -560)
    ng.links.new(sub.outputs["Vector"], sc.inputs[0])
    ng.links.new(dv.outputs["Value"], sc.inputs[3])
    msk = ng.nodes.new("ShaderNodeVectorMath"); msk.operation = "SCALE"; msk.location = (540, -560)
    ng.links.new(sc.outputs["Vector"], msk.inputs[0])
    ng.links.new(gt.outputs["Value"], msk.inputs[3])

    s1 = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    s1.data_type = "FLOAT_VECTOR"; s1.domain = "POINT"; s1.location = (300, 200)
    s1.inputs["Name"].default_value = "motion_t"
    ng.links.new(gi.outputs["Geometry"], s1.inputs["Geometry"])
    ng.links.new(msk.outputs["Vector"], s1.inputs["Value"])
    s2 = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    s2.data_type = "FLOAT"; s2.domain = "POINT"; s2.location = (300, 0)
    s2.inputs["Name"].default_value = "motion_valid"
    ng.links.new(s1.outputs["Geometry"], s2.inputs["Geometry"])
    ng.links.new(gt.outputs["Value"], s2.inputs["Value"])
    s3 = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    s3.data_type = "FLOAT"; s3.domain = "POINT"; s3.location = (300, -200)
    s3.inputs["Name"].default_value = "motion_proj_len"
    ng.links.new(s2.outputs["Geometry"], s3.inputs["Geometry"])
    ng.links.new(ln.outputs["Value"], s3.inputs["Value"])
    ng.links.new(s3.outputs["Geometry"], go.inputs["Geometry"])
    return ng


def truth(P, n):
    v = A_AXIS.cross(P - C_CENTER)
    proj = v - n * v.dot(n)
    L = proj.length
    return (Vector((0, 0, 0)), L) if L < 1e-5 else (proj / L, L)


def old_formula(n):
    c = A_AXIS.cross(n)
    return c.normalized() if c.length > 1e-9 else Vector((0, 0, 0))


def analyse(obj, label, out, sample_every=1):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    at = me.attributes["motion_t"]
    av = me.attributes["motion_valid"]
    alp = me.attributes["motion_proj_len"]

    new_err = 0.0; old_err = 0.0; n_valid = 0; deg = 0; proj_max = 0.0
    worst = None
    for i, dat in enumerate(at.data):
        P = Vector(me.vertices[i].co)
        n = Vector(me.vertices[i].normal).normalized()
        m_t, L = truth(P, n)
        m_g = Vector(dat.vector)
        proj_max = max(proj_max, alp.data[i].value)
        if L < 1e-5:
            deg += 1
            # 真值为「无面内滑动」：GN 应给 0
            e = m_g.length
            if e > new_err: new_err = e; worst = i
        else:
            n_valid += 1
            e = (m_g - m_t).length
            if e > new_err: new_err = e; worst = i
        o = old_formula(n)
        old_err = max(old_err, (o - m_t).length)

    out[label] = {"verts": len(me.vertices), "valid": n_valid, "no_slide": deg,
                  "new_vs_truth_max_err": new_err, "old_vs_truth_max_err": old_err,
                  "proj_len_max": proj_max, "worst_vert": worst}
    ev.to_mesh_clear()


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ng = build_group()
    res = {"blender": bpy.app.version_string, "eps": EPS,
           "axis": list(A_AXIS), "center": list(C_CENTER), "cases": {}}

    # 门板：XZ 平面，x in [0,1], z in [-1,1]，法线 ±Y
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=8, y_subdivisions=8, size=2.0)
    door = bpy.context.object; door.name = "Door"
    # 把旋转烘进网格数据，物体变换保持单位阵：本探针只测公式，不混入空间问题
    door.data.transform(Matrix.Rotation(math.radians(90), 4, "X"))

    # 销轴：圆柱侧面，半径 0.5，轴 = Z
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.5, depth=1.0, end_fill_type="NOTHING")
    pin = bpy.context.object; pin.name = "Pin"

    # 滑轨：水平板，法线 +Z，平移方向 +X
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=6, y_subdivisions=6, size=2.0)
    rail = bpy.context.object; rail.name = "Rail"

    for o in (door, pin, rail):
        m = o.modifiers.new("motion", "NODES"); m.node_group = ng
    bpy.context.view_layer.update()

    analyse(door, "door", res["cases"])
    analyse(pin, "pin", res["cases"])

    # 滑轨用平移公式，单独算（组里是回转公式，这里只验解析式）
    rail_err = 0.0
    dg = bpy.context.evaluated_depsgraph_get()
    ev = rail.evaluated_get(dg); me = ev.to_mesh()
    for i, v in enumerate(me.vertices):
        n = Vector(v.normal).normalized()
        proj = D_TRANS - n * D_TRANS.dot(n)
        L = proj.length
        m_true = proj / L if L > 1e-6 else Vector((0, 0, 0))
        rail_err = max(rail_err, (m_true - Vector((1, 0, 0))).length)
    res["cases"]["rail_translation"] = {"verts": len(me.vertices),
                                        "translation_dir": list(D_TRANS),
                                        "analytic_vs_expected": rail_err}
    ev.to_mesh_clear()

    print("DSH_RESULT " + json.dumps(res, ensure_ascii=False))
    if OUT:
        os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
        with open(OUT, "w", encoding="utf-8") as fh:
            json.dump(res, fh, ensure_ascii=False, indent=2)
        print("WROTE " + os.path.abspath(OUT))


main()