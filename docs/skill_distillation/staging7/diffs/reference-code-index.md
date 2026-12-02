# diff：`references/code-index.md`（SK3-fix + rework1，11 处）

> 定位一律按锚点原文，不按行号；替换块是该位置**改完之后**的完整文本，原样替换即可。
> 表格只改行，不往表格中间插段落；新规则的「适用范围 / 反例」跟在该条同一段或紧邻的列表项。

---

## Hunk 1：1 一键总测命令加 -B（C1）

**锚点**：

```text
一键测几何原语层：`python scripts/primitives_selftest.py`。
```

```markdown
一键测几何原语层：`python -B scripts/primitives_selftest.py`（`-B` 不能省，理由见本节末「别在 skill 目录里留 `__pycache__`」）。
```

## Hunk 2：1 bpy 那行的命令模板加 --python-expr 守卫（C2）

**锚点**：

```text
| bpy，参数放 `--` 之后 | `blender -b --factory-startup --python-exit-code 1 --python scripts/<脚本> -- --selftest` | `eval_audit.py`、`verify_packed.py`、`anchor_export.py`、`rigcheck.py`、`layered_material.py`、`rigkit.py`、`decalbake.py`、`maskrender.py`、`boolops.py`、`build_bpy.py`、`meshquery.py` |
```

```markdown
| bpy，参数放 `--` 之后 | `blender -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python scripts/<脚本> -- --selftest` | `eval_audit.py`、`verify_packed.py`、`anchor_export.py`、`rigcheck.py`、`layered_material.py`、`rigkit.py`、`decalbake.py`、`maskrender.py`、`boolops.py`、`build_bpy.py`、`meshquery.py` |
```

## Hunk 3：1 例外 4 的命令加守卫（C2）

**锚点**：

```text
- **例外 4 `rigcheck_selftest.py`**：bpy 脚本，不带参数直接跑——`blender -b --factory-startup --python-exit-code 1 --python scripts/rigcheck_selftest.py`；它和 `rigcheck.py -- --selftest` 走同一个入口，输出与退出码一致。
```

```markdown
- **例外 4 `rigcheck_selftest.py`**：bpy 脚本，不带参数直接跑——`blender -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python scripts/rigcheck_selftest.py`；它和 `rigcheck.py -- --selftest` 走同一个入口，输出与退出码一致。
```

## Hunk 4：1 --swatch 的命令加守卫（C3）

**锚点**：

```text
- **`layered_material.py` 的 `--swatch`**：色板自检是另一条命令 `blender -b --factory-startup --python-exit-code 1 --python scripts/layered_material.py -- --swatch out.png`，和 `--selftest` 不是一回事。
```

```markdown
- **`layered_material.py` 的 `--swatch`**：色板自检是另一条命令 `blender -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python scripts/layered_material.py -- --swatch out.png`，和 `--selftest` 不是一回事。
```

## Hunk 5：1 缓存守卫：按「谁 import 了 skill 模块」判，不按命令在哪个目录跑

**锚点**：

```text
**别在 skill 目录里留 `__pycache__`**：import 兄弟模块会在 `scripts/` 下写 `.pyc`，攒下来会跟着 skill 一起发布。纯 Python 侧用 `python -B`，或在环境里设 `PYTHONDONTWRITEBYTECODE=1`。**Blender 侧不认这个环境变量**（它默认不读系统环境，见 `blender-api.md` #30），要在 `--python` 前加一句：`blender -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python scripts/<脚本> -- --selftest`。跑完 `ls scripts/__pycache__` 确认没留下。
```

