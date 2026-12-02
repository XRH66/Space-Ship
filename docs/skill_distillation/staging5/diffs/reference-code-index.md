# diff：`references/code-index.md`（SK2-fix，5 处）

> 定位一律按锚点原文，不按行号；替换块是该位置**改完之后**的完整文本，原样替换即可。
> 表格只改行，不往表格中间插段落；新规则的「适用范围 / 反例」跟在该条同一段里。

---

## Hunk 1：1.3 开头新增「怎么跑自检」小表

**锚点**：

```text
一键测几何原语层：`python scripts/primitives_selftest.py`。
```

```markdown
一键测几何原语层：`python scripts/primitives_selftest.py`。

## 怎么跑自检

`SKILL.md` §0 说「用前先跑 selftest」，但调用方式有三种，还分纯 Python / bpy 两条通道。照下表挑一行，别凭印象。

| 类型 | 命令 | 归这一类的脚本 |
|---|---|---|
| 纯 Python，收 `--selftest` | `python -B scripts/<脚本> --selftest` | `formkit.py`、`refcalib.py`、`scanstruct.py`、`silhouette_iou.py`、`texture_gate.py`、`detail_tex.py`、`detail_decal.py`、`detailgen.py`、`decalsafe.py`、`poly2d.py`、`polyline.py`、`meshbuild.py`、`prims.py`、`sectionkit.py` |
| 纯 Python，`selftest` / `--selftest` **两种都收** | `python -B scripts/<脚本> --selftest` | `support.py`、`sweep.py`、`arrange.py`、`instancing.py`、`parts.py`、`bodies.py`、`camkit.py`、`multiview.py`、`profilefit.py`、`preview.py`、`variants.py`、`roofkit.py`；`gate.py` 也是两种都收 |
| bpy，参数放 `--` 之后 | `blender -b --factory-startup --python-exit-code 1 --python scripts/<脚本> -- --selftest` | `eval_audit.py`、`verify_packed.py`、`anchor_export.py`、`rigcheck.py`、`layered_material.py`、`rigkit.py`、`decalbake.py`、`maskrender.py`、`boolops.py`、`build_bpy.py`、`meshquery.py` |
| 例外 | 见下面三条 | — |

- **例外 1 `ref_trace.py`**：子命令式，`python -B scripts/ref_trace.py selftest`；`--selftest` 也能用（同一个入口的别名）。
- **例外 2 `primitives_selftest.py`**：它是几何原语层的一键总测，**直接运行**——`python -B scripts/primitives_selftest.py`（加 `--quick` 跳过 profilefit）；不要给它加 `--selftest`。
- **例外 3 `facets.py`**：不带参数直接跑就是自检（`python -B scripts/facets.py`）；它那几个同门兄弟（`support` / `sweep` / `arrange` …）要带参数。
- **`layered_material.py` 的 `--swatch`**：色板自检是另一条命令 `blender -b --factory-startup --python scripts/layered_material.py -- --swatch out.png`，和 `--selftest` 不是一回事。

**没有自检的 4 个**（`SKILL.md` §0 的「用前先跑 selftest」对它们不适用，别以为漏跑了）：

| 脚本 | 为什么没有 |
|---|---|
| `cold_check.py` | 它本身就是检查器（静态检查别人的构建脚本），自己不需要自检；用法见它那一行 |
| `polys_bpy.py` | 要有真实 bpy 场景 + 项目的多边形汤才有意义，合成用例覆盖不到它对接口的假设 |
| `shot_rig.py` | 要真实场景与灯光，出图对不对只能用同机位对比判，没有可断言的期望值 |
| `audit_instances.py` | 要真实 `.blend` 与载体对象；合成一个两物互穿的场景只能证明它「会报」，证明不了判据对不对 |

**别在 skill 目录里留 `__pycache__`**：import 兄弟模块会在 `scripts/` 下写 `.pyc`，攒下来会跟着 skill 一起发布。跑自检时用 `python -B`，或在环境里设 `PYTHONDONTWRITEBYTECODE=1`；Blender 侧同理：`PYTHONDONTWRITEBYTECODE=1 blender -b ...`。
```

## Hunk 2：1.6 cold_check 行补用法与检查项

**锚点**：

