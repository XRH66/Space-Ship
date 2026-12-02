# diff：`scripts/instancing.py`（SK3-fix，完整副本在 `staging7/scripts/instancing.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/instancing.py
+++ b/scripts/instancing.py
@@ -14,7 +14,7 @@
                                          （上层整体下放 / 抬起多少才不穿；extra 含倒角、截面翻滚 w/2·|roll|、弯折余量）
   save_json(recs, path) / load_json(path)
   points_to_blender(recs, name, coll)    （Blender 内）点网格 + 属性 rot / scl / var，交给 GN 实例器
-[实测：case-xiuxian椽：两层叠放 drop = max(yc_top − fc_bot) + FC_W/2·|roll| + CLEAR，实例干涉 63 → 0]
+[实测：椽的两层叠放用左式求 drop（读数见 `case-xiuxian.md`）：drop = max(yc_top − fc_bot) + FC_W/2·|roll| + CLEAR]
 """
 import json
 import math
```
