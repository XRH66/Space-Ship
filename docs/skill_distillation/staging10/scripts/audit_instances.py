# -*- coding: utf-8 -*-
"""实例间干涉审计：逐对象审计（eval_audit）看不到 GN / 点实例之间的穿插。
把指定载体对象的实例按 depsgraph 展开成世界坐标 BVH，包围盒预筛后两两求交。

    blender -b file.blend --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python audit_instances.py -- 载体A 载体B … [--xmin 4.5] [--out out.json]
（--json 是 --out 的别名；不认识的 --xxx 一律报错并按退出码 2 退出，不会被当成对象名）
或在会话里 exec，先设全局 INST_NAMES = [...]（可选 INST_XMIN、INST_OUT）。
对象之间模式（逐对象审计只看自交，看不到两个对象互穿）：
    blender -b file.blend --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python audit_instances.py -- --objects 对象或集合名… [--out out.json]
  求值后网格（含修改器）两两求交；名字是集合时取其中全部网格对象。设计上贴合的件别放进同一次审计。

- 只审"本不该相交"的件（成排杆件、栏杆、阵列件）。按设计搭接的件（上下片、叠压件）不要放进来，否则全是假阳性。
- --xmin：只审 |x| ≥ 该值（m）的实例（只看接口 / 新加区域时用，省时间）。
- 贴合面（共面接触）也会报相交：两层件设计上贴合时，先按净距规则让开（见 pitfalls"叠层净距"），再审。
- --allow A,B：**设计接触白名单**，可重复给。实例模式下 A / B 是**实例源对象名**（`-- 载体…` 里那些名字），
  `A,A` 表示同源实例之间的接触；对象模式下是对象名。命中白名单的对进 `allowed_contacts`（带计数），
  不计入判定；其余照旧进违规列表。**它只做分流，不测穿透深度**——深度登记按 geometry-math.md §6b 写进 spec。
[实测：转角阵列回归里下放前后的对数对比（读数与构造见 `case-xiuxian.md`）]
"""
import sys
import json
import bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector


def _die(msg):
    """参数有问题就退出 2：不认识的 --xxx、缺值。宁可停下，也不要把它当成对象名吞掉。"""
    print(msg, file=sys.stderr)
    raise SystemExit(2)


def _cfg():
    g = globals()
    names, xmin, out = list(g.get("INST_NAMES", [])), g.get("INST_XMIN", None), g.get("INST_OUT", None)
    allow = {tuple(sorted(t)) for t in g.get("INST_ALLOW", [])}
    g["OBJ_MODE"] = g.get("OBJ_MODE", False)
    if "--" in sys.argv:
        rest = sys.argv[sys.argv.index("--") + 1:]
        i = 0
        while i < len(rest):
            tok = rest[i]
            if tok == "--xmin":
                if i + 1 >= len(rest):
                    _die("--xmin 后面缺数值")
                xmin = float(rest[i + 1])
                i += 2
            elif tok == "--objects":
                globals()["OBJ_MODE"] = True
                i += 1
            elif tok in ("--out", "--json"):        # --json 是 --out 的别名（老文档里写的就是 --json）
                if i + 1 >= len(rest):
                    _die(tok + " 后面缺路径")
                out = rest[i + 1]
                i += 2
            elif tok == "--allow":
                if i + 1 >= len(rest):
                    _die("--allow 后面缺值（形如 A,B）")
                val = rest[i + 1]
                parts = [x.strip() for x in val.split(",")]
                if len(parts) != 2 or not all(parts):
                    _die("--allow 的格式要 A,B（现在是 %r）" % val)
                allow.add(tuple(sorted(parts)))
                i += 2
            elif tok.startswith("--"):
                _die("不认识的参数：%s（只认 --xmin / --out / --json / --objects / --allow）" % tok)
            else:
                names.append(tok)
                i += 1
    return names, xmin, out, allow


