"""审计求值后的网格（修改器 / 几何节点之后），而不是原网格。

在 Blender 里运行（任一通道均可）：
    blender file.blend --background --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python eval_audit.py -- COL_A COL_B --out audit.json
或在已打开的会话里 exec 本文件，先设全局变量 AUDIT_COLLECTIONS = ["COL_A", ...]。

副本模式（给只审原网格的外部审计工具用，如插件 audit_mesh）：
    ... -- COL_A COL_B --make-copies      → 每个对象的求值结果建一个 QC_<名字> 网格（世界坐标，无修改器），
                                            放进集合 QC_EVAL，并打印对象名列表（JSON）
    ... --clear-copies                    → 删掉 QC_EVAL 及其中所有对象 / 网格
  会话里：AUDIT_MAKE_COPIES = True 或 AUDIT_CLEAR_COPIES = True。审完一定要清，别把 QC_ 留进交付文件。

对给定集合里每个网格对象（含被排除的 kit 集合，临时打开再还原）：
  求值 → 临时 bmesh → 检查：边界边、非流形边、退化面、孤立点、自交（BVH 自重叠，排除共点的相邻面）、
  闭合壳的有向体积 < 0（法线朝内）。
只用几何节点做实例化的对象（求值后无自身面）跳过，它们的 kit 件单独审。
默认不改动场景：不建对象、不 apply、不写文件（除非给了 --out）。
"""
import sys
import json
import bpy
import bmesh
from mathutils.bvhtree import BVHTree

DEGEN_AREA = 1e-10      # m²
MAX_PAIRS = 10


QC_COLL = "QC_EVAL"


def _die(msg):
    """参数有问题就退出 2：不认识的 --xxx、缺值。"""
    print(msg, file=sys.stderr)
    raise SystemExit(2)


def _args():
    g = globals()
    cols, out = list(g.get("AUDIT_COLLECTIONS", [])), g.get("AUDIT_OUT")
    mode = "copies" if g.get("AUDIT_MAKE_COPIES") else "clear" if g.get("AUDIT_CLEAR_COPIES") else "audit"
    if "--" in sys.argv:
        rest = sys.argv[sys.argv.index("--") + 1:]
        if "--make-copies" in rest:
            mode = "copies"
            rest.remove("--make-copies")
        if "--clear-copies" in rest:
            mode = "clear"
            rest.remove("--clear-copies")
        if "--out" in rest:
            i = rest.index("--out")
            if i + 1 >= len(rest):
                _die("--out 后面缺路径")
            out = rest[i + 1]
            rest = rest[:i] + rest[i + 2:]
        for a in rest:
            if a.startswith("--"):
                _die("不认识的参数：%s（eval_audit 只认 --make-copies / --clear-copies / --out）" % a)
        cols = cols or rest
    return cols, out, mode


def _layer_colls(lc, acc):
    acc.append(lc)
    for c in lc.children:
        _layer_colls(c, acc)
    return acc


def audit_object(ob, dg):
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    try:
        if me is None or len(me.polygons) == 0:
            return None
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.transform(ob.matrix_world)
        bm.verts.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        r = dict(name=ob.name, verts=len(bm.verts), faces=len(bm.faces))
        r["boundary_edges"] = sum(1 for e in bm.edges if e.is_boundary)
        r["nonmanifold_edges"] = sum(1 for e in bm.edges if not e.is_manifold and not e.is_boundary)
        r["degenerate_faces"] = sum(1 for f in bm.faces if f.calc_area() < DEGEN_AREA)
        r["loose_verts"] = sum(1 for v in bm.verts if not v.link_edges)
        tree = BVHTree.FromBMesh(bm, epsilon=0.0)
        pairs = []
        for a, b in tree.overlap(tree):
            if a >= b:
                continue
            va = {v.index for v in bm.faces[a].verts}
            if va & {v.index for v in bm.faces[b].verts}:
                continue                                  # 相邻面共点，不算自交
            pairs.append((a, b))
        r["self_intersections"] = len(pairs)
        r["self_intersection_pairs"] = [[a, b, [round(c, 4) for c in bm.faces[a].calc_center_median()]] for a, b in pairs[:MAX_PAIRS]]
        closed = r["boundary_edges"] == 0 and r["nonmanifold_edges"] == 0
        r["signed_volume"] = round(bm.calc_volume(signed=True), 6) if closed else None
        r["normals_inverted"] = bool(closed and r["signed_volume"] < 0)
        bm.free()
        return r
    finally:
        ev.to_mesh_clear()




