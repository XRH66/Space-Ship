# diff：`scripts/cold_check.py`（SK3-fix，完整副本在 `staging7/scripts/cold_check.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/cold_check.py
+++ b/scripts/cold_check.py
@@ -1,7 +1,7 @@
 """构建脚本的静态检查（在 Blender 外用普通 Python 跑）。
 
     python cold_check.py <dir_or_file> [...]
-    python cold_check.py --selftest
+    python -B cold_check.py --selftest
 
 为什么需要：在 Blender 会话里 importlib.reload 不会清掉模块旧属性，被误删的函数仍在内存里，
 热构建照样通过，直到重开 Blender 才报"未定义"。这一步在提交 / 交付前把这类问题提前抓出来。
```
