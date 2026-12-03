# diff：`examples/project_skeleton/README.md`（SK5-fix）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/examples/project_skeleton/README.md
+++ b/scripts/examples/project_skeleton/README.md
@@ -37,6 +37,9 @@
 
 ## 骨架里的几处约定
 
+- **锚点**：`spec.ANCHORS` 的键与 `gate/ident.json` 的 `anchor` 一致（`what / value / unit / how / basis / error_budget`，可选 `checks`），用 `spec.ident_anchor()` 转换后直接写进 JSON；`spec.ident_refs()` / `spec.ident_views()` 同理——`REFS` 是 dict 列表，**不能**原样填进 `refs`（那边只收字符串路径）。
+- **材质**：`spec.MATERIALS` 的值是 `layered_material` 的预设名，`build.py` 直接 `layered_material.build(预设, "M_"+槽)`；名字写错会停下并打印是哪个槽、哪个名字。要逐件色差就传 `inst_var`（见 `materials.md` 叠层第 1 条）。
+
 - `sys.dont_write_bytecode = True` 必须写在 `sys.path.insert` **之前**，否则 skill 的 `scripts/` 会被写 `.pyc`。
 - 枢轴的父级按**名字**查（`spec.PIVOTS[*]["parent"]`），名字不存在直接报错退出，不静默挂根。
 - `expect` 由 `spec.expect()` 生成：**每个枢轴列它整棵子树里的网格**（上级枢轴要包含下级枢轴挂的件）——`rigcheck` 就是这么比的，只写自己那级会被判 `unexpected`。
```
