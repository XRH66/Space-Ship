# diff：`scripts/examples/ref02_refit.py`（SK2-fix，完整副本在 `staging5/scripts/examples/ref02_refit.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/examples/ref02_refit.py
+++ b/scripts/examples/ref02_refit.py
@@ -2,6 +2,9 @@
 
 注意：这条线后来证明是仰视下檐底深色带的下边（透视轮廓），不是檐口立面线。本脚本只演示拟合方法
 （密集取点、去位姿、下限、残差、换对象族），它的骨架不能当檐下皮用。
+
+**案例脚本**：下面的常数（`AX` / `GY` / `MMPX` / `XS`）与默认参考图都是 `case-xiuxian.md` 的读数，
+只作写法参考。换项目必须全部重量——不要把这些数字当默认值，也不要把 ref02 的结论套到别的参考上。
 
     python examples/ref02_refit.py [--ref PATH] [--out DIR] [--project PRJ]
 
```