```text
| `cold_check.py` | 冷启动前静态检查 | CLI | SKILL §6 | — | [已验证] |
```

```markdown
| `cold_check.py` | 冷启动前静态检查：语法（compile）、未定义名字（有 pyflakes 用 pyflakes，没有则 AST 粗查）、同模块重复定义的顶层函数；**不能替代冷启动构建** | `python cold_check.py <构建目录或文件> [...]`（普通 Python，不进 Blender） | SKILL §6 | —（本身就是检查器，见「怎么跑自检」） | [已验证] |
```

## Hunk 3：1.2 闸门三键的命令模板加 flag

**锚点**：

```text
| `eval_audit` | `blender -b x.blend --python scripts/eval_audit.py -- COL_A COL_B --out audit.json` | 逐对象判定后人工汇总的 `"pass" / "fail"` |
| `audit_objects` | 在 Blender 会话里 `r = eval_audit.audit_objects([...])`，读 `r["verdict"]` | `r["verdict"]`（`"pass" / "fail"`） |
| `audit_instances` | `blender -b x.blend --python scripts/audit_instances.py -- 载体… --json out.json` | `out.json` 的 `verdict` |
```

```markdown
| `eval_audit` | `blender -b x.blend --python-exit-code 1 --python scripts/eval_audit.py -- COL_A COL_B --out audit.json` | 逐对象判定后人工汇总的 `"pass" / "fail"` |
| `audit_objects` | 在 Blender 会话里 `r = eval_audit.audit_objects([...])`，读 `r["verdict"]` | `r["verdict"]`（`"pass" / "fail"`） |
| `audit_instances` | `blender -b x.blend --python-exit-code 1 --python scripts/audit_instances.py -- 载体… --json out.json` | `out.json` 的 `verdict` |
```

## Hunk 4：6 示例脚本：ref02_refit 标成案例脚本

**锚点**：`## 领域包`

```markdown
## 示例脚本

| 脚本 | 做什么 | 状态 |
|---|---|---|
| `examples/ref02_refit.py` | **案例脚本**：复现 `case-xiuxian.md` 阶段六那张拟合表（手取 14 点 → 去位姿 → 双拐点）。文件头的常数（`AX` / `GY` / `MMPX` / `XS`）与默认参考图都是那个案例的读数，只作写法参考；**换项目必须全部重量**，不要把这些数字当默认值 | [实测] |

## 领域包
```

## Hunk 5：5 登记「沿闭合路径等弧长排件」原语

**锚点**：

```text
- 剪影项进多视图联合拟合（现在 `multiview` 只用特征点；剪影微调的参考写法见 `case-gauntlet.md`）。
```

```markdown
- 剪影项进多视图联合拟合（现在 `multiview` 只用特征点；剪影微调的参考写法见 `case-gauntlet.md`）。
- **沿闭合路径等弧长排件，且转弯处两端姿态要匹配**（履带、链条、传送带）[待验证]：没有现成原语，用现有两层拼——`sweep` 的闭合路径（`Network` + `join` 收口）给标架，`arrange.march` 按弧长推进给站位，件按站标架摆。拼的时候四个坑：① 闭合环的**首尾接缝**必须按弧长对齐，不能按索引对齐，否则最后一件与第一件错开半件；② 弧长在转弯处被外轨拉长，件的**外轨 / 内轨长度不同**，等弧长要沿中性线取，摆的时候按内外差做微调（或允许重叠，履带板本来就没贴死）；③ 转弯处相邻两件的**两端切向都不一致**，全刚性的板在半径太小时会互穿，先量最小转弯半径再定节距；④ 链轮处的板不是平贴，得按齿形抬一段——这一条不在原语范围内，按项目现写。适用范围：沿一条闭合曲线等距布刚件；反例是软带（皮带、帆布）——它靠拉伸贴形，不吃等弧长那一套，直接 `sweep` 一条闭合环带即可。
```

---

## 影响

- 1.3 开头新增「怎么跑自检」小表
- 1.6 cold_check 行补用法与检查项
- 1.2 闸门三键的命令模板加 flag
- 6 示例脚本：ref02_refit 标成案例脚本
- 5 登记「沿闭合路径等弧长排件」原语
