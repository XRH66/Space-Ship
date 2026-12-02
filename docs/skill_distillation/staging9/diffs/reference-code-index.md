# diff：`references/code-index.md`（SK4-fix + rework1，9 处）

> 定位一律按锚点原文，不按行号；替换块是该位置**改完之后**的完整文本。

---

## Hunk 1：3 怎么跑自检开头：写清命令的工作目录基准

**锚点**：

```text
`SKILL.md` §0 说「用前先跑 selftest」，但调用方式有三种，还分纯 Python / bpy 两条通道。照下表挑一行，别凭印象。
```

```markdown
`SKILL.md` §0 说「用前先跑 selftest」，但调用方式有三种，还分纯 Python / bpy 两条通道。照下表挑一行，别凭印象。

**命令的工作目录**（先读这一条，再抄表里的命令）：

- `references/` 里的命令写成 `scripts/<脚本>`，基准是 **skill 根目录**；
- 脚本 docstring 里的命令写成 `<脚本>`（有的带 `scripts/`），基准是 **`scripts/` 目录**；
- 从**项目目录**调用时不要依赖当前目录，用 skill 的绝对路径：`python -B "$SKILL/scripts/cold_check.py" "$PROJ"`，Blender 侧同理 `--python "$SKILL/scripts/eval_audit.py"`。

- **适用范围**：所有手抄命令的场合（CI、派活单、README）。**反例**：在项目目录里照抄 `python -B scripts/cold_check.py`——那个 `scripts/` 是 skill 的，不是项目的，会直接报找不到文件。
```

## Hunk 2：1 闸门三键表：audit_instances 的 --json 改成 --out（R1）

**锚点**：

```text
| `audit_instances` | `blender -b x.blend --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python scripts/audit_instances.py -- 载体… --json out.json` | `out.json` 的 `verdict` |
```

```markdown
| `audit_instances` | `blender -b x.blend --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python scripts/audit_instances.py -- 载体… --out out.json`（`--json` 现在也能用，是 `--out` 的别名） | `out.json` 的 `verdict` |
```

## Hunk 3：4 verify_packed 用法行补 scripts/ 前缀（R2）

**锚点**：

```text
| `verify_packed.py` (bpy) | 交付打包验真：磁盘图逐张 packed 且尺寸 > 0、外部库 0、像素比 1:1 | `blender -b x.blend --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python verify_packed.py -- --check [--json out.json]` | SKILL §7 检查点 D，`animation-delivery.md` | `--selftest` | [自检] |
```

```markdown
| `verify_packed.py` (bpy) | 交付打包验真：磁盘图逐张 packed 且尺寸 > 0、外部库 0、像素比 1:1 | `blender -b x.blend --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python scripts/verify_packed.py -- --check [--json out.json]` | SKILL §7 检查点 D，`animation-delivery.md` | `--selftest` | [自检] |
```

## Hunk 4：4 「见下面」改成「见上面」（R3）

**锚点**：

```text
- 履带 / 链条的闭合链排件已抽成 `arrange.loop_stations`（见下面的「闭合链排件」节）。`arrange.march` 是沿方向场逐步推进、不按弧长，别拿它排闭环。
```

```markdown
- 履带 / 链条的闭合链排件已抽成 `arrange.loop_stations`（见上面「### 闭合链排件：履带、链条、传送带」一节）。`arrange.march` 是沿方向场逐步推进、不按弧长，别拿它排闭环。
```

## Hunk 5：4 案例篇措辞：不再说「不随 skill 发布」（C2）

**锚点**：

```text
本机项目路径与逐项目录**不进通用篇**：每个案例的参考写法在各自的案例篇末节「项目里的参考写法（不随 skill 发布）」——`case-gauntlet.md`（叠层链、折面板放样、安装件落座、相机拟合）、`case-bracer.md`（只用原语层做薄片排布 / 包边 / 系带）、`case-xiuxian.md`（曲线拟合、方案族、屋面原语回归）。没有这些文件时只看原理文档和原语即可。
```