def _split(pairs, allow):
    """按白名单把对分红：命中 allow 的进 allowed（带计数），其余是违规。"""
    bad, ok = [], {}
    for p in pairs:
        key = " × ".join(sorted((p[0], p[2])))
        if tuple(sorted((p[0], p[2]))) in allow:
            ok[key] = ok.get(key, 0) + 1
        else:
            bad.append(p)
    return bad, ok


def run(names, xmin=None, allow=frozenset()):
    dg = bpy.context.evaluated_depsgraph_get()
    items = []
    for inst in dg.object_instances:
        if not inst.is_instance or inst.parent is None or inst.parent.original.name not in names:
            continue
        mw = inst.matrix_world.copy()
        if xmin is not None and abs(mw.translation.x) < xmin:
            continue
        me = inst.object.data
        vs = [mw @ v.co for v in me.vertices]
        if not vs:
            continue
        items.append(dict(src=inst.parent.original.name, at=[round(c, 3) for c in mw.translation],
                          lo=Vector([min(v[k] for v in vs) for k in range(3)]), hi=Vector([max(v[k] for v in vs) for k in range(3)]),
                          bvh=BVHTree.FromPolygons(vs, [list(p.vertices) for p in me.polygons])))
    pairs = []
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            a, b = items[i], items[j]
            if any(a["hi"][k] < b["lo"][k] or b["hi"][k] < a["lo"][k] for k in range(3)):
                continue
            if a["bvh"].overlap(b["bvh"]):
                pairs.append((a["src"], a["at"], b["src"], b["at"]))
    bad, allowed = _split(pairs, allow)
    by = {}
    for p in bad:
        k = " × ".join(sorted((p[0], p[2])))
        by[k] = by.get(k, 0) + 1
    return dict(verdict="pass" if not bad else "fail", instances=len(items), overlap_pairs=len(bad),
                by_pair=by, allowed_contacts=allowed, allowed_total=sum(allowed.values()), sample=bad[:12])


def run_objects(names, allow=frozenset()):
    dg = bpy.context.evaluated_depsgraph_get()
    obs = []
    for nm in names:
        c = bpy.data.collections.get(nm)
        obs += [o for o in (c.all_objects if c else [bpy.data.objects.get(nm)]) if o is not None and o.type == "MESH"]
    items = []
    for ob in obs:
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        vs = [ev.matrix_world @ v.co for v in me.vertices]
        if vs:
            items.append(dict(src=ob.name, lo=Vector([min(v[k] for v in vs) for k in range(3)]), hi=Vector([max(v[k] for v in vs) for k in range(3)]),
                              bvh=BVHTree.FromPolygons(vs, [list(p.vertices) for p in me.polygons])))
        ev.to_mesh_clear()
    by, allowed = {}, {}
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            a, b = items[i], items[j]
            if any(a["hi"][k] < b["lo"][k] or b["hi"][k] < a["lo"][k] for k in range(3)):
                continue
            n = len(a["bvh"].overlap(b["bvh"]))
            if not n:
                continue
            key = " × ".join(sorted((a["src"], b["src"])))
            if tuple(sorted((a["src"], b["src"]))) in allow:
                allowed[key] = n
            else:
                by[key] = n
    return dict(verdict="pass" if not by else "fail", objects=len(items), overlap_pairs=len(by), by_pair=by,
                allowed_contacts=allowed, allowed_total=sum(allowed.values()))


if __name__ == "__main__":
    names, xmin, out, allow = _cfg()
    if not names:
        print(__doc__)
    elif globals().get("OBJ_MODE"):
        res = run_objects(names, allow)
        print("OBJECTS", json.dumps(res, ensure_ascii=False))
        if out:
            json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    else:
        res = run(names, xmin, allow)
        print("INSTANCES", json.dumps({k: v for k, v in res.items() if k != "sample"}, ensure_ascii=False))
        if out:
            json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
