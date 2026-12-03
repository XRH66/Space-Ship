"""MF1 返工2 · 运动方向探针（世界空间版）。

返工1 的公式在非等比缩放下也会错：投影在局部空间做，换回世界就不再垂直。
所以改成：P_w = M·P_l，n_w = normalize((M^-1)^T n_l)，
          v_w = a × (P_w - c)，m_w = normalize(v_w - (v_w·n_w) n_w)，
          m_l = normalize(M^-1 · m_w)   （存局部，消费侧用 M 换回世界）。

用例：门板（绕竖直铰轴，面内零滑动）、销轴（切向滑动）、销轴非等比缩放（本轮新增）。

用法：blender -b --factory-startup --python-exit-code 1 \
        --python-expr "import sys; sys.dont_write_bytecode=True" \
        --python motion_probe.py -- --out <json>
"""
import bpy, json, sys, math, os
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[argv.index("--out") + 1] if "--out" in argv else None
EPS = 1e-6
A_AXIS = Vector((0.0, 0.0, 1.0))
C_CENTER = Vector((0.0, 0.0, 0.0))


def build_group():
    ng = bpy.data.node_groups.new("MF1_MotionWorld", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi = ng.nodes.new("NodeGroupInput"); gi.location = (-1500, 0)
    go = ng.nodes.new("NodeGroupOutput"); go.location = (1200, 0)

    so = ng.nodes.new("GeometryNodeSelfObject"); so.location = (-1500, -300)
    oi = ng.nodes.new("GeometryNodeObjectInfo"); oi.location = (-1300, -300)
    oi.inputs["As Instance"].default_value = False
    ng.links.new(so.outputs["Self Object"], oi.inputs["Object"])
    inv = ng.nodes.new("FunctionNodeInvertMatrix"); inv.location = (-1100, -300)
    ng.links.new(oi.outputs["Transform"], inv.inputs["Matrix"])
    invt = ng.nodes.new("FunctionNodeTransposeMatrix"); invt.location = (-920, -300)
    ng.links.new(inv.outputs["Matrix"], invt.inputs["Matrix"])

    # 世界法线
    nrm = ng.nodes.new("GeometryNodeInputNormal"); nrm.location = (-1100, -560)
    nwr = ng.nodes.new("FunctionNodeTransformDirection"); nwr.location = (-760, -560)
    ng.links.new(nrm.outputs["Normal"], nwr.inputs["Direction"])
    ng.links.new(invt.outputs["Matrix"], nwr.inputs["Transform"])
    nw = ng.nodes.new("ShaderNodeVectorMath"); nw.operation = "NORMALIZE"; nw.location = (-580, -560)
    ng.links.new(nwr.outputs["Direction"], nw.inputs[0])

    # 世界位置 P_w = M · P_l
    pos = ng.nodes.new("GeometryNodeInputPosition"); pos.location = (-1100, -760)
    pw = ng.nodes.new("FunctionNodeTransformPoint"); pw.location = (-760, -760)
    ng.links.new(pos.outputs["Position"], pw.inputs["Vector"])
    ng.links.new(oi.outputs["Transform"], pw.inputs["Transform"])

    # v_w = a × (P_w − c)
    cc = ng.nodes.new("FunctionNodeInputVector"); cc.location = (-1100, -940)
    cc.vector = (C_CENTER.x, C_CENTER.y, C_CENTER.z)
    ax = ng.nodes.new("FunctionNodeInputVector"); ax.location = (-1100, -1100)
    ax.vector = (A_AXIS.x, A_AXIS.y, A_AXIS.z)
    dd = ng.nodes.new("ShaderNodeVectorMath"); dd.operation = "SUBTRACT"; dd.location = (-580, -820)
    ng.links.new(pw.outputs["Vector"], dd.inputs[0])
    ng.links.new(cc.outputs["Vector"], dd.inputs[1])
    vw = ng.nodes.new("ShaderNodeVectorMath"); vw.operation = "CROSS_PRODUCT"; vw.location = (-390, -880)
    ng.links.new(ax.outputs["Vector"], vw.inputs[0])
    ng.links.new(dd.outputs["Vector"], vw.inputs[1])

    # 投影到世界切平面
    dp = ng.nodes.new("ShaderNodeVectorMath"); dp.operation = "DOT_PRODUCT"; dp.location = (-200, -800)
    ng.links.new(vw.outputs["Vector"], dp.inputs[0])
    ng.links.new(nw.outputs["Vector"], dp.inputs[1])
    mp = ng.nodes.new("ShaderNodeVectorMath"); mp.operation = "SCALE"; mp.location = (-20, -800)
    ng.links.new(nw.outputs["Vector"], mp.inputs[0])
    ng.links.new(dp.outputs["Value"], mp.inputs[3])
    sp = ng.nodes.new("ShaderNodeVectorMath"); sp.operation = "SUBTRACT"; sp.location = (150, -800)
    ng.links.new(vw.outputs["Vector"], sp.inputs[0])
    ng.links.new(mp.outputs["Vector"], sp.inputs[1])
    lp = ng.nodes.new("ShaderNodeVectorMath"); lp.operation = "LENGTH"; lp.location = (330, -920)
    ng.links.new(sp.outputs["Vector"], lp.inputs[0])
    gtp = ng.nodes.new("ShaderNodeMath"); gtp.operation = "GREATER_THAN"; gtp.location = (510, -920)
    ng.links.new(lp.outputs["Value"], gtp.inputs[0]); gtp.inputs[1].default_value = EPS
    mxp = ng.nodes.new("ShaderNodeMath"); mxp.operation = "MAXIMUM"; mxp.location = (510, -1040)
    ng.links.new(lp.outputs["Value"], mxp.inputs[0]); mxp.inputs[1].default_value = EPS
    dvp = ng.nodes.new("ShaderNodeMath"); dvp.operation = "DIVIDE"; dvp.location = (690, -1040)
    dvp.inputs[0].default_value = 1.0
    ng.links.new(mxp.outputs["Value"], dvp.inputs[1])
    scp = ng.nodes.new("ShaderNodeVectorMath"); scp.operation = "SCALE"; scp.location = (690, -800)
    ng.links.new(sp.outputs["Vector"], scp.inputs[0])
    ng.links.new(dvp.outputs["Value"], scp.inputs[3])
    mskp = ng.nodes.new("ShaderNodeVectorMath"); mskp.operation = "SCALE"; mskp.location = (870, -800)
    ng.links.new(scp.outputs["Vector"], mskp.inputs[0])
    ng.links.new(gtp.outputs["Value"], mskp.inputs[3])

    # 换回局部
    ml = ng.nodes.new("FunctionNodeTransformDirection"); ml.location = (1050, -800)
    ng.links.new(mskp.outputs["Vector"], ml.inputs["Direction"])
    ng.links.new(inv.outputs["Matrix"], ml.inputs["Transform"])
    mln = ng.nodes.new("ShaderNodeVectorMath"); mln.operation = "NORMALIZE"; mln.location = (1230, -800)
    ng.links.new(ml.outputs["Direction"], mln.inputs[0])
    mfin = ng.nodes.new("ShaderNodeVectorMath"); mfin.operation = "SCALE"; mfin.location = (1410, -800)
    ng.links.new(mln.outputs["Vector"], mfin.inputs[0])
    ng.links.new(gtp.outputs["Value"], mfin.inputs[3])

    s1 = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    s1.data_type = "FLOAT_VECTOR"; s1.domain = "POINT"; s1.location = (600, 240)
    s1.inputs["Name"].default_value = "motion_t"
    ng.links.new(gi.outputs["Geometry"], s1.inputs["Geometry"])
    ng.links.new(mfin.outputs["Vector"], s1.inputs["Value"])
    s2 = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    s2.data_type = "FLOAT"; s2.domain = "POINT"; s2.location = (600, 60)
    s2.inputs["Name"].default_value = "motion_valid"
    ng.links.new(s1.outputs["Geometry"], s2.inputs["Geometry"])
    ng.links.new(gtp.outputs["Value"], s2.inputs["Value"])
    s3 = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    s3.data_type = "FLOAT"; s3.domain = "POINT"; s3.location = (600, -120)
    s3.inputs["Name"].default_value = "motion_proj_len"
    ng.links.new(s2.outputs["Geometry"], s3.inputs["Geometry"])
    ng.links.new(lp.outputs["Value"], s3.inputs["Value"])
    ng.links.new(s3.outputs["Geometry"], go.inputs["Geometry"])
    return ng


def truth(P_w, n_w):
    v = A_AXIS.cross(P_w - C_CENTER)
    proj = v - n_w * v.dot(n_w)
    L = proj.length
    return (Vector((0, 0, 0)), L) if L < 1e-5 else (proj / L, L)


def old_formula(n_w):
    c = A_AXIS.cross(n_w)
    return c.normalized() if c.length > 1e-9 else Vector((0, 0, 0))


def analyse(obj, label, out):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    M = obj.matrix_world.copy()
    A = M.to_3x3()
    NM = A.inverted_safe().transposed()
    at = me.attributes["motion_t"]
    alp = me.attributes["motion_proj_len"]

    new_err = 0.0; old_err = 0.0; n_valid = 0; no_slide = 0; proj_max = 0.0; worst = None
    for i, dat in enumerate(at.data):
        P_l = Vector(me.vertices[i].co)
        n_l = Vector(me.vertices[i].normal)
        P_w = M @ P_l
        n_w = (NM @ n_l).normalized()
        m_t, L = truth(P_w, n_w)
        c = A @ Vector(dat.vector)
        m_g = c.normalized() if c.length > 0 else Vector((0, 0, 0))
        proj_max = max(proj_max, alp.data[i].value)
        if L < 1e-5:
            no_slide += 1
            if m_g.length > new_err:
                new_err = m_g.length; worst = i
        else:
            n_valid += 1
            e = (m_g - m_t).length
            if e > new_err:
                new_err = e; worst = i
        old_err = max(old_err, (old_formula(n_w) - m_t).length)

    out[label] = {"verts": len(me.vertices), "valid": n_valid, "no_slide": no_slide,
                  "new_vs_truth_max_err": new_err, "old_vs_truth_max_err": old_err,
                  "proj_len_max": proj_max, "worst_vert": worst}
    ev.to_mesh_clear()


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ng = build_group()
    res = {"blender": bpy.app.version_string, "eps": EPS, "axis": list(A_AXIS), "cases": {}}

    bpy.ops.mesh.primitive_grid_add(x_subdivisions=8, y_subdivisions=8, size=2.0)
    door = bpy.context.object; door.name = "Door"
    door.data.transform(Matrix.Rotation(math.radians(90), 4, "X"))

    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.5, depth=1.0, end_fill_type="NOTHING")
    pin = bpy.context.object; pin.name = "Pin"

    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.5, depth=1.0, end_fill_type="NOTHING")
    pin_ns = bpy.context.object; pin_ns.name = "PinNonUniform"
    pin_ns.rotation_euler = (0, 0, math.radians(20)); pin_ns.scale = (1.0, 2.0, 1.0)

    for o in (door, pin, pin_ns):
        o.modifiers.new("motion", "NODES").node_group = ng
    bpy.context.view_layer.update()

    analyse(door, "door", res["cases"])
    analyse(pin, "pin", res["cases"])
    analyse(pin_ns, "pin_nonuniform", res["cases"])

    print("DSH_RESULT " + json.dumps(res, ensure_ascii=False))
    if OUT:
        os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
        with open(OUT, "w", encoding="utf-8") as fh:
            json.dump(res, fh, ensure_ascii=False, indent=2)
        print("WROTE " + os.path.abspath(OUT))


main()