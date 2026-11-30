# diff：`scripts/layered_material.py:606`（按显示名查节点 → 按类型查）

**为什么改**：该行按显示名取世界背景节点。界面语言不是英文时，节点名会被本地化，查找抛 `KeyError`（见 `blender-api.md` §2 第 5 条）。

**原文（第 603–606 行）**：

```python
    if sc.world is None:
        sc.world = bpy.data.worlds.new("SW_World")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35
```

**改为**：

```python
    if sc.world is None:
        sc.world = bpy.data.worlds.new("SW_World")
    sc.world.use_nodes = True
    bg = next((n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg is not None:
        bg.inputs["Strength"].default_value = 0.35
    else:
        print("SWATCH_WARN world has no BACKGROUND node; skip strength")
```

**验证**：色板自检 `python layered_material.py -- --swatch out.png` 在英文与中文界面各跑一次；两次都应输出 `SWATCH …`，且不抛 `KeyError`。
**同文件其它同类调用**：无（已 grep `nodes["` 与 `nodes.get(`）。
