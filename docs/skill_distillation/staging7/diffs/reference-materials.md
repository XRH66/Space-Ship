# diff：`references/materials.md`（SK3-fix + rework1，2 处）

> 定位一律按锚点原文，不按行号；替换块是该位置**改完之后**的完整文本，原样替换即可。
> 表格只改行，不往表格中间插段落；新规则的「适用范围 / 反例」跟在该条同一段或紧邻的列表项。

---

## Hunk 1：1 色板自检命令：补 scripts/ 前缀与守卫

**锚点**：

```text
- 无头色板自检：`blender --background --factory-startup --python-exit-code 1 --python layered_material.py -- --swatch out.png`。
```

```markdown
- 无头色板自检：`blender --background --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python scripts/layered_material.py -- --swatch out.png`。
```

## Hunk 2：1 金属预设自检命令：补 scripts/ 前缀与守卫

**锚点**：

```text
- 金属预设自检：`blender --background --factory-startup --python-exit-code 1 --python layered_material.py -- --selftest`（节点树能建出来 + 金属度 / 粗糙度的图区间落在 `METAL_DECL` 声明的区间内）。
```

```markdown
- 金属预设自检：`blender --background --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python scripts/layered_material.py -- --selftest`（节点树能建出来 + 金属度 / 粗糙度的图区间落在 `METAL_DECL` 声明的区间内）。
```

---

## 影响

- 1 色板自检命令：补 scripts/ 前缀与守卫
- 1 金属预设自检命令：补 scripts/ 前缀与守卫
