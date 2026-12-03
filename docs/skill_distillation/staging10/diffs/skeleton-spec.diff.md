# diff：`examples/project_skeleton/spec.py`（SK5-fix）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/examples/project_skeleton/spec.py
+++ b/scripts/examples/project_skeleton/spec.py
@@ -12,17 +12,20 @@
 
 # 参考清单：每张图一行，写清它管哪个维度  → gate/ident.json 的 refs / views
 REFS = [
-    dict(id="front", path="ref/front.png", use="primary", authority="高 / 宽"),      # 示例值
-    dict(id="side", path="ref/side.png", use="primary", authority="深 / 高"),        # 示例值
+    dict(id="front", path="ref/front.png", use="primary", facing="正视", region="全图", authority="高 / 宽"),   # 示例值
+    dict(id="side", path="ref/side.png", use="aux", facing="正视", region="全图", authority="深 / 高"),          # 示例值
 ]
 
-# 锚点声明：整条尺寸链的基准，只声明一次  → gate/ident.json 的 anchors（SKILL §1）
+# 锚点声明：整条尺寸链的基准，一个资产只允许一个主锚  → gate/ident.json 的 anchor（SKILL §1、fitting.md §0b）
+# 键名与 gate.check_ident 校验的一致，用 ident_anchor() 转成可直接写进 JSON 的形状。
 ANCHORS = dict(
-    what="整件高",                                    # 哪条可测的已知量（示例值）
-    how="front 图上顶边到底边的像素高 × 标定后的 px/mm",   # 怎么测
-    value=1200.0,                                     # 锚点值，mm（示例值）
-    error_budget=6.0,                                 # 误差预算，mm（示例值）
-    px_per_mm=0.62,                                   # 像素↔世界换算基准（示例值）
+    what="整件高",                                     # 量：哪条可测的已知量（示例值）
+    value=1200.0,                                      # 值，mm（示例值）
+    unit="mm",                                         # 单位
+    how="front 图上顶边到底边的像素高 × 标定后的 px/mm",    # 怎么测
+    basis="0.62 px/mm，由 ref/front.png 里 2 m 标尺回代",   # 换算基准与它的来源
+    error_budget=6.0,                                  # 误差预算，mm（示例值）
+    checks=[dict(what="底宽", value=1800.0, source="side 图最外两点，误差 3 mm")],   # 只校核主锚，不参与定尺寸
 )
 
 # 形参表：每个要拟合的量一行，值（mm）+ 来源 + 误差（mm）  → gate/measure.json
@@ -56,9 +59,35 @@
 }
 
 
+def ident_refs():
+    """→ ident.json 的 `refs`。**注意**：gate 只收字符串路径列表，REFS 里的 dict 不能原样照抄。"""
+    return [r["path"] for r in REFS]
+
+
+def ident_views():
+    """→ ident.json 的 `views`。ref 用路径，与 ident_refs() 对齐；facing / region 没填会被闸门拦。"""
+    return [dict(id=r["id"], ref=r["path"], region=r.get("region", ""), facing=r.get("facing", ""),
+                 use=r["use"], note=r.get("note", "")) for r in REFS]
+
+
+def ident_anchor():
+    """→ ident.json 的 `anchor`。键名与 gate.check_ident 一致，可直接 json.dump。"""
+    A = ANCHORS
+    return dict(what=A["what"], value=float(A["value"]), unit=A["unit"], how=A["how"], basis=A["basis"],
+                error_budget=float(A["error_budget"]),
+                checks=[dict(what=c["what"], value=float(c["value"]), source=c["source"])
+                        for c in A.get("checks", [])])
+
+
 def check():
     """自检：比例、区间、越界、父子名。闸门之前先跑它，别等闸门报错。"""
     assert UNITS.get("length") == "mm", "本骨架按 mm 写，改单位要同时改 build.mm()"
+    A = ANCHORS
+    assert A.get("unit") == "mm", "ANCHORS.unit 要与 UNITS.length 一致"
+    assert isinstance(A.get("value"), (int, float)) and A["value"] > 0, "ANCHORS.value 要是正数"
+    assert isinstance(A.get("error_budget"), (int, float)) and A["error_budget"] >= 0, "ANCHORS.error_budget 要是非负数"
+    for c in A.get("checks", []):
+        assert c.get("what") and c.get("source"), "ANCHORS.checks 每项要有 what / value / source"
     assert REFS and len([r for r in REFS if r["use"] == "primary"]) >= 1, "至少要一张 primary 视图"
     for k, p in PARAMS.items():
         assert p.get("source"), "%s 没写来源" % k
```
