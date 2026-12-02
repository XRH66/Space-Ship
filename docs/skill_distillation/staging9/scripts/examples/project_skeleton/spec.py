# -*- coding: utf-8 -*-
"""项目数值源（骨架）：只放数据，不放几何。**全部是示例值**，换项目必须全部重量。

这是 ``scale-up.md`` §0 要的那个「单一数值源」的最小样子。每一项都对应一个闸门文件，
写完先跑 ``gate.py init <项目目录>`` 出模板，再把这些值填进去。

**单位统一是 mm**：几何、枢轴、锚点全部按毫米写，``build.py`` 只在 ``mm()`` 一处换算成米。
"""

# 单位：全项目统一，写进 measure.json 的 value/source 口径里  → gate/measure.json
UNITS = dict(length="mm", angle="deg")

# 参考清单：每张图一行，写清它管哪个维度  → gate/ident.json 的 refs / views
REFS = [
    dict(id="front", path="ref/front.png", use="primary", authority="高 / 宽"),      # 示例值
    dict(id="side", path="ref/side.png", use="primary", authority="深 / 高"),        # 示例值
]

# 锚点声明：整条尺寸链的基准，只声明一次  → gate/ident.json 的 anchors（SKILL §1）
ANCHORS = dict(
    what="整件高",                                    # 哪条可测的已知量（示例值）
    how="front 图上顶边到底边的像素高 × 标定后的 px/mm",   # 怎么测
    value=1200.0,                                     # 锚点值，mm（示例值）
    error_budget=6.0,                                 # 误差预算，mm（示例值）
    px_per_mm=0.62,                                   # 像素↔世界换算基准（示例值）
)

# 形参表：每个要拟合的量一行，值（mm）+ 来源 + 误差（mm）  → gate/measure.json
PARAMS = {
    "overall_len": dict(value=600.0, source="front: x=120..1312", error=4.0),      # 示例值
    "overall_width": dict(value=400.0, source="side: x=88..902", error=3.0),       # 示例值
    "overall_h": dict(value=60.0, source="front: y=640..1312", error=2.0),         # 示例值
}

# 整件：根空物体 + 总成集合  → gate/ident.json 的 root 节点、accept.json
ASSET = dict(name="EXAMPLE_ASSET", root="ROOT", collection="EXAMPLE_COL")

# 件表：件名（= 建出来的网格对象名）+ 本地盒（mm，世界坐标）+ 材质槽  → gate/ident.json 的节点
PARTS = {
    "LID": dict(box=(-300.0, 300.0, -200.0, 200.0, 500.0, 560.0), slot="shell"),   # 示例值
    "HANDLE": dict(box=(-40.0, 40.0, -15.0, 15.0, 560.0, 680.0), slot="trim"),    # 示例值
}

# 枢轴表：位置是**世界坐标 mm**；parent 写父枢轴的名字（不写 = 挂根）  → animated-assets.md §1
PIVOTS = [
    dict(name="PIV_LID", location=(0.0, 0.0, 560.0), axis="Y",
         range_deg=(0.0, 60.0), parent=None, parts=["LID"]),                        # 示例值
    dict(name="PIV_HANDLE", location=(250.0, 0.0, 620.0), axis="X",
         range_deg=(-30.0, 30.0), parent="PIV_LID", parts=["HANDLE"]),              # 示例值
]

# 材质槽：slot 键 → layered_material 的预设名  → materials.md
MATERIALS = {
    "shell": "metal_painted",      # 示例值
    "trim": "metal_bare",          # 示例值
}


def check():
    """自检：比例、区间、越界、父子名。闸门之前先跑它，别等闸门报错。"""
    assert UNITS.get("length") == "mm", "本骨架按 mm 写，改单位要同时改 build.mm()"
    assert REFS and len([r for r in REFS if r["use"] == "primary"]) >= 1, "至少要一张 primary 视图"
    for k, p in PARAMS.items():
        assert p.get("source"), "%s 没写来源" % k
        assert isinstance(p.get("error"), (int, float)) and p["error"] >= 0, "%s 的误差要是非负数" % k
    names = {p["name"] for p in PIVOTS}
    for p in PIVOTS:
        assert len(p["location"]) == 3, "%s 的位置要是三个数" % p["name"]
        lo, hi = p["range_deg"]
        assert lo <= hi, "%s 的行程区间反了" % p["name"]
        if p["parent"] is not None:
            assert p["parent"] in names, "%s 的父级 %r 不在 PIVOTS 里" % (p["name"], p["parent"])
        for part in p["parts"]:
            assert part in PARTS, "%s 挂的件 %r 不在 PARTS 里" % (p["name"], part)
    assert set(PARTS) == {x for p in PIVOTS for x in p["parts"]}, "有件没挂到任何枢轴上"
    return True


def subtree_parts(pivot_name):
    """这个枢轴**整棵子树**里的件名（含子枢轴挂的件）。rigcheck 的 expect 要的就是这个。"""
    out = []
    for p in PIVOTS:
        cur = p
        while cur is not None:
            if cur["name"] == pivot_name:
                out.extend(p["parts"])
                break
            nxt = cur["parent"]
            cur = next((q for q in PIVOTS if q["name"] == nxt), None)
    return out


def expect():
    """给 rigcheck.pivot_report 用：{枢轴名: [整棵子树里的网格名]}，每个带件的枢轴都要列。"""
    return {p["name"]: subtree_parts(p["name"]) for p in PIVOTS if subtree_parts(p["name"])}