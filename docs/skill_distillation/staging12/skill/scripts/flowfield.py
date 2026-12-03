"""flowfield.py —— 物理走势场：把「方向从哪来」算成网格属性，供材质按物理走势布置痕迹。

依据：references/flow-fields.md。原则：位置、方向、拉伸由场决定；噪波只在场里调强弱和形状。

两种出口，语义不同，别混用：
  bake_*（Python + numpy，一次算好写进 mesh 属性）
      按给定的姿态矩阵计算，默认取当前 matrix_world；传静止姿态的矩阵，就是「固化」。
      之后件怎么转，属性都不变。历史痕迹用这个：锈流、旧油迹、磨损方向。
  build_slope_group（几何节点，实时）
      每次求值都读 Self Object 当前的世界矩阵。件一转，属性跟着重算。
      只适合「当下正在流」的东西，例如动画里正在淌的水。
  build_slope_group(rest_matrix=M0)（几何节点，矩阵写成常量）
      件转动后属性不变；挂在 Mirror 修改器之后，镜像侧方向也对。历史痕迹 + 镜像件用这个。

坐标规则（flow-fields.md §1）：在世界空间算，在局部空间存。
  法线：  n_w = normalize((M⁻¹)ᵀ n_l)
  切向量：t_l = normalize(M⁻¹ t_w)
  只有 M = 旋转 × 等比缩放 时两者才等价；非等比缩放必须分开。
限制：
  - Mirror 修改器不翻转向量属性。镜像件的读数见自检第 6 项和 flow-fields.md §4。
  - bake 写在原始网格上。之后的修改器（倒角等）会插值属性；会改拓扑的生成类修改器之后，要重新烘。

用法：
  import flowfield as ff
  M0 = ff.rest_matrix(obj)                     # 在静止帧取
  ff.bake_slope(obj, matrix=M0)                 # 写 slope_t / slope_t_valid（默认 FACE 域）
  ff.bake_motion(obj, axis=(0,0,1), center=(0,0,0), matrix=M0)
  ff.bake_facing(obj, flow=(0,1,0), matrix=M0)  # 写 facing = dot(n_w, -flow)
  ff.bake_top(obj); ff.bake_heat(obj, [(0,0,5)])
  mat = ff.build_display_material("slope_t")    # 检查点 C：把场单独显示出来
自检（bpy）：
  blender -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python flowfield.py -- --selftest
"""
import json
import sys

import numpy as np

try:
    import bpy
except ImportError:  # 允许纯 Python 环境 import（只用到 numpy 部分）
    bpy = None

EPS = 1e-6
__all__ = ["rest_matrix", "world_normals", "tangent_from_vectors", "bake_slope", "bake_motion",
           "bake_slide", "bake_facing", "bake_top", "bake_heat", "read_attr",
           "build_slope_group", "build_display_material", "selftest"]


# ---------------------------------------------------------------- 纯数学（numpy）
def _np_matrix(matrix):
    return np.array([[matrix[i][j] for j in range(4)] for i in range(4)], dtype=np.float64)


def world_normals(n_local, M):
    """局部法线 (N,3) → 世界法线：逆转置后归一化。"""
    L = M[:3, :3]
    nw = n_local @ np.linalg.inv(L)  # 行向量写法：(L⁻¹)ᵀ n == n_row @ L⁻¹
    return nw / np.maximum(np.linalg.norm(nw, axis=1, keepdims=True), 1e-30)


def tangent_from_vectors(v_world, n_world, M, eps=EPS):
    """世界向量 v 投影到切平面 → 存局部用的单位切向量 + valid。

    v_world 可以是常量 (3,) 或逐元素 (N,3)。投影长度 ≤ eps 视为退化：该点 t = 0，valid = 0。
    """
    v = np.broadcast_to(np.asarray(v_world, dtype=np.float64), n_world.shape)
    tw = v - np.sum(v * n_world, axis=1, keepdims=True) * n_world
    ln = np.linalg.norm(tw, axis=1)
    valid = ln > eps
    tw = tw / np.maximum(ln, eps)[:, None]
    tl = tw @ np.linalg.inv(M[:3, :3]).T  # 切向量：M⁻¹ t
    tl = tl / np.maximum(np.linalg.norm(tl, axis=1, keepdims=True), 1e-30)
    tl[~valid] = 0.0
    return tl, valid.astype(np.float64), ln


