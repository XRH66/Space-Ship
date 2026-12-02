# diff：`scripts/anchor_export.py`（SK4-fix，完整副本在 `staging9/scripts/anchor_export.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/anchor_export.py
+++ b/scripts/anchor_export.py
@@ -233,6 +233,11 @@
         sys.stdout.reconfigure(encoding="utf-8")
     except Exception:
         pass
-    if '--selftest' in sys.argv:
+    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
+    for tok in args:
+        if tok.startswith('--') and tok != '--selftest':
+            print('不认识的参数：%s（anchor_export 只认 --selftest）' % tok, file=sys.stderr)
+            raise SystemExit(2)
+    if '--selftest' in args:
         sys.exit(0 if _selftest() else 1)
     print(__doc__)```
