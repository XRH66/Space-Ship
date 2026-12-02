# diff：`scripts/texture_gate.py`（SK3-fix，完整副本在 `staging7/scripts/texture_gate.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/texture_gate.py
+++ b/scripts/texture_gate.py
@@ -6,7 +6,7 @@
 自己的材质语言定（见 references/detail-maps.md）。
 
 用法：
-  python texture_gate.py --selftest
+  python -B texture_gate.py --selftest
   python texture_gate.py --contract contract.json a.png b.png ...
   python texture_gate.py --neutral B=0 --tol B=2 --alpha-max 95 a.png
 
@@ -183,4 +183,8 @@
 
 
 if __name__ == "__main__":
+    try:
+        sys.stdout.reconfigure(encoding="utf-8")
+    except Exception:
+        pass
     sys.exit(main())
```
