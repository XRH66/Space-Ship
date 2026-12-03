"""MF1 实测：重力沿表面的下坡方向 t = normalize(g - (g.n)n)，几何节点版。

在圆柱与 UV 球上用 GN 计算并存成点/面属性，抽样核对三条：
  |t.n| < 1e-4 ; t.z <= 0 ; 竖直侧面上 t ~= (0,0,-1)。
并统计退化点（g 与 n 平行，t 无定义）的数量与处置结果。

用法：
  blender.exe -b --factory-startup --python-exit-code 1 \
    --python-expr "import sys; sys.dont_write_bytecode=True" \
    --python downslope_probe.py -- --out <结果.json>
"""
import bpy, json, sys, math, os

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = None
if "--out" in argv:
    OUT = argv[argv.index("--out") + 1]

EPS = 1e-6
G = (0.0, 0.0, -1.0)


def build_group():
    ng = bpy.data.node_groups.new("MF1_Downslope", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    n_in = ng.nodes.new("NodeGroupInput"); n_in.location = (-900, 0)
    n_out = ng.nodes.new("NodeGroupOutput"); n_out.location = (900, 0)

    nrm = ng.nodes.new("GeometryNodeInputNormal"); nrm.location = (-900, -200)

    # g 常量
    gvec = ng.nodes.new("FunctionNodeInputVector"); gvec.location = (-900, -380)
    gvec.vector = G

    # d = g . n
    dot = ng.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    dot.location = (-650, -300)
    ng.links.new(gvec.outputs["Vector"], dot.inputs[0])
    ng.links.new(nrm.outputs["Normal"], dot.inputs[1])

    # p = n * d
    mul = ng.nodes.new("ShaderNodeVectorMath"); mul.operation = "SCALE"
    mul.location = (-450, -300)
    ng.links.new(nrm.outputs["Normal"], mul.inputs[0])
    ng.links.new(dot.outputs["Value"], mul.inputs[3])   # SCALE 的 Scale 输入

    # t_raw = g - p
    sub = ng.nodes.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"
    sub.location = (-250, -300)
    ng.links.new(gvec.outputs["Vector"], sub.inputs[0])
    ng.links.new(mul.outputs["Vector"], sub.inputs[1])

    # len
    ln = ng.nodes.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"
    ln.location = (-50, -420)
    ng.links.new(sub.outputs["Vector"], ln.inputs[0])

    # valid = len > EPS
    cmp = ng.nodes.new("ShaderNodeMath"); cmp.operation = "GREATER_THAN"
    cmp.location = (150, -420)
    ng.links.new(ln.outputs["Value"], cmp.inputs[0])
    cmp.inputs[1].default_value = EPS

    # len_safe = max(len, EPS)
    mx = ng.nodes.new("ShaderNodeMath"); mx.operation = "MAXIMUM"
    mx.location = (150, -560)
    ng.links.new(ln.outputs["Value"], mx.inputs[0])
    mx.inputs[1].default_value = EPS

    # t = t_raw / len_safe  (SCALE 用 1/len_safe)
    inv = ng.nodes.new("ShaderNodeMath"); inv.operation = "DIVIDE"
    inv.location = (350, -560)
    inv.inputs[0].default_value = 1.0
    ng.links.new(mx.outputs["Value"], inv.inputs[1])

    sc = ng.nodes.new("ShaderNodeVectorMath"); sc.operation = "SCALE"
    sc.location = (550, -300)
    ng.links.new(sub.outputs["Vector"], sc.inputs[0])
    ng.links.new(inv.outputs["Value"], sc.inputs[3])

    # 无效处归零：t * valid
    msk = ng.nodes.new("ShaderNodeVectorMath"); msk.operation = "SCALE"
    msk.location = (720, -300)
    ng.links.new(sc.outputs["Vector"], msk.inputs[0])
    ng.links.new(cmp.outputs["Value"], msk.inputs[3])

    st = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    st.data_type = "FLOAT_VECTOR"; st.domain = "POINT"
    st.location = (300, 150)
    st.inputs["Name"].default_value = "slope_t"
    ng.links.new(n_in.outputs["Geometry"], st.inputs["Geometry"])
    ng.links.new(msk.outputs["Vector"], st.inputs["Value"])

    sv = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    sv.data_type = "FLOAT"; sv.domain = "POINT"
    sv.location = (300, -40)
    sv.inputs["Name"].default_value = "slope_valid"
    ng.links.new(st.outputs["Geometry"], sv.inputs["Geometry"])
    ng.links.new(cmp.outputs["Value"], sv.inputs["Value"])

    # 面域同款（证明面属性也走得通）：面法线 -> 同一个场
    svm = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    svm.data_type = "FLOAT_VECTOR"; svm.domain = "FACE"
    svm.location = (300, -240)
    svm.inputs["Name"].default_value = "slope_t_face"
    ng.links.new(sv.outputs["Geometry"], svm.inputs["Geometry"])
    ng.links.new(msk.outputs["Vector"], svm.inputs["Value"])

    ng.links.new(svm.outputs["Geometry"], n_out.inputs["Geometry"])
    return ng


def make_obj(name, factory):
    bpy.ops.object.select_all(action="DESELECT")
    factory()
    o = bpy.context.object
    o.name = name
    return o


def eval_mesh(o):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    return ev, ev.to_mesh()


def as_vec(a):
    return (a[0], a[1], a[2])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def length(a):
    return math.sqrt(dot(a, a))


def unit(a):
    L = length(a)
    return (a[0] / L, a[1] / L, a[2] / L) if L > 0 else (0.0, 0.0, 0.0)


def analyse(o, label, out):
    ev, me = eval_mesh(o)
    at = me.attributes.get("slope_t")
    av = me.attributes.get("slope_valid")
    atf = me.attributes.get("slope_t_face")
    if at is None:
        out[label] = {"error": "slope_t 属性不存在"}
        return
    verts = [v.co.copy() for v in me.vertices]
    norms = [v.normal.copy() for v in me.vertices]
    tvals = [as_vec(d.vector) for d in at.data]
    valid = [d.value for d in av.data] if av else [1.0] * len(tvals)

    n_valid = 0
    max_dot = 0.0
    max_z = -9.0
    min_z = 9.0
    degenerate = []
    for i, t in enumerate(tvals):
        n = (norms[i].x, norms[i].y, norms[i].z)
        if valid[i] < 0.5:
            continue
        n_valid += 1
        d = abs(dot(t, n))
        if d > max_dot: max_dot = d
        if t[2] > max_z: max_z = t[2]
        if t[2] < min_z: min_z = t[2]
    for i, v in enumerate(valid):
        if v < 0.5:
            degenerate.append({"i": i, "p": [round(c, 6) for c in verts[i]],
                               "n": [round(c, 6) for c in (norms[i].x, norms[i].y, norms[i].z)]})

    # 竖直侧面：法线水平（|nz| < 1e-6）的点，t 应 = (0,0,-1)
    side = [i for i in range(len(tvals))
            if valid[i] > 0.5 and abs(norms[i].z) < 1e-6]
    side_err = max([length((tvals[i][0], tvals[i][1], tvals[i][2] + 1.0)) for i in side], default=None)

    tilted = []
    tilted_z = []
    for i in range(len(tvals)):
        nz = norms[i].z
        if valid[i] > 0.5 and 1e-6 <= abs(nz) < 0.99:
            tilted.append(i)
            tilted_z.append(tvals[i][2])

    faces = 0
    fmax = 0.0
    fside = 0
    fside_err = 0.0
    if atf is not None:
        faces = len(atf.data)
        for i, d in enumerate(atf.data):
            n = as_vec(me.polygons[i].normal)
            t = as_vec(d.vector)
            if length(t) < 0.5:
                continue
            fmax = max(fmax, abs(dot(t, n)))
            if abs(n[2]) < 1e-6:
                fside += 1
                fside_err = max(fside_err, length((t[0], t[1], t[2] + 1.0)))

    # 端棱混合法线：|nz| 既不水平也不竖直的点，统计其 t 的分布（说明顶点法线陷阱）

    out[label] = {
        "source": "evaluated mesh（几何节点已求值）",
        "verts": len(me.vertices), "faces": len(me.polygons),
        "attr_point": at.data_type + "/" + at.domain,
        "valid_verts": n_valid,
        "degenerate_verts": len(degenerate),
        "degenerate_examples": degenerate[:4],
        "tangent_max_dot_n": max_dot,
        "t_z_max": max_z, "t_z_min": min_z,
        "vertical_side_verts": len(side),
        "vertical_side_max_err_vs_minusZ": side_err,
        "face_attr_faces": faces,
        "face_tangent_max_dot_n": fmax,
        "face_vertical_side_faces": fside,
        "face_vertical_side_max_err_vs_minusZ": fside_err,
        "verts_tilted_normal": len(tilted),
        "tilted_t_z_range": [min(tilted_z, default=0.0), max(tilted_z, default=0.0)],
    }
    ev.to_mesh_clear()


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ng = build_group()
    res = {"blender": bpy.app.version_string, "eps": EPS, "g": list(G), "objects": {}}

    cyl = make_obj("MF1_Cylinder", lambda: bpy.ops.mesh.primitive_cylinder_add(
        vertices=64, radius=1.0, depth=2.0, end_fill_type="NGON"))
    sph = make_obj("MF1_Sphere", lambda: bpy.ops.mesh.primitive_uv_sphere_add(
        segments=64, ring_count=32, radius=1.0))
    cyl_side = make_obj("MF1_CylinderSide", lambda: bpy.ops.mesh.primitive_cylinder_add(
        vertices=64, radius=1.0, depth=2.0, end_fill_type="NOTHING"))
    for o in (cyl, sph, cyl_side):
        m = o.modifiers.new("downslope", "NODES")
        m.node_group = ng

    analyse(cyl, "cylinder_capped", res["objects"])
    analyse(cyl_side, "cylinder_side_only", res["objects"])
    analyse(sph, "sphere", res["objects"])

    # 独立复核：不改网格，纯 Python 重算一遍（抓节点链本身写错）
    chk = {}
    for o, lab in ((cyl, "cylinder_capped"), (cyl_side, "cylinder_side_only"), (sph, "sphere")):
        ev, me = eval_mesh(o)
        at = me.attributes["slope_t"]
        worst = 0.0
        for i, d in enumerate(at.data):
            n = unit((me.vertices[i].normal.x, me.vertices[i].normal.y, me.vertices[i].normal.z))
            raw = (G[0] - dot(G, n) * n[0], G[1] - dot(G, n) * n[1], G[2] - dot(G, n) * n[2])
            t = as_vec(d.vector)
            if length(raw) < EPS:
                ref = (0.0, 0.0, 0.0)
            else:
                ref = unit(raw)
            worst = max(worst, length((t[0] - ref[0], t[1] - ref[1], t[2] - ref[2])))
        chk[lab] = worst
        ev.to_mesh_clear()
    res["gn_vs_python_max_abs_err"] = chk

    print("DSH_RESULT " + json.dumps(res, ensure_ascii=False))
    if OUT:
        d = os.path.dirname(os.path.abspath(OUT))
        if d and not os.path.isdir(d): os.makedirs(d, exist_ok=True)
        with open(OUT, "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=2)
        print("WROTE " + os.path.abspath(OUT))


main()