```markdown
**别在 skill 目录里留 `__pycache__`**：import 兄弟模块会在 `scripts/` 下写 `.pyc`，攒下来会跟着 skill 一起发布。

- **判据是「谁 import 了 skill 模块」，不是「命令在哪个目录跑」**：`.pyc` 写在**被 import 的模块文件旁边**，所以不管当前目录在哪，只要这个进程 import 了 skill `scripts/` 里的模块，缓存就落在 `scripts/` 下。
- **由 skill 自己脚本起头的命令一律带守卫**：自检、色板（`--swatch`）、审计（`eval_audit` / `audit_instances`）、打包验真（`verify_packed --check`）。
- **两种守卫**：纯 Python 侧用 `python -B`，或在环境里设 `PYTHONDONTWRITEBYTECODE=1`；**Blender 侧不认这个环境变量**（它默认不读系统环境，见 `blender-api.md` #30），要在 `--python` 之前加一句 `--python-expr "import sys; sys.dont_write_bytecode=True"`：`blender -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python scripts/<脚本> -- --selftest`。
- **项目自己的 `build.py`** 不必在命令行上加守卫，但要在开头写一行 `sys.dont_write_bytecode = True`（放在 `sys.path.insert` 之前，见 `toolchain.md`「从项目脚本里 import skill 脚本」）：这一行管的是「这个进程之后 import 的东西都不写缓存」，比命令行参数可靠。
- **适用范围**：skill 目录会被发布或共享的场合（本 skill 就是这么用的）。
- **反例**：项目自己目录下的模块写缓存无害——项目不进版本控制、也不给别人拿走，那几个 `.pyc` 不用管。

跑完 `ls scripts/__pycache__` 确认没留下（`ls` 在 pwsh 里是 `Get-ChildItem` 的别名，可以直接用）。
```

## Hunk 6：3 arrange 行补 loop_stations

**锚点**：

```text
| `arrange.py` | 面上 / 线上排布：起点、推进、停止、收口、成组随机 | `starts_along`、`march`（步长可为函数）、`fit`、`group_noise`、`gap_scale`、`ray_polyline` | `levels.md` §4 | [实测] |
```

```markdown
| `arrange.py` | 面上 / 线上排布：起点、推进、停止、收口、成组随机；**闭合环上等弧长排件**（履带 / 链条 / 传送带） | `starts_along`、`loop_stations`（闭合环：件数取整使首尾刚好接上）、`march`（步长可为函数）、`fit`、`group_noise`、`gap_scale`、`ray_polyline`、`dist_to_polyline`、`resample` | `levels.md` §4，下面的「闭合链排件」 | [实测]；`loop_stations` [自检，含反向场景] |
```

## Hunk 7：3 「还没抽的原语」删掉闭合链那条，改成指针

**锚点**：

```text
- **沿闭合路径等弧长排件，且转弯处两端姿态要匹配**（履带、链条、传送带）[待验证]：没有现成原语，用现有两层拼——`arrange.starts_along(B, pitch, phase)` 按弧长给每件的站位、切向和弧长 `s`（闭合环先把首点接到 `B` 末尾再算；节距取 `L / round(L / 名义节距)`，整数件才能刚好首尾闭合）；法向沿用 `sweep.stations3` 的标架做法；`sweep.join(legs, closed=True)` 只在要把环带本身扫成一圈实体（例如履带内侧的导轨带）时用。件按站标架摆。`arrange.march` 是沿方向场逐步推进、不按弧长，别用错。拼的时候四个坑：① 闭合环的**首尾接缝**必须按弧长对齐，不能按索引对齐，否则最后一件与第一件错开半件；② 弧长在转弯处被外轨拉长，件的**外轨 / 内轨长度不同**，等弧长要沿中性线取，摆的时候按内外差做微调（或允许重叠，履带板本来就没贴死）；③ 转弯处相邻两件的**两端切向都不一致**，全刚性的板在半径太小时会互穿，先量最小转弯半径再定节距；④ 链轮处的板不是平贴，得按齿形抬一段——这一条不在原语范围内，按项目现写。适用范围：沿一条闭合曲线等距布刚件；反例是软带（皮带、帆布）——它靠拉伸贴形，不吃等弧长那一套，直接 `sweep` 一条闭合环带即可。
```

```markdown
- 履带 / 链条的闭合链排件已抽成 `arrange.loop_stations`（见下面的「闭合链排件」节）。`arrange.march` 是沿方向场逐步推进、不按弧长，别拿它排闭环。
```

## Hunk 8：3 新增「闭合链排件」小节（使用须知）

**锚点**：

```text
回归：用 support / sweep / arrange / instancing 重写一个旧项目的 stage2 导出，产出与原版逐字节相同；用它们做非建筑的一类薄片叠甲件，0 自交、133 片实例 0 对（哈希与读数见 `case-xiuxian.md`、`case-bracer.md`）。
```

