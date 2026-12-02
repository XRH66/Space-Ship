# diff：`scripts/layered_material.py`（SK3-fix，完整副本在 `staging7/scripts/layered_material.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/layered_material.py
+++ b/scripts/layered_material.py
@@ -11,7 +11,7 @@
     LM.build("stone", "M_Stone")           # kind ∈ LM.KINDS；返回 bpy 材质
     LM.build("wood", "M_Beam", axis="X", k=0.9, col=(0.12, 0.09, 0.07))   # 关键字 = 覆盖默认参数
 用法 B（无头色板自检）：
-    blender --background --factory-startup --python-exit-code 1 --python layered_material.py -- --swatch out.png
+    blender --background --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python layered_material.py -- --swatch out.png
     → 每种材质一个倒角立方体，侧光 + Cycles 出一张色板图。
 
 约定：
@@ -815,6 +815,10 @@
 
 
 if __name__ == "__main__" and "--" in sys.argv:
+    try:
+        sys.stdout.reconfigure(encoding="utf-8")
+    except Exception:
+        pass
     a = sys.argv[sys.argv.index("--") + 1:]
     if a[:1] == ["--swatch"] and len(a) >= 2:
         swatch(a[1])
```