# ---------------------------------------------------------------- 网格读写
def rest_matrix(obj):
    """当前世界矩阵的拷贝（含父级）。在静止帧调用，结果传给 bake_* 的 matrix。"""
    return obj.matrix_world.copy()


def _local_geom(me, domain):
    if domain == "FACE":
        n = np.empty(len(me.polygons) * 3); me.polygons.foreach_get("normal", n)
        p = np.empty(len(me.polygons) * 3); me.polygons.foreach_get("center", p)
    elif domain == "POINT":
        n = np.empty(len(me.vertices) * 3); me.vertex_normals.foreach_get("vector", n)
        p = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", p)
    else:
        raise ValueError("domain 只支持 FACE / POINT：%r" % domain)
    return n.reshape(-1, 3), p.reshape(-1, 3)


def _write(me, name, domain, values):
    if name in me.attributes:
        me.attributes.remove(me.attributes[name])
    vec = values.ndim == 2
    a = me.attributes.new(name, "FLOAT_VECTOR" if vec else "FLOAT", domain)
    a.data.foreach_set("vector" if vec else "value", values.astype(np.float32).ravel())


def read_attr(obj, name, evaluated=True):
    """读属性（默认读修改器求值后的网格）→ numpy (N,3) 或 (N,)。"""
    if evaluated:
        dg = bpy.context.evaluated_depsgraph_get()
        eo = obj.evaluated_get(dg)
        me = eo.to_mesh()
    else:
        me = obj.data
    try:
        a = me.attributes[name]
        vec = a.data_type == "FLOAT_VECTOR"
        out = np.empty(len(a.data) * (3 if vec else 1))
        a.data.foreach_get("vector" if vec else "value", out)
        return out.reshape(-1, 3) if vec else out
    finally:
        if evaluated:
            eo.to_mesh_clear()


def _prep(obj, domain, matrix):
    M = _np_matrix(matrix if matrix is not None else obj.matrix_world)
    n_l, p_l = _local_geom(obj.data, domain)
    n_w = world_normals(n_l, M)
    p_w = p_l @ M[:3, :3].T + M[:3, 3]
    return M, n_w, p_w


def _stats(valid):
    return {"n": int(valid.size), "valid": int(valid.sum()), "degenerate": int(valid.size - valid.sum())}


# ---------------------------------------------------------------- 烘焙（固化）
def bake_slope(obj, g=(0.0, 0.0, -1.0), domain="FACE", name="slope_t", matrix=None, eps=EPS):
    """重力沿表面的下坡方向（flow-fields.md §1.2）。写 name（局部单位向量）与 name+'_valid'。"""
    M, n_w, _ = _prep(obj, domain, matrix)
    tl, valid, _ = tangent_from_vectors(np.asarray(g, float), n_w, M, eps)
    _write(obj.data, name, domain, tl); _write(obj.data, name + "_valid", domain, valid)
    return _stats(valid)


def bake_motion(obj, axis, center, domain="POINT", name="motion_t", matrix=None, eps=EPS):
    """转动副的面内滑动方向（§1.4）：v = a × (P_w − c)，投影到切平面。

    axis、center 都在世界空间（静止姿态）。投影长度≈0 表示该点只沿法线运动、面内没有滑动：
    valid = 0，这类面的磨损交给接触层，不要给方向。另写 name+'_proj_len'。
    """
    M, n_w, p_w = _prep(obj, domain, matrix)
    a = np.asarray(axis, float); a = a / np.linalg.norm(a)
    v = np.cross(a, p_w - np.asarray(center, float))
    vlen = np.linalg.norm(v, axis=1)
    tl, valid, ln = tangent_from_vectors(v / np.maximum(vlen, 1e-30)[:, None], n_w, M, eps)
    valid = valid * (vlen > eps)  # 轴上的点本身不动
    tl[valid == 0] = 0.0
    _write(obj.data, name, domain, tl); _write(obj.data, name + "_valid", domain, valid)
    _write(obj.data, name + "_proj_len", domain, ln * (vlen > eps))
    return _stats(valid)


