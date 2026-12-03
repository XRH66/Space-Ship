# diff：`scripts/gate.py`（SK5-fix，完整副本在 `staging10/scripts/gate.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/gate.py
+++ b/scripts/gate.py
@@ -68,6 +68,9 @@
 TEMPLATES = {
     "ident.json": dict(
         object="", refs=[],
+        anchor=dict(what="<主锚是什么量：一个资产只允许一个主锚（fitting.md §0b）>", value=None, unit="<mm | m | px>",
+                    how="<怎么测：哪张视图、哪条线、什么方法>",
+                    basis="<换算基准：px/mm 比与它的来源；或已知长度的出处>", error_budget=None, checks=[]),
         classification={k: ["<参考里哪样东西 / 哪块区域>"] for k in CLASSES},
         views=[dict(id="<v1>", ref="<refs 里的哪张>", region="<x0 y0 x1 y1 或 全图>", facing="<正视 / 转约 20° / 仰视；有无强透视>",
                     use="<primary | aux | ignore>", note="<与其他视图对不上的地方>")],
@@ -156,6 +159,30 @@
     refs = [r for r in (J.get("refs") or []) if isinstance(r, str)]
     if not refs or not all(_exists(d, r) for r in refs):
         err.append("refs 为空或文件不存在")
+    # —— 锚点声明（全资产一个主锚；旧项目没有它从此过不了闸，补齐方式见 levels.md §1c）——
+    AN = J.get("anchor")
+    if not isinstance(AN, dict):
+        err.append("anchor 缺失：ident.json 顶层要写主锚声明（what / value / unit / how / basis / error_budget）")
+    else:
+        for k in ("what", "unit", "how", "basis"):
+            if _blank(AN.get(k)):
+                err.append("anchor.%s 没填或还是模板占位" % k)
+        v, eb = AN.get("value"), AN.get("error_budget")
+        if not isinstance(v, (int, float)) or isinstance(v, bool) or v <= 0:
+            err.append("anchor.value 须为正数（实测值，不是占位）")
+        if not isinstance(eb, (int, float)) or isinstance(eb, bool) or eb < 0:
+            err.append("anchor.error_budget 须为非负数")
+        CH = AN.get("checks")
+        if not isinstance(CH, list):
+            err.append("anchor.checks 须为列表（没有校核量就写 []）")
+        else:
+            for c in CH:
+                if not isinstance(c, dict) or _blank(c.get("what")) or _blank(c.get("source")):
+                    err.append("anchor.checks 每项要有 what / value / source（只校核主锚，不参与定尺寸）")
+                    break
+                if not isinstance(c.get("value"), (int, float)) or isinstance(c.get("value"), bool):
+                    err.append("anchor.checks 的 value 要是数字")
+                    break
     # —— 参考清点 ——
     C = J.get("classification")
     if not isinstance(C, dict) or set(C) - set(CLASSES) or _blank(C.get("主体")):
@@ -438,7 +465,11 @@
                  level="L3", evidence=["ev.png"], inherited="none")
         b.update(k)
         return b
-    good = dict(object="x", refs=["ref.png"], classification={"主体": ["主视图里的甲片"], "插图": [], "标注": [], "干扰物": [], "存疑": []},
+    AN = dict(what="整件高", value=1200.0, unit="mm", how="front 图顶边到底边 × 标定",
+              basis="0.62 px/mm，由 ref.png 的 2 m 标尺回代", error_budget=6.0,
+              checks=[dict(what="底宽", value=1800.0, source="side 图最外两点")])
+    good = dict(object="x", refs=["ref.png"], anchor=copy.deepcopy(AN),
+                classification={"主体": ["主视图里的甲片"], "插图": [], "标注": [], "干扰物": [], "存疑": []},
                 views=[dict(id="v1", ref="ref.png", region="全图", facing="正视", use="primary")], ambiguities=["无"],
                 nodes=[dict(id="root", name="x", parent=None, role="assembly", count=1, level="L3", evidence=["ev.png"]),
                        n("arm", "root", role="support", surface="curved", section_along=dict(type="curve"), section_around=dict(type="curve"),
@@ -472,6 +503,13 @@
     bad("原图换名当证据应拦", "参考原图", lambda J: J["nodes"][3].update(evidence=["ref_copy.png"]))
     bad("视图 id 重复应拦", "视图 id 重复", lambda J: J["views"].append(dict(J["views"][0])))
     bad("存疑不进歧义应拦", "存疑", lambda J: J["classification"].update({"存疑": ["顶板下细板"]}))
+    # —— 锚点声明：1 个正例（上面 good 已含）+ 4 个反例 ——
+    bad("缺 anchor 应拦", "anchor 缺失", lambda J: J.pop("anchor"))
+    bad("anchor 留模板原文应拦", "anchor.what",
+        lambda J: J["anchor"].update(what=TEMPLATES["ident.json"]["anchor"]["what"]))
+    bad("anchor.value 不是数应拦", "anchor.value", lambda J: J["anchor"].update(value="1200mm"))
+    bad("anchor.error_budget 为负应拦", "error_budget", lambda J: J["anchor"].update(error_budget=-1.0))
+    bad("anchor.checks 缺 source 应拦", "anchor.checks", lambda J: J["anchor"]["checks"].append(dict(what="底宽", value=1.0)))
     W(good)
     S = dict(nodes={k: dict(checked={c: "核过：无问题" for c in CHECKS}, found="无") for k in ("arm", "plate", "hinge")},
              blockout_compare="bo.png", user_review="pending")
@@ -530,7 +568,7 @@
     S["user_review"] = "pending"
     W(S, "selfcheck.json")
     assert any("selfcheck" in x for x in check_accept(d)), "检查点 A 没过，accept 应拦"
-    print("gate selftest ok：模板不过；填全过；模板原文 / 证据用原图 / id 重复 / 成环 / 先验当来源 / 支承不写交付 / 段数非整数 / "
+    print("gate selftest ok：模板不过；填全过（含 anchor 正例）；anchor 缺 / 留模板原文 / value 非数 / error_budget 为负 / checks 缺来源 各拦；模板原文 / 证据用原图 / id 重复 / 成环 / 先验当来源 / 支承不写交付 / 段数非整数 / "
           "count 非正 / 刚性跟形 / 硬表面两向曲线 / mixed 无说明 / 无主视图 / 根角色错 / detail 无去向 / 安装件挂根 各拦；"
           "原图换名 / 视图 id 重复 / 存疑不进歧义 各拦；未过目、照抄清单、单字符结论、改树后未重过、粗模用原图拦；"
           "IoU 不够、无逐件对照、空差异无依据、安装件漏对照、不像 / 缺失没进差异、差异待改、特写与参考同图、审计不全、对比图用原图、A 没过 各拦")
```