```markdown
本机项目路径与逐项目录**不进通用篇**：每个案例的参考写法在各自的案例篇末节「项目里的参考写法」——`case-gauntlet.md`（叠层链、折面板放样、安装件落座、相机拟合）、`case-bracer.md`（只用原语层做薄片排布 / 包边 / 系带）、`case-xiuxian.md`（曲线拟合、方案族、屋面原语回归）。

那几节是**案例专用写法**（含该项目的路径与读数），只作参考，不是通用原语；案例篇本身随 skill 一起发布，但里面的项目路径只说明「当时放在哪」，不要照抄到新项目。没有这些文件时只看原理文档和原语即可。
```

## Hunk 6：2 示例脚本表：加项目骨架一行

**锚点**：

```text
| `examples/ref02_refit.py` | **案例脚本**：复现 `case-xiuxian.md` 阶段六那张拟合表（手取 14 点 → 去位姿 → 双拐点）。文件头的常数（`AX` / `GY` / `MMPX` / `XS`）与默认参考图都是那个案例的读数，只作写法参考；**换项目必须全部重量**，不要把这些数字当默认值 | [实测] |
```

```markdown
| `examples/ref02_refit.py` | **案例脚本**：复现 `case-xiuxian.md` 阶段六那张拟合表（手取 14 点 → 去位姿 → 双拐点）。文件头的常数（`AX` / `GY` / `MMPX` / `XS`）与默认参考图都是那个案例的读数，只作写法参考；**换项目必须全部重量**，不要把这些数字当默认值 | [实测] |
| `examples/project_skeleton/` | **项目骨架**：`spec.py`（数值源字段模板，每行注明对应哪个 `gate/*.json`）+ `build.py`（读 spec、建最小件、挂一个枢轴）+ `README.md`（目录怎么放、冷启动命令）。全是示例值，**换项目必须全部重量** | [实测：`cold_check` pass、冷启动 exit 0、删字段 exit 1] |
```

## Hunk 7：4 闭合链排件：补一段 B（履带外形）从哪来（B4）

**锚点**：

```text
- **适用范围**：沿一条闭合曲线等距布**刚件**。**反例**是软带（皮带、帆布）——它靠拉伸贴形，不吃等弧长那一套，直接 `sweep` 一条闭合环带即可。

### 几何原语层（S2 新增，从实战项目抽出，均带 `--selftest` 与项目原版对拍）
```

```markdown
- **适用范围**：沿一条闭合曲线等距布**刚件**。**反例**是软带（皮带、帆布）——它靠拉伸贴形，不吃等弧长那一套，直接 `sweep` 一条闭合环带即可。

**B 从哪来**（履带 / 链条的闭合外形）：B 是**驱动轮、引导轮、支重轮的外包络**——把每个轮的圆按「半径 + 履带板厚的一半」放大，取相邻两圆的外公切线段 + 各自的外侧圆弧，首尾接成一条闭合折线，再按曲率采样（圆弧段密、直线段稀）。

- **这一步算项目几何，按项目现写**：轮心位置、半径、板厚都来自本项目 spec，skill 不替你定。
- 能直接用的原语：`polyline.offset_path`（把轮心的折线按「半径 + 半板厚」外偏，斜接处会自然做出拐点）；圆弧段用 `arrange.resample` 按弧长采样；最后 `arrange.loop_stations(B, 节距)` 排件。
- **适用范围**：轮系驱动的履带、链条。**反例**：皮带 / 同步带这类软带不取外包络，直接按两轮圆心画两条外公切线 + 两段圆弧（它本来就贴形，不需要板厚补偿）。

### 几何原语层（S2 新增，从实战项目抽出，均带 `--selftest` 与项目原版对拍）
```

## Hunk 8：4 命令工作目录：删掉「有的带 scripts/」这句不成立的括号

**锚点**：

```text
- 脚本 docstring 里的命令写成 `<脚本>`（有的带 `scripts/`），基准是 **`scripts/` 目录**；
```

```markdown
- 脚本 docstring 里的命令直接写脚本名 `<脚本>`（docstring 里从不带 `scripts/` 前缀），基准是 **`scripts/` 目录**；
```

## Hunk 9：2 外包络：外公切线 + 圆弧的正确做法（重写）

**锚点**：

```text
**B 从哪来**（履带 / 链条的闭合外形）：B 是**驱动轮、引导轮、支重轮的外包络**——把每个轮的圆按「半径 + 履带板厚的一半」放大，取相邻两圆的外公切线段 + 各自的外侧圆弧，首尾接成一条闭合折线，再按曲率采样（圆弧段密、直线段稀）。

- **这一步算项目几何，按项目现写**：轮心位置、半径、板厚都来自本项目 spec，skill 不替你定。
- 能直接用的原语：`polyline.offset_path`（把轮心的折线按「半径 + 半板厚」外偏，斜接处会自然做出拐点）；圆弧段用 `arrange.resample` 按弧长采样；最后 `arrange.loop_stations(B, 节距)` 排件。
- **适用范围**：轮系驱动的履带、链条。**反例**：皮带 / 同步带这类软带不取外包络，直接按两轮圆心画两条外公切线 + 两段圆弧（它本来就贴形，不需要板厚补偿）。
```

````markdown
**B 从哪来**（履带 / 链条的闭合外形）：B 是**驱动轮、引导轮、支重轮的外包络**。每个轮的圆按「半径 + 履带板厚的一半」放大，**相邻两圆各求一条外公切线**，两个切点之间连直线段；在每个圆上，从上一段的入切点到下一段的出切点**沿外侧**取圆弧。直线段和圆弧首尾相接，就是一条闭合折线 B。

外公切线的二维算法（轮按**绕行顺序**给出，Rᵢ = rᵢ + 板厚/2）：

```python
u = (c2 - c1) / d,          d = |c2 - c1|             # 前提 d > |R1 - R2|，否则一圆被另一圆包住，没有外公切线
b = (R1 - R2) / d,          s = sqrt(1 - b*b)         # b = sin β，s = cos β
n = b*u + s*perp(u)                                  # u·n = sinβ ⇒ (c2+R2*n) - (c1+R1*n) 与 n 垂直
tangents = (c1 + R1*n, c2 + R2*n)                    # n 取 ±perp 两条，选远离轮心多边形中心的那条
```

圆弧按**弧长步长**采样（`Δθ = step / Rᵢ`），直线段不用采样——一根段就是一个端点对。

- **这一步算项目几何，按项目现写**：轮心位置、半径、板厚都来自本项目 spec，skill 不替你定。
- 能直接用的原语只有两个：`arrange.resample(B, step)`（整条 B 拼好之后统一重采样）与 `arrange.loop_stations(B, 节距)`（排件）；切线点与圆弧要按上面的公式自己算。
- **反例**：`polyline.offset_path(轮心折线, t)` **不能**用来生成这条外包络——它只吃**一个**距离 t，各轮半径不同时偏出来的不是包络；内角点走的是**斜接**，得到的是尖角而不是绕轮的圆弧。只有所有轮半径完全相同时它才碰巧等价。
- **适用范围**：轮系驱动的履带、链条（轮半径可以各不相同）。**反例**：皮带 / 同步带这类软带不取外包络——它本来就贴形，直接两根外公切线 + 两段圆弧即可，不需要板厚补偿。
- **读数**（`probes/envelope_probe.py`，四个半径 320 / 260 / 210 / 180 的轮）：每个圆心到 B 的最近距离与 Rᵢ 的最大偏差 **2.0e-13 mm**；B 不自交；同样的轮心折线改用 `offset_path` 偏移时，最近距离偏差最大 **421.5 mm**。
````

---

## 影响

- 3 怎么跑自检开头：写清命令的工作目录基准
- 1 闸门三键表：audit_instances 的 --json 改成 --out（R1）
- 4 verify_packed 用法行补 scripts/ 前缀（R2）
- 4 「见下面」改成「见上面」（R3）
- 4 案例篇措辞：不再说「不随 skill 发布」（C2）
- 2 示例脚本表：加项目骨架一行
- 4 闭合链排件：补一段 B（履带外形）从哪来（B4）
- 4 命令工作目录：删掉「有的带 scripts/」这句不成立的括号
- 2 外包络：外公切线 + 圆弧的正确做法（重写）