def bake_slide(obj, direction, domain="POINT", name="slide_t", matrix=None, eps=EPS):
    """平移副（滑轨、踏面）的面内滑动方向：d 投影到切平面；d ∥ n 时无面内滑动。"""
    M, n_w, _ = _prep(obj, domain, matrix)
    tl, valid, _ = tangent_from_vectors(np.asarray(direction, float), n_w, M, eps)
    _write(obj.data, name, domain, tl); _write(obj.data, name + "_valid", domain, valid)
    return _stats(valid)


def bake_facing(obj, flow, domain="FACE", name="facing", matrix=None):
    """来流朝向（§1.3）：facing = dot(n_w, −flow_w)，迎流为正。法线与来流都在世界空间。"""
    _, n_w, _ = _prep(obj, domain, matrix)
    f = np.asarray(flow, float); f = f / np.linalg.norm(f)
    val = -(n_w @ f)
    _write(obj.data, name, domain, val)
    return {"n": int(val.size), "min": float(val.min()), "max": float(val.max())}


def bake_top(obj, k=2.0, up=(0.0, 0.0, 1.0), domain="FACE", name="top", matrix=None):
    """朝上程度（§1.7）：max(dot(n_w, up), 0)^k。"""
    _, n_w, _ = _prep(obj, domain, matrix)
    u = np.asarray(up, float); u = u / np.linalg.norm(u)
    val = np.maximum(n_w @ u, 0.0) ** k
    _write(obj.data, name, domain, val)
    return {"n": int(val.size), "max": float(val.max())}


def bake_heat(obj, sources, domain="POINT", name="heat_d", matrix=None):
    """到热源的最近距离（§1.6），世界空间算、存标量（单位与世界一致）。sources: [(x,y,z), …]。"""
    _, _, p_w = _prep(obj, domain, matrix)
    s = np.asarray(sources, float).reshape(-1, 3)
    d = np.min(np.linalg.norm(p_w[:, None, :] - s[None, :, :], axis=2), axis=1)
    _write(obj.data, name, domain, d)
    return {"n": int(d.size), "min": float(d.min()), "max": float(d.max())}