````markdown
回归：用 support / sweep / arrange / instancing 重写一个旧项目的 stage2 导出，产出与原版逐字节相同；用它们做非建筑的一类薄片叠甲件，0 自交、133 片实例 0 对（哈希与读数见 `case-xiuxian.md`、`case-bracer.md`）。

### 闭合链排件：履带、链条、传送带 [自检，含反向场景]

`arrange.loop_stations(B, nominal_pitch, phase=0.5)` → `(stations, pitch, n)`。B 是闭合折线（2D / 3D 都行），末点不等于首点时自动接上；**节距取 `L / round(L / 名义节距)`**，件数先取整，首尾才能刚好接上。stations 就是 `starts_along` 那套 `(点, 切向, s)`，直接拿去做标架。

```python
L = arrange.arc(B_closed)[-1]
st, pitch, n = arrange.loop_stations(B_closed, 履带节距)      # n = round(L / 名义节距)
for p, t, s in st:                                            # 每块板按站标架摆
    ...
```

- **为什么不能按索引等分点**：折线顶点疏密不均匀（圆弧采样密、直线常常只有一个段），等索引 = 不等弧长，接缝直接错开。自检里那条反向场景就是量这一条。
- 使用须知（不在原语范围内）：① 弧长沿**中性线**取——转弯处外轨被拉长，件的内外侧长度不同，摆的时候按内外差微调，或干脆允许重叠（履带板本来就没贴死）；② 转弯半径太小、件又全刚性会互穿，**先量最小转弯半径再定节距**；③ 链轮处的板不是平贴，得按齿形抬一段，按项目现写。
- **适用范围**：沿一条闭合曲线等距布**刚件**。**反例**是软带（皮带、帆布）——它靠拉伸贴形，不吃等弧长那一套，直接 `sweep` 一条闭合环带即可。
````

## Hunk 9：1 闸门三键表：eval_audit / audit_instances 的命令加守卫

**锚点**：

```text
| `eval_audit` | `blender -b x.blend --python-exit-code 1 --python scripts/eval_audit.py -- COL_A COL_B --out audit.json` | 逐对象判定后人工汇总的 `"pass" / "fail"` |
```

```markdown
| `eval_audit` | `blender -b x.blend --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python scripts/eval_audit.py -- COL_A COL_B --out audit.json` | 逐对象判定后人工汇总的 `"pass" / "fail"` |
```

## Hunk 10：1 闸门三键表：audit_instances 的命令加守卫

**锚点**：

```text
| `audit_instances` | `blender -b x.blend --python-exit-code 1 --python scripts/audit_instances.py -- 载体… --json out.json` | `out.json` 的 `verdict` |
```

```markdown
| `audit_instances` | `blender -b x.blend --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python scripts/audit_instances.py -- 载体… --json out.json` | `out.json` 的 `verdict` |
```

## Hunk 11：1 verify_packed 用法行加守卫

**锚点**：

```text
| `verify_packed.py` (bpy) | 交付打包验真：磁盘图逐张 packed 且尺寸 > 0、外部库 0、像素比 1:1 | `blender -b x.blend --python-exit-code 1 --python verify_packed.py -- --check [--json out.json]` | SKILL §7 检查点 D，`animation-delivery.md` | `--selftest` | [自检] |
```

```markdown
| `verify_packed.py` (bpy) | 交付打包验真：磁盘图逐张 packed 且尺寸 > 0、外部库 0、像素比 1:1 | `blender -b x.blend --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python verify_packed.py -- --check [--json out.json]` | SKILL §7 检查点 D，`animation-delivery.md` | `--selftest` | [自检] |
```

---

## 影响

- 1 一键总测命令加 -B（C1）
- 1 bpy 那行的命令模板加 --python-expr 守卫（C2）
- 1 例外 4 的命令加守卫（C2）
- 1 --swatch 的命令加守卫（C3）
- 1 缓存守卫：按「谁 import 了 skill 模块」判，不按命令在哪个目录跑
- 3 arrange 行补 loop_stations
- 3 「还没抽的原语」删掉闭合链那条，改成指针
- 3 新增「闭合链排件」小节（使用须知）
- 1 闸门三键表：eval_audit / audit_instances 的命令加守卫
- 1 闸门三键表：audit_instances 的命令加守卫
- 1 verify_packed 用法行加守卫
