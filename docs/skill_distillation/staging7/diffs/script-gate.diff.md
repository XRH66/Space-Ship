# diff：`scripts/gate.py`（SK3-fix，完整副本在 `staging7/scripts/gate.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/gate.py
+++ b/scripts/gate.py
@@ -6,7 +6,7 @@
     python gate.py init <项目目录>              写模板：ident.json / selfcheck.json / measure.json / accept.json（已有不覆盖）
     python gate.py <步> <项目目录>              步 ∈ ident / selfcheck / measure / accept；退出码 0 = 过，1 = 不过
     python gate.py all <项目目录>               依次检查，停在第一个不过的
-    python gate.py --selftest
+    python -B gate.py --selftest
 
 各步交付物（项目目录下 gate/ 子目录）。字段语义见 references/levels.md §1c（字段表）。
   ident.json      参考清点（classification 五类、views 视图表，至少一个 primary）、歧义清单（ambiguities）、构件树：
```