# ---------------------------------------------------------------- 按对象列表审计（给 gate 的 audits.audit_objects 用）
MATERIAL_KEYS = ("bad_slots",)


def audit_objects(objs):
    """对一批对象逐个跑 audit_object，再补两样汇总：材质槽失效、合并 bbox。

    返回的 dict 是审计报告本身；**填进 `accept.json` 的是它的 verdict**：

        r = audit_objects([bpy.data.objects[n] for n in names])
        accept["audits"]["audit_objects"] = r["verdict"]      # gate.py 要的是 'pass' / 'fail' 字符串

    其余字段（objects / totals / bad_slots / bbox / results）进验收记录或工作记录，
    不进 accept.json 的 audits（那里只放状态字符串）。

    材质槽判据：对象必须至少一个槽且都已赋材质，且每个面的 material_index 都在槽数内。
    空槽或越界索引会让渲染静默用错材质，比几何缺陷更难发现。
    """
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    results, bad_slots = [], []
    bb = None
    for ob in objs:
        if ob is None or getattr(ob, "type", None) != "MESH":
            continue
        r = audit_object(ob, dg)
        if r is None:
            continue
        results.append(r)
        slots = [s.material.name if (s and s.material) else None for s in ob.material_slots]
        if not slots or any(p.material_index >= len(slots) for p in ob.data.polygons):
            bad_slots.append(ob.name)
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        try:
            mw = ev.matrix_world
            for v in me.vertices:
                p = mw @ v.co
                if bb is None:
                    bb = [[p.x, p.y, p.z], [p.x, p.y, p.z]]
                else:
                    for i in range(3):
                        bb[0][i] = min(bb[0][i], p[i])
                        bb[1][i] = max(bb[1][i], p[i])
        finally:
            ev.to_mesh_clear()
    keys = ("boundary_edges", "nonmanifold_edges", "degenerate_faces", "loose_verts", "self_intersections")
    totals = {k: sum(r.get(k, 0) or 0 for r in results) for k in keys}
    totals["normals_inverted"] = sum(1 for r in results if r.get("normals_inverted"))
    totals["bad_slots"] = len(bad_slots)
    verdict = "pass" if not any(totals.values()) else "fail"
    return dict(verdict=verdict, objects=len(results), totals=totals, bad_slots=bad_slots,
                bbox=[[round(c, 4) for c in bb[0]], [round(c, 4) for c in bb[1]]] if bb else None,
                results=results)


