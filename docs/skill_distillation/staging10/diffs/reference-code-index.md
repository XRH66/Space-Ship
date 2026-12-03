# diff：`references/code-index.md`（SK5-fix，7 处）

> 定位一律按锚点原文，不按行号；替换块是该位置**改完之后**的完整文本。

---

## Hunk 1：5 verify_packed 自检归到纯 Python 行（C2）

**锚点**：

```text
| 纯 Python，收 `--selftest` | `python -B scripts/<脚本> --selftest` | `formkit.py`、`refcalib.py`、`scanstruct.py`、`silhouette_iou.py`、`texture_gate.py`、`detail_tex.py`、`detail_decal.py`、`detailgen.py`、`decalsafe.py`、`poly2d.py`、`polyline.py`、`meshbuild.py`、`prims.py`、`sectionkit.py`、`cold_check.py` |
```

```markdown
| 纯 Python，收 `--selftest` | `python -B scripts/<脚本> --selftest` | `formkit.py`、`refcalib.py`、`scanstruct.py`、`silhouette_iou.py`、`texture_gate.py`、`detail_tex.py`、`detail_decal.py`、`detailgen.py`、`decalsafe.py`、`poly2d.py`、`polyline.py`、`meshbuild.py`、`prims.py`、`sectionkit.py`、`cold_check.py`、`verify_packed.py`（`import bpy` 在函数里延迟导入，纯 Python `7/7`；bpy 通道下也照常能跑） |
```

## Hunk 2：5 verify_packed 从 bpy 行移除（C2）

**锚点**：

```text
| bpy，参数放 `--` 之后 | `blender -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python scripts/<脚本> -- --selftest` | `eval_audit.py`、`verify_packed.py`、`anchor_export.py`、`rigcheck.py`、`layered_material.py`、`rigkit.py`、`decalbake.py`、`maskrender.py`、`boolops.py`、`build_bpy.py`、`meshquery.py` |
```

```markdown
| bpy，参数放 `--` 之后 | `blender -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python scripts/<脚本> -- --selftest` | `eval_audit.py`、`anchor_export.py`、`rigcheck.py`、`layered_material.py`、`rigkit.py`、`decalbake.py`、`maskrender.py`、`boolops.py`、`build_bpy.py`、`meshquery.py` |
```

## Hunk 3：4 audit_instances 用法行加 --allow

**锚点**：

```text
| `audit_instances.py` (bpy) | 实例间 / 对象间干涉 | `-- 载体…`；`-- --objects 对象或集合…` | `geometry-math.md` §9 | — | [实测] |
```

```markdown
| `audit_instances.py` (bpy) | 实例间 / 对象间干涉；**设计接触白名单** `--allow A,B`（可重复，实例模式下是实例源对象名，`A,A` 是同源实例之间；对象模式下是对象名）——命中的对进 `allowed_contacts` 带计数、不计入判定，其余照旧进违规列表；只做分流，不测穿透深度 | `-- 载体…`；`-- --objects 对象或集合…`；`-- --allow A,B` | `geometry-math.md` §9 | — | [实测] |
```

## Hunk 4：6 G2：roofkit 行补范围

**锚点**：

```text
| `roofkit.py` | 中式翼角屋顶转角：刀锋族 / 真转角族（sag 连续），输出多边形汤与残差线 | [实测] |
```

```markdown
| `roofkit.py` | 中式翼角屋顶转角：刀锋族 / 真转角族（sag 连续），输出多边形汤与残差线。**范围**：只做**矩形平面的 90° 转角**（`plan_angle` ≠ 90° 直接 `NotImplementedError`）；不含歇山山花、博风、正脊收头——那几样按项目现写 | [实测] |
```

## Hunk 5：7 回归行的案例读数删掉

**锚点**：

```text
回归：用 support / sweep / arrange / instancing 重写一个旧项目的 stage2 导出，产出与原版逐字节相同；用它们做非建筑的一类薄片叠甲件，0 自交、133 片实例 0 对（哈希与读数见 `case-xiuxian.md`、`case-bracer.md`）。
```

```markdown
回归：用 support / sweep / arrange / instancing 重写一个旧项目的导出，产出与原版逐字节相同；用它们做非建筑的一类薄片叠甲件，自交与实例对数为 0（哈希与读数见 `case-xiuxian.md`、`case-bracer.md`）。
```

## Hunk 6：7 「本项目 spec」改成「你项目的 spec」

**锚点**：`- **这一步算项目几何，按项目现写**：轮心位置、半径、板厚都来自本项目 spec，skill 不替你定。`

```markdown
- **这一步算项目几何，按项目现写**：轮心位置、半径、板厚都来自你项目的 spec（这个 skill 不替你定）。
```

## Hunk 7：6 L2：读数那句不再自相矛盾

**锚点**：

```text
- **读数**（一次性验收探针，不随 skill 发布；四个半径 320 / 260 / 210 / 180 的轮）：B 的**顶点**到圆心的最近距离与 Rᵢ 的最大偏差 **2.0e-13 mm**；B 不自交；同样的轮心折线改用 `offset_path` 偏移时，最近距离偏差最大 **421.5 mm**。
```

```markdown
- **读数**：验收探针本身**不随 skill 发布**（它在抽取/校正工作区里，编号见抽取工作记录）；下面是它当时跑出来的数，只作量级参考——四个半径 320 / 260 / 210 / 180 的轮，B 的**顶点**到圆心的最近距离与 Rᵢ 的最大偏差 **2.0e-13 mm**，B 不自交；同样的轮心折线改用 `offset_path` 偏移时，最近距离偏差最大 **421.5 mm**。
```

---

## 影响

- 5 verify_packed 自检归到纯 Python 行（C2）
- 5 verify_packed 从 bpy 行移除（C2）
- 4 audit_instances 用法行加 --allow
- 6 G2：roofkit 行补范围
- 7 回归行的案例读数删掉
- 7 「本项目 spec」改成「你项目的 spec」
- 6 L2：读数那句不再自相矛盾
