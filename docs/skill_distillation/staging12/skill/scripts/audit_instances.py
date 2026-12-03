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
- --allow A,B：**设计接触白名单**（套内），可重复给。实例模式下 A / B 是**实例的源对象名**（被实例化的那个件，
  不是 `-- 载体…` 里的载体名）；`A,A` 表示同源实例之间的接触；对象模式下是对象名。**只放过同一套内部**的接触。
- --allow-cross A,B：**跨套**的设计接触（相邻履带板与销轴这类）。键也是源对象名，可重复给。
  两组白名单命中的对都进 `allowed_contacts`（带计数），不计入判定；其余照旧进违规列表（跨套的键带「（跨套）」）。
  **只做分流，不测穿透深度**——深度登记按 geometry-math.md §6b 写进 spec。

**「一套」怎么算**（白名单按套判，判错会把真穿插放过，所以这一节要看）：

- **集合实例（空物体实例化一个集合）**：每个空物体是一套；空物体之间是跨套。
- **GN `Instance on Points` + `Collection Info`（不分离子级）**：每个点放一整套，**一个点 = 一套**；
  `persistent_id` 里点号那一位就是套号（第 0 位是集合内对象索引，不算套号）。
- **GN 每点只放一件（`Separate Children` + `Pick Instance`，`gn-patterns.md` 推荐的构件库写法）**：
  每个点虽然只放一个件，但仍**一个点 = 一套**；这种写法 Blender 的 `persistent_id` 里只有对象索引、**没有点号**，
  套号判不出来 → 打 `SET_UNKNOWN`，这个载体的对**两样白名单都不放行**（照常按违规报）。
  想让它可判，就在项目里给实例带上区分信息（例如用不分离子级的写法，或每套一个载体）。
- **源对象名取不到的情况**：实例的几何不是对象引用时——GN 的 `Object Info` 没勾 `As Instance`、或实例几何是 GN 里现生成的——depsgraph 里没有源对象，脚本按**载体名**记源件（键会是 `载体 × 载体`）。这时白名单写载体名，或者在 `Object Info` 勾上 `As Instance`，键就变回源对象名。[实测：单件履带板沿 3 点排布，没勾时键是 `TRACK × TRACK（跨套）`，勾上后是 `PLATE × PLATE（跨套）`，`--allow-cross` 各按对应名字放行]
- 判不出来时**不许静默当同一套**：`SET_UNKNOWN` 会进 `warnings`，这些对的键带「（套号未知）」。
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
    allow_cross = {tuple(sorted(t)) for t in g.get("INST_ALLOW_CROSS", [])}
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
            elif tok in ("--allow", "--allow-cross"):
                if i + 1 >= len(rest):
                    _die(tok + " 后面缺值（形如 A,B）")
                val = rest[i + 1]
                parts = [x.strip() for x in val.split(",")]
                if len(parts) != 2 or not all(parts):
                    _die(tok + " 的格式要 A,B（现在是 %r）" % val)
                (allow if tok == "--allow" else allow_cross).add(tuple(sorted(parts)))
                i += 2
            elif tok.startswith("--"):
                _die("不认识的参数：%s（只认 --xmin / --out / --json / --objects / --allow / --allow-cross）" % tok)
            else:
                names.append(tok)
                i += 1
    return names, xmin, out, allow, allow_cross


_MAXID = 2147483647


def _raw_pid(inst):
    """实例的 persistent_id 去掉尾部哨兵。集合实例是 (对象索引, 哨兵…)；GN 是 (对象索引, 0, 点序号, 哨兵…)。"""
    try:
        p = [int(x) for x in inst.persistent_id]
    except Exception:
        return []
    while p and p[-1] == _MAXID:
        p.pop()
    return p


