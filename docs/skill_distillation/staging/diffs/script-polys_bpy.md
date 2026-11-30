# diff：`scripts/polys_bpy.py:37`（按显示名查节点 → 按类型查）

**为什么改**：该行按显示名取原理化 BSDF。界面语言不是英文时名字被本地化，`get` 返回 `None`，材质只剩默认灰，且不报错。

**原文（第 33–42 行）**：

```python
def _material(name, color):
    import bpy
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = tuple(color) + (1.0,)
        bsdf.inputs["Roughness"].default_value = 0.8
    m.diffuse_color = tuple(color) + (1.0,)
    return m
```

**改为**：

```python
def _material(name, color):
    import bpy
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = tuple(color) + (1.0,)
        bsdf.inputs["Roughness"].default_value = 0.8
    else:
        print("POLYS_WARN no BSDF_PRINCIPLED node; color only")
    m.diffuse_color = tuple(color) + (1.0,)
    return m
```

**验证**：`polys_bpy.build_from` 建一个带材质的件，在中文界面下确认材质色与粗糙度生效；旧写法在中文界面下 `bsdf` 为 `None`（静默失效）。
**同文件其它同类调用**：无。