# ---------------------------------------------------------------- 几何节点（实时）
def build_slope_group(g=(0.0, 0.0, -1.0), name="FF_SlopeLive", attr="slope_t", eps=EPS, rest_matrix=None):
    """几何节点版下坡场：取世界矩阵 → 逆、逆转置；在世界空间投影，存局部。

    点域、面域各存一份：attr / attr+'_valid'（POINT），attr+'_face' / attr+'_valid_face'（FACE）。
    rest_matrix=None：实时，每次求值读 Self Object 当前矩阵，件转动后属性会变。
    rest_matrix=M0：把静止姿态矩阵写成常量（Combine Matrix），属性固化。
      镜像件用这个：把本组挂在 Mirror 修改器**之后**，在镜像后的完整网格上算
      （bake_* 写在原始网格上，Mirror 不翻转向量属性，见自检第 6 项）。
    """
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes.new, ng.links.new
    gi = N("NodeGroupInput"); go = N("NodeGroupOutput")
    if rest_matrix is None:
        so = N("GeometryNodeSelfObject"); oi = N("GeometryNodeObjectInfo")
        oi.inputs["As Instance"].default_value = False
        L(so.outputs["Self Object"], oi.inputs["Object"])
        msrc = oi.outputs["Transform"]
    else:
        cm = N("FunctionNodeCombineMatrix")
        for col in range(4):
            for row in range(4):
                cm.inputs[col * 4 + row].default_value = float(rest_matrix[row][col])  # 列主序
        msrc = cm.outputs["Matrix"]
    inv = N("FunctionNodeInvertMatrix"); L(msrc, inv.inputs["Matrix"])
    invt = N("FunctionNodeTransposeMatrix"); L(inv.outputs["Matrix"], invt.inputs["Matrix"])

    def vm(op, a=None, b=None, s=None):
        n = N("ShaderNodeVectorMath"); n.operation = op
        if a is not None: L(a, n.inputs[0])
        if b is not None: L(b, n.inputs[1])
        if s is not None: L(s, n.inputs[3])
        return n

    def m(op, a, bval=None, b=None, aval=None):
        n = N("ShaderNodeMath"); n.operation = op
        if a is not None: L(a, n.inputs[0])
        else: n.inputs[0].default_value = aval
        if b is not None: L(b, n.inputs[1])
        else: n.inputs[1].default_value = bval
        return n

    nrm = N("GeometryNodeInputNormal")
    nwr = N("FunctionNodeTransformDirection")
    L(nrm.outputs["Normal"], nwr.inputs["Direction"]); L(invt.outputs["Matrix"], nwr.inputs["Transform"])
    nw = vm("NORMALIZE", nwr.outputs["Direction"])
    gv = N("FunctionNodeInputVector"); gv.vector = tuple(g)
    dot = vm("DOT_PRODUCT", gv.outputs["Vector"], nw.outputs["Vector"])
    sc = vm("SCALE", nw.outputs["Vector"], s=dot.outputs["Value"])
    sub = vm("SUBTRACT", gv.outputs["Vector"], sc.outputs["Vector"])
    ln = vm("LENGTH", sub.outputs["Vector"])
    ok = m("GREATER_THAN", ln.outputs["Value"], eps)
    mx = m("MAXIMUM", ln.outputs["Value"], eps)
    rc = m("DIVIDE", None, b=mx.outputs["Value"], aval=1.0)
    tw = vm("SCALE", sub.outputs["Vector"], s=rc.outputs["Value"])
    tld = N("FunctionNodeTransformDirection")
    L(tw.outputs["Vector"], tld.inputs["Direction"]); L(inv.outputs["Matrix"], tld.inputs["Transform"])
    tln = vm("NORMALIZE", tld.outputs["Direction"])
    tl = vm("SCALE", tln.outputs["Vector"], s=ok.outputs["Value"])

    geo = gi.outputs["Geometry"]
    for nm, typ, dom, src in ((attr, "FLOAT_VECTOR", "POINT", tl.outputs["Vector"]),
                              (attr + "_valid", "FLOAT", "POINT", ok.outputs["Value"]),
                              (attr + "_face", "FLOAT_VECTOR", "FACE", tl.outputs["Vector"]),
                              (attr + "_valid_face", "FLOAT", "FACE", ok.outputs["Value"])):
        st = N("GeometryNodeStoreNamedAttribute"); st.data_type = typ; st.domain = dom
        st.inputs["Name"].default_value = nm
        L(geo, st.inputs["Geometry"]); L(src, st.inputs["Value"])
        geo = st.outputs["Geometry"]
    L(geo, go.inputs["Geometry"])
    return ng