def selftest():
    """合成场景自检：[自检] 新建的两个对象，一个是干净闭合盒，一个缺材质槽并有边界边。"""
    ok = 0
    bad = []

    def check(name, cond, detail=""):
        nonlocal ok
        if cond:
            ok += 1
            print("  ok   %s %s" % (name, detail))
        else:
            bad.append(name)
            print("  FAIL %s %s" % (name, detail))

    col = bpy.data.collections.new("AUDIT_SELFTEST")
    bpy.context.scene.collection.children.link(col)
    mat = bpy.data.materials.new("AUDIT_SELFTEST_MAT")

    def box(name, x0, x1, y0, y1, z0, z1):
        me = bpy.data.meshes.new(name)
        vs = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
              (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        fs = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        me.from_pydata(vs, [], fs)
        me.update()
        ob = bpy.data.objects.new(name, me)
        col.objects.link(ob)
        return ob

    clean = box("AUDIT_SELFTEST_CLEAN", 0.0, 1.0, 0.0, 1.0, 0.0, 1.0)
    clean.data.materials.append(mat)

    holed = box("AUDIT_SELFTEST_HOLED", 2.0, 3.0, 0.0, 1.0, 0.0, 1.0)
    holed.data.materials.append(mat)
    holed.data.polygons[0].material_index = 3      # 越界索引

    rep = audit_objects([clean, holed])
    check("objects counted", rep["objects"] == 2, str(rep["objects"]))
    check("bad slot found", rep["bad_slots"] == ["AUDIT_SELFTEST_HOLED"], str(rep["bad_slots"]))
    check("verdict fail", rep["verdict"] == "fail", rep["verdict"])
    check("bbox merged", rep["bbox"] is not None and abs(rep["bbox"][1][0] - 3.0) < 1e-6,
          str(rep["bbox"]))
    check("results carry totals", rep["totals"]["degenerate_faces"] == 0,
          str(rep["totals"]))

    only_clean = audit_objects([clean])
    check("clean passes", only_clean["verdict"] == "pass", str(only_clean["totals"]))
    check("clean bbox", abs(only_clean["bbox"][0][0]) < 1e-6 and abs(only_clean["bbox"][1][2] - 1.0) < 1e-6,
          str(only_clean["bbox"]))
    check("non-mesh skipped", audit_objects([col])["objects"] == 0)

    total = ok + len(bad)
    print("[self-test] eval_audit.audit_objects: %d/%d pass" % (ok, total))
    return ok, len(bad)

def clear_copies():
    col = bpy.data.collections.get(QC_COLL)
    n = 0
    if col is not None:
        for ob in list(col.objects):
            me = ob.data
            bpy.data.objects.remove(ob)
            if me is not None and me.users == 0:
                bpy.data.meshes.remove(me)
            n += 1
        bpy.data.collections.remove(col)
    print("QC_COPIES cleared %d" % n)
    return n


def make_copies(names):
    """求值结果 → 独立网格对象（世界坐标烘进顶点，无修改器 / 几何节点）。返回对象名列表。"""
    clear_copies()
    col = bpy.data.collections.new(QC_COLL)
    bpy.context.scene.collection.children.link(col)
    vl = bpy.context.view_layer
    lcs = [lc for lc in _layer_colls(vl.layer_collection, []) if lc.collection.name in names]
    was = {lc.name: lc.exclude for lc in lcs}
    made = []
    try:
        for lc in lcs:
            lc.exclude = False
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        # 三段式，不可合并：边遍历 all_objects 边建 / 链接对象，会让 all_objects 缓存重建（遍历提前结束或拿到 None），
        # 链接对象还会让依赖图失效、已取的求值对象被释放。实测在 GUI 会话里把 Blender 卡死过。
        srcs, seen = [], set()
        for name in names:
            src = bpy.data.collections.get(name)
            if src is None:
                continue
            for ob in list(src.all_objects):                     # 1) 先把源对象定下来
                if ob is not None and ob.type == "MESH" and ob.name not in seen:
                    seen.add(ob.name)
                    srcs.append(ob)
        meshes = []
        for ob in srcs:                                          # 2) 全部求值成网格（不动场景）
            me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=False, depsgraph=dg)
            if len(me.polygons) == 0:                            # 纯实例化载体：kit 件单独审
                bpy.data.meshes.remove(me)
                continue
            me.transform(ob.matrix_world)
            meshes.append((ob.name, me))
        for nm, me in meshes:                                    # 3) 最后才建对象、链接
            cp = bpy.data.objects.new("QC_" + nm, me)
            col.objects.link(cp)
            made.append(cp.name)
    finally:
        for lc in lcs:
            lc.exclude = was[lc.name]
    print("QC_COPIES", json.dumps(made, ensure_ascii=False))
    return made


def main():
    names, out, mode = _args()
    if mode == "clear":
        return clear_copies()
    if mode == "copies":
        return make_copies(names)
    vl = bpy.context.view_layer
    lcs = [lc for lc in _layer_colls(vl.layer_collection, []) if lc.collection.name in names]
    was = {lc.name: lc.exclude for lc in lcs}
    try:
        for lc in lcs:
            lc.exclude = False
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        res, seen = [], set()
        for name in names:
            col = bpy.data.collections.get(name)
            if col is None:
                res.append(dict(name=name, missing=True))
                continue
            for ob in col.all_objects:
                if ob.type != "MESH" or ob.name in seen:
                    continue
                seen.add(ob.name)
                r = audit_object(ob, dg)
                if r is not None:
                    res.append(r)
    finally:
        for lc in lcs:
            lc.exclude = was[lc.name]
    keys = ("boundary_edges", "nonmanifold_edges", "degenerate_faces", "loose_verts", "self_intersections")
    totals = {k: sum(r.get(k, 0) or 0 for r in res) for k in keys}
    totals["normals_inverted"] = sum(1 for r in res if r.get("normals_inverted"))
    totals["missing"] = sum(1 for r in res if r.get("missing"))
    verdict = "pass" if not any(totals.values()) else "fail"
    report = dict(verdict=verdict, objects=len(res), totals=totals, results=res)
    if out:
        with open(out, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=1)
    print("AUDIT", verdict, json.dumps(totals))
    for r in res:
        bad = {k: r[k] for k in keys if r.get(k)}
        if bad or r.get("normals_inverted") or r.get("missing"):
            print("  ", r["name"], bad, "inverted" if r.get("normals_inverted") else "", r.get("self_intersection_pairs", [])[:3])
    return report


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    if "--selftest" in sys.argv:
        _ok, _bad = selftest()
        raise SystemExit(0 if _bad == 0 else 1)
    main()
elif "AUDIT_COLLECTIONS" in globals() or "AUDIT_CLEAR_COPIES" in globals():
    main()