def _set_dims(items, report):
    """每个载体「套号」取 pid 的哪几位。

    persistent_id 第 0 位是**集合内哪一个件**（对象索引），不是套号；套号只能看后面还会变的位
    （GN「每个点放一整套」时，后面那位就是点号）。判据：

    - 载体是空物体（集合实例 / 顶点实例）→ 一个空物体就是一套，套号 = 载体本身；
    - 载体是网格（GN 载体）：除对象索引外还有会变的位 → 那些位是套号；
    - 载体是网格、有 ≥2 个实例、除对象索引外没有任何会变的位 → **判不出**（Pick Instance 每点只放一个件时，
      pid 里只有对象索引），打 SET_UNKNOWN，这个载体的对不参与任何白名单放行（照常报违规）。

    返回 {载体: 位序列表 或 None}；None = 套号未知。"""
    dims = {}
    byc = {}
    for it in items:
        byc.setdefault(it["carrier"], []).append(it)
    for car, its in byc.items():
        kind = its[0]["carrier_type"]
        if len(its) < 2 or kind == "EMPTY":
            dims[car] = []                      # 空物体：一个载体一套；单实例也一样
            continue
        n = max(len(it["pid"]) for it in its)
        var = [i for i in range(1, n)
               if len({(it["pid"][i] if i < len(it["pid"]) else None) for it in its}) > 1]
        if var:
            dims[car] = var
        else:
            dims[car] = None
            report.append("SET_UNKNOWN 载体 %s（%s）有 %d 个实例，但 persistent_id 除对象索引外没有能区分套号的位；"
                          "这些对不参与 --allow / --allow-cross 放行，照常按违规报" % (car, kind, len(its)))
    return dims


def _split(pairs, allow, allow_cross):
    """套内的对看 --allow，跨套的对看 --allow-cross；套号未知的对两样都不放行。"""
    bad, ok = [], {}
    for p in pairs:
        key = " × ".join(sorted((p[0], p[2])))
        if p[6]:                                 # 任一方的套号未知（SET_UNKNOWN）
            key += "（套号未知）"
        elif p[1] != p[3]:                       # 不同套
            key += "（跨套）"
        else:
            key += ""
        pair = tuple(sorted((p[0], p[2])))
        okpair = (not p[6]) and pair in (allow if p[1] == p[3] else allow_cross)
        if okpair:
            ok[key] = ok.get(key, 0) + 1
        else:
            bad.append(p)
    return bad, ok


def run(names, xmin=None, allow=frozenset(), allow_cross=frozenset()):
    dg = bpy.context.evaluated_depsgraph_get()
    items, report = [], []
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
        items.append(dict(src=inst.object.original.name, carrier=inst.parent.original.name,
                          carrier_type=inst.parent.original.type,
                          pid=_raw_pid(inst), at=[round(c, 3) for c in mw.translation],
                          lo=Vector([min(v[k] for v in vs) for k in range(3)]), hi=Vector([max(v[k] for v in vs) for k in range(3)]),
                          bvh=BVHTree.FromPolygons(vs, [list(p.vertices) for p in me.polygons])))
    dims = _set_dims(items, report)
    for it in items:
        d = dims[it["carrier"]]
        it["set_unknown"] = d is None
        it["set"] = (it["carrier"],) + tuple(it["pid"][i] for i in (d or []))
    srcs = {it["src"] for it in items}
    for nm in sorted({n for pair in (allow | allow_cross) for n in pair} - srcs):
        report.append("白名单里的 %r 不是任何实例的源对象名（现在按源件名匹配，不是载体名）" % nm)
    pairs = []
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            a, b = items[i], items[j]
            if any(a["hi"][k] < b["lo"][k] or b["hi"][k] < a["lo"][k] for k in range(3)):
                continue
            if a["bvh"].overlap(b["bvh"]):
                pairs.append((a["src"], a["set"], b["src"], b["set"], a["at"], b["at"],
                              a["set_unknown"] or b["set_unknown"]))
    bad, allowed = _split(pairs, allow, allow_cross)
    by = {}
    for p in bad:
        k = " × ".join(sorted((p[0], p[2]))) + ("（套号未知）" if p[6] else ("" if p[1] == p[3] else "（跨套）"))
        by[k] = by.get(k, 0) + 1
    sample = [dict(a=p[0], a_set=list(p[1]), a_at=p[4], b=p[2], b_set=list(p[3]), b_at=p[5]) for p in bad[:12]]
    return dict(verdict="pass" if not bad else "fail", instances=len(items), overlap_pairs=len(bad),
                by_pair=by, allowed_contacts=allowed, allowed_total=sum(allowed.values()),
                sample=sample, warnings=report)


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
    names, xmin, out, allow, allow_cross = _cfg()
    if not names:
        print(__doc__)
    elif globals().get("OBJ_MODE"):
        res = run_objects(names, allow)
        print("OBJECTS", json.dumps(res, ensure_ascii=False))
        if out:
            json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    else:
        res = run(names, xmin, allow, allow_cross)
        print("INSTANCES", json.dumps({k: v for k, v in res.items() if k != "sample"}, ensure_ascii=False))
        if out:
            json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