def build_display_material(attr, kind="vector", name=None):
    """检查点 C 用：把一个场单独显示成自发光。向量映射为 0.5 + 0.5·t，标量直接显示。只建节点，不渲染。"""
    mat = bpy.data.materials.new(name or ("FF_show_" + attr))
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_type = "GEOMETRY"; at.attribute_name = attr
    em = nt.nodes.new("ShaderNodeEmission"); out = nt.nodes.new("ShaderNodeOutputMaterial")
    if kind == "vector":
        ma = nt.nodes.new("ShaderNodeVectorMath"); ma.operation = "MULTIPLY_ADD"
        ma.inputs[1].default_value = (0.5, 0.5, 0.5); ma.inputs[2].default_value = (0.5, 0.5, 0.5)
        nt.links.new(at.outputs["Vector"], ma.inputs[0]); nt.links.new(ma.outputs["Vector"], em.inputs["Color"])
    else:
        nt.links.new(at.outputs["Fac"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------- 自检
def _truth_err(obj, attr_t, attr_v, domain, g, normals_from_eval=True):
    """把存下的局部 t 用 M 换回世界，与按世界法线独立算的真值比。返回 (max_err, 有效数, 朝上坡数)。"""
    M = _np_matrix(obj.matrix_world)
    t_l = read_attr(obj, attr_t); v = read_attr(obj, attr_v) > 0.5
    dg = bpy.context.evaluated_depsgraph_get(); eo = obj.evaluated_get(dg); me = eo.to_mesh()
    try:
        n_l, _ = _local_geom(me, domain)
    finally:
        eo.to_mesh_clear()
    n_w = world_normals(n_l, M)
    gg = np.asarray(g, float)
    truth = gg - (n_w @ gg)[:, None] * n_w
    tn = np.linalg.norm(truth, axis=1); good = v & (tn > 1e-4)
    truth = truth[good] / tn[good, None]
    tw = t_l[good] @ M[:3, :3].T
    tw = tw / np.maximum(np.linalg.norm(tw, axis=1, keepdims=True), 1e-30)
    err = np.linalg.norm(tw - truth, axis=1)
    uphill = int(np.sum(tw @ gg < -1e-6))
    return (float(err.max()) if err.size else 0.0), int(good.sum()), uphill


def selftest():
    import math
    from mathutils import Euler
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    G = (0.0, 0.0, -1.0)
    out, ok = {}, True

    def sphere(nm, scale=(1, 1, 1)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16)
        o = bpy.context.active_object; o.name = nm; o.scale = scale
        return o

    # 1–2. 三个位姿 + 非等比，bake 与 GN 实时版都和真值比；面域、点域都测
    objs = {}
    objs["identity"] = sphere("identity")
    objs["rot_x90"] = sphere("rot_x90"); objs["rot_x90"].rotation_euler = (math.pi / 2, 0, 0)
    par = bpy.data.objects.new("parent", None); sc.collection.objects.link(par)
    par.rotation_euler = (0, math.radians(30), 0)
    objs["parented"] = sphere("parented"); objs["parented"].parent = par
    objs["parented"].rotation_euler = (0, 0, math.radians(45))
    objs["nonuniform"] = sphere("nonuniform", (1, 1, 3)); objs["nonuniform"].rotation_euler = (math.radians(30), 0, 0)
    bpy.context.view_layer.update()
    ng = build_slope_group(G)
    res = {}
    for k, o in objs.items():
        r = {}
        for dom in ("FACE", "POINT"):
            bake_slope(o, G, dom, name="bk_" + dom)
            r["bake_" + dom] = _truth_err(o, "bk_" + dom, "bk_%s_valid" % dom, dom, G)
        mod = o.modifiers.new("ff", "NODES"); mod.node_group = ng
        bpy.context.view_layer.update()
        r["gn_FACE"] = _truth_err(o, "slope_t_face", "slope_t_valid_face", "FACE", G)
        r["gn_POINT"] = _truth_err(o, "slope_t", "slope_t_valid", "POINT", G)
        res[k] = r
        for key, (e, n, up) in r.items():
            if not (e < 1e-4 and up == 0 and n > 0):
                ok = False; print("FAIL space", k, key, e, n, up)
    out["space"] = {k: {kk: {"max_err": v[0], "valid": v[1], "uphill": v[2]} for kk, v in r.items()} for k, r in res.items()}

    # 3. 反例：把世界 g 当局部常量（不做空间换算），在 rot_x90 上必须被抓到
    o = objs["rot_x90"]
    n_l, _ = _local_geom(o.data, "FACE")
    gl = np.asarray(G)
    t_bad = gl - (n_l @ gl)[:, None] * n_l
    nb = np.linalg.norm(t_bad, axis=1); vb = (nb > EPS).astype(float)
    t_bad = t_bad / np.maximum(nb, EPS)[:, None]; t_bad[vb == 0] = 0
    _write(o.data, "bad_t", "FACE", t_bad); _write(o.data, "bad_t_valid", "FACE", vb)
    e_bad = _truth_err(o, "bad_t", "bad_t_valid", "FACE", G)[0]
    out["negative_local_g_err"] = e_bad
    if not e_bad > 0.5:
        ok = False; print("FAIL negative not caught", e_bad)

    # 4. 运动方向：门板（绕竖直铰轴，面内无滑动）与销（绕自身轴）
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=8, y_subdivisions=8, size=1.0)
    door = bpy.context.active_object; door.name = "door"
    door.rotation_euler = (math.pi / 2, 0, 0); door.location = (0.5, 0, 0)  # 板在 XZ 平面，法线 ±Y
    bpy.context.view_layer.update()
    sd = bake_motion(door, axis=(0, 0, 1), center=(0, 0, 0), domain="POINT")
    door_valid = int(sd["valid"])
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.1, depth=1.0, end_fill_type="NOTHING")
    pin = bpy.context.active_object; pin.name = "pin"
    pin.rotation_euler = (0, 0, math.radians(20)); pin.scale = (1.5, 1.5, 1.5); pin.location = (0.3, -0.2, 0)
    bpy.context.view_layer.update()
    ax, c = (0, 0, 1), (0.3, -0.2, 0)
    bake_motion(pin, axis=ax, center=c, domain="FACE")
    M = _np_matrix(pin.matrix_world)
    t_l = read_attr(pin, "motion_t"); _, p_l = _local_geom(pin.data, "FACE")
    p_w = p_l @ M[:3, :3].T + M[:3, 3]
    r = p_w - np.asarray(c); r[:, 2] = 0
    truth = np.cross(np.asarray(ax, float), r); truth /= np.linalg.norm(truth, axis=1, keepdims=True)
    tw = t_l @ M[:3, :3].T; tw /= np.linalg.norm(tw, axis=1, keepdims=True)
    pin_err = float(np.linalg.norm(tw - truth, axis=1).max())
    out["motion"] = {"door_valid_points": door_valid, "door_points": sd["n"], "pin_max_err": pin_err}
    if door_valid != 0 or pin_err > 1e-4:
        ok = False; print("FAIL motion", door_valid, pin_err)

    # 5. 固化语义：bake 后转动件，属性不变；GN 实时版会变
    o = objs["identity"]
    before_bake = read_attr(o, "bk_FACE").copy(); before_gn = read_attr(o, "slope_t_face").copy()
    o.rotation_euler = (math.pi / 2, 0, 0); bpy.context.view_layer.update()
    d_bake = float(np.abs(read_attr(o, "bk_FACE") - before_bake).max())
    d_gn = float(np.abs(read_attr(o, "slope_t_face") - before_gn).max())
    out["freeze"] = {"bake_change": d_bake, "gn_change": d_gn}
    if not (d_bake == 0.0 and d_gn > 0.5):
        ok = False; print("FAIL freeze", d_bake, d_gn)

    # 6. 镜像修改器下的向量属性（记录读数，不判 fail）：半球加 Mirror X，烘在原始网格上
    hs = sphere("half", (1, 1, 1)); hs.rotation_euler = (0, 0, 0)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(hs.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x < -1e-6], context="VERTS")
    bm.to_mesh(hs.data); bm.free()
    hs.modifiers.new("mir", "MIRROR")
    bpy.context.view_layer.update()
    bake_slope(hs, G, "FACE", name="mt")
    # 斜切面上 g 的投影有 x 分量 → 镜像侧若不翻符号就是错的
    e_m, n_m, _ = _truth_err(hs, "mt", "mt_valid", "FACE", G)
    out["mirror_vector_attr_max_err"] = e_m
    # 6b. 正解：固化矩阵的 GN 组挂在 Mirror 之后；先转一个角度当「静止姿态」，固化后再转，属性不变
    hs.rotation_euler = (math.radians(25), 0, math.radians(40)); bpy.context.view_layer.update()
    ngr = build_slope_group(G, name="FF_SlopeRest", rest_matrix=rest_matrix(hs))
    hs.modifiers.new("ffr", "NODES").node_group = ngr
    bpy.context.view_layer.update()
    e_r = _truth_err(hs, "slope_t_face", "slope_t_valid_face", "FACE", G)
    snap = read_attr(hs, "slope_t_face").copy()
    hs.rotation_euler = (0, math.radians(70), 0); bpy.context.view_layer.update()
    d_r = float(np.abs(read_attr(hs, "slope_t_face") - snap).max())
    out["mirror_rest_gn"] = {"max_err": e_r[0], "valid": e_r[1], "uphill": e_r[2], "change_after_rotate": d_r}
    if not (e_r[0] < 1e-4 and e_r[2] == 0 and d_r == 0.0):
        ok = False; print("FAIL mirror rest gn", e_r, d_r)
    out["ok"] = ok
    print("DSH_RESULT " + json.dumps(out))
    return ok


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--selftest" in argv:
        sys.exit(0 if selftest() else 1)
    print(__doc__)
