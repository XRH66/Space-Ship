# diff：`scripts/gate.py`（SK1-fix-rework1，完整副本在 `staging4/scripts/gate.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/gate.py
+++ b/scripts/gate.py
@@ -23,9 +23,9 @@
                   结论以"像 / 不像 / 缺失"开头）、差异清单（每条 {node, what, class, back_to, status}；每个"不像 / 缺失"的件都要有一条；
                   status ∈ 已修 / 用户接受，"待改"不过闸）、三项审计全部 pass
 跳步：只有用户明说才行，且要在对应交付物里写 "skipped": "用户原话 / 理由"。
-[实测：科幻叠板护臂——识别时漏了"面型 / 跟形 / 绕轴截面"，审计全过但做成了软的柱状环；本闸门由此而来。
- 之后又漏了"件上的件"（铰座做成方盒切断叠板）和"支承体从参考拟合"（手臂用直管 / 写死解剖比例）→ 加 role、profile_source、逐件对照。
- 冷读审查（金色护臂，多视图参考）：模板原文 / 关键词能蒙过闸、证据可用原图、id 可重复成环、没有视图表 → 改为结构化校验]
+[实测：由两个硬表面项目反推——识别时漏了"面型 / 跟形 / 绕轴截面"，审计全过但做成了软的柱状环；本闸门由此而来。
+ 之后又漏了"件上的件"（安装件被当成板的一段）和"支承体从参考拟合"（支承用直管 / 写死解剖比例）→ 加 role、profile_source、逐件对照。
+ 冷读审查（多视图参考）：模板原文 / 关键词能蒙过闸、证据可用原图、id 可重复成环、没有视图表 → 改为结构化校验]
 """
 import os
 import sys
@@ -50,7 +50,7 @@
 
 NODE_T = dict(
     id="<节点 id；根节点必须是 root>", name="<名称>", parent="<坐在 / 装在哪个件上（节点 id）；根节点为 null>",
-    role="<assembly（仅根）/ support 支承 / part 件 / mount 件上的安装件（铰座、凸台、带扣）/ detail 小件（刻线、小卷纹、缝线）>",
+    role="<assembly（仅根）/ support 支承 / part 件 / mount 件上的安装件（安装座、凸台、带扣、成组的紧固件）/ detail 小件（刻线、小卷纹、缝线）>",
     count=1, level="<初定级 L0–L4 / skip；阶段 2 复核>", evidence=["<参考局部放大图路径（ref_trace.py crop），不能是参考原图>"],
     interface="<坐在谁上、朝哪（原点放这里）>", symmetry="<镜像 / n 次旋转 / 平移 / 无>", repeat="<出现几次、哪些参数在变>",
     outline="<能否少参数曲线写出>", height="<台地 / 拱起 / 自由面；有无倒扣>", assembly="<支承 / 贴合 / 搭接 / 净距 / 斜接；压着谁 / 被谁压>",
@@ -438,7 +438,7 @@
                  level="L3", evidence=["ev.png"], inherited="none")
         b.update(k)
         return b
-    good = dict(object="x", refs=["ref.png"], classification={"主体": ["护臂"], "插图": [], "标注": [], "干扰物": [], "存疑": []},
+    good = dict(object="x", refs=["ref.png"], classification={"主体": ["主视图里的甲片"], "插图": [], "标注": [], "干扰物": [], "存疑": []},
                 views=[dict(id="v1", ref="ref.png", region="全图", facing="正视", use="primary")], ambiguities=["无"],
                 nodes=[dict(id="root", name="x", parent=None, role="assembly", count=1, level="L3", evidence=["ev.png"]),
                        n("arm", "root", role="support", surface="curved", section_along=dict(type="curve"), section_around=dict(type="curve"),
@@ -505,10 +505,10 @@
     A.update(iou=0.96, no_diff_basis="逐件都像", pieces=[dict(node="plate", closeup="cl.png", ref_crop="ev.png", verdict="像")])
     W(A, "accept.json")
     assert any("安装件 hinge" in x for x in check_accept(d)), "安装件没逐件对照应拦"
-    A["pieces"].append(dict(node="hinge", closeup="cl.png", ref_crop="ev.png", verdict="缺失：模型里没有铰座"))
+    A["pieces"].append(dict(node="hinge", closeup="cl.png", ref_crop="ev.png", verdict="缺失：模型里没有安装座"))
     W(A, "accept.json")
     assert any("差异清单里没有它" in x for x in check_accept(d)), "IoU 过线但件缺失、差异没列应拦"
-    A["differences"] = [{"node": "hinge", "what": "铰座漏做", "class": "遗漏", "back_to": "§4", "status": "待改"}]
+    A["differences"] = [{"node": "hinge", "what": "安装座漏做", "class": "遗漏", "back_to": "§4", "status": "待改"}]
     W(A, "accept.json")
     assert any("不能验收" in x for x in check_accept(d)), "差异待改应拦"
     A["differences"][0]["status"] = "已修"
```
