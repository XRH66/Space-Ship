# -*- coding: utf-8 -*-
"""项目构建脚本（骨架）：读 spec.py，用 skill 的原语建两个件 + 两个串起来的枢轴 + 一个根，
最后用 ``rigcheck.pivot_report`` 出一份枢轴证据。

冷启动（在项目目录里跑，skill 路径用绝对路径）：

    blender --background --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python build.py -- --skill-scripts <skill>/scripts

skill 的 scripts/ 也可以走环境变量 SKILL_SCRIPTS。构建出错就让异常冒出来——
CI 靠 --python-exit-code 1 判失败，吞异常等于把失败当成功。
"""
import os
import sys

sys.dont_write_bytecode = True                     # 放在 sys.path.insert 之前：别往 skill 目录写 .pyc

MM = 0.001                                         # spec 里全是 mm，只在这里换算成 Blender 的米


def mm(v):
    """mm → m。件、枢轴、根，全部走这一个函数，别让某处漏换算。"""
    if isinstance(v, (list, tuple)):
        return tuple(float(x) * MM for x in v)
    return float(v) * MM


def _skill_scripts(argv):
    """skill 的 scripts/ 目录：-- --skill-scripts <路径> 优先，其次环境变量 SKILL_SCRIPTS。"""
    if "--" in argv:
        rest = argv[argv.index("--") + 1:]
        if "--skill-scripts" in rest:
            i = rest.index("--skill-scripts")
            if i + 1 >= len(rest):
                raise SystemExit("--skill-scripts 后面缺路径")
            return rest[i + 1]
    env = os.environ.get("SKILL_SCRIPTS")
    if not env:
        raise SystemExit("没有 skill 脚本目录：传 -- --skill-scripts <路径>，或设环境变量 SKILL_SCRIPTS")
    return env


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, _skill_scripts(sys.argv))     # skill 的 scripts/：import rigkit / build_bpy 用
    sys.path.insert(0, here)                         # 项目目录：import spec 用

    import bpy
    import meshbuild
    import build_bpy
    import rigkit
    import rigcheck
    import layered_material
    import spec

    need = ("UNITS", "REFS", "ANCHORS", "PARAMS", "PIVOTS", "PARTS", "MATERIALS", "ASSET")
    missing = [k for k in need if not hasattr(spec, k)]
    if missing:
        raise SystemExit("spec 缺字段：%s（对照 README 补齐）" % ", ".join(missing))
    spec.check()

    col = bpy.data.collections.get(spec.ASSET["collection"])
    if col is None:
        col = bpy.data.collections.new(spec.ASSET["collection"])
        bpy.context.scene.collection.children.link(col)

    # 1 根：整件一个空物体，移动 / 旋转都作用在它上面
    root = rigkit.make_empty(spec.ASSET["root"], (0.0, 0.0, 0.0), col)

    # 2 枢轴：按名字查父级；父级名找不到就报错，不许静默挂根
    by_name = {}
    pending = list(spec.PIVOTS)
    while pending:
        progressed = False
        for p in list(pending):
            pname = p.get("parent")
            if pname is None:
                parent = root
            elif pname in by_name:
                parent = by_name[pname]
            else:
                known = [q["name"] for q in by_name] + [q["name"] for q in pending]
                if pname not in known:
                    raise SystemExit("枢轴 %s 的父级 %r 不存在（PIVOTS 里没有这个名字）" % (p["name"], pname))
                continue                       # 父级还没建，下一轮再来
            by_name[p["name"]] = rigkit.add_pivot(
                p["name"], mm(p["location"]), p["axis"], parent=parent,
                collection=col, range_deg=tuple(p["range_deg"]))
            pending.remove(p)
            progressed = True
        if not progressed:
            raise SystemExit("枢轴父子链成环或断链：%s" % ", ".join(q["name"] for q in pending))

    # 3 件：每个件建一个盒子，挂到 spec 指定的那个枢轴下
    # 材质：spec.MATERIALS 的值是 layered_material 的预设名，名字写错就停下并指名道姓
    mats = {}
    for slot in sorted(set(spec.MATERIALS)):
        kind = spec.MATERIALS[slot]
        try:
            mats[slot] = layered_material.build(kind, "M_" + slot)
        except KeyError:
            raise SystemExit("材质槽 %r 的预设 %r 不在 layered_material.PRESETS 里（可用：%s）"
                             % (slot, kind, ", ".join(sorted(layered_material.PRESETS))))
    for p in spec.PIVOTS:
        for part in p["parts"]:
            e = meshbuild.Collector()
            x0, x1, y0, y1, z0, z1 = spec.PARTS[part]["box"]
            meshbuild.box(e, *mm((x0, x1, y0, y1, z0, z1)), spec.PARTS[part]["slot"])
            ob = build_bpy.finish(part, e, col, mats, bevel=0.002, seal=True)
            rigkit.parent_keep_world(ob, by_name[p["name"]])

    # 4 枢轴证据：expect 由 spec 生成（每个枢轴列整棵子树里的网格）
    expect = spec.expect()
    report = rigcheck.pivot_report(root, 15.0, expect=expect)
    bad = [r for r in report["pivots"] if not r["ok"]]
    if not report["ok"]:
        for r in bad:
            print("RIG_FAIL %s missing=%s unexpected=%s rigid=%.3g drift=%.3g loc_err=%s"
                  % (r["name"], r["missing"], r["unexpected"], r["rigid_follow_error"],
                     r["non_descendant_drift"], r["location_error"]))
        if report["expect_unknown"]:
            print("RIG_FAIL expect 里有不存在的枢轴：%s" % report["expect_unknown"])

    n_obj = len([o for o in col.objects])
    n_piv = len([o for o in col.objects if o.get("is_pivot")])
    print("BUILD_OK objects=%d pivots=%d rig=%s" % (n_obj, n_piv, "pass" if report["ok"] else "fail"))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    sys.exit(main())