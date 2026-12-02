# 派活单：SK3-fix · 第三次冷读问题修复

> 主控：Claude（2026-12-01）。执行：DeepSeek（沿用 SK2-fix 会话，体例照旧）。
> 冷读报告存档在 `docs/skill_distillation/work/22_SK3_cold_read.md`，先通读。行号以正式目录当前版本为准，**修改一律按锚点原文定位**。
> 正式 skill 只读：`X:\Document\deepseek-harness\skills\blender-reference-modeling\`。只写 `docs/skill_distillation/staging7/`（新建）。`SKILL.md` 不归你改，要改的写进 `for_lead_SKILL_md`。
> 新规则都要写适用范围，再给一个反例；不许写成绝对。

## 1. 自检命令统一加「不写缓存」写法（报告 C1–C3）

规则（来自 `blender-api.md` #30 与 `code-index.md`「怎么跑自检」那段）：
- 纯 Python：`python -B`；
- Blender：在 `--python` 之前加 `--python-expr "import sys; sys.dont_write_bytecode=True"`，同时带 `--python-exit-code 1`。

问题是规则写了，命令没跟上。要做：
- 在 skill 全目录（`SKILL.md` 除外，`SKILL.md` 的写进建议）grep 所有「自检 / 色板」类命令，包括 references 和各脚本的 docstring，逐条补齐。已知的有：
  - `code-index.md:5` 的一键总测缺 `-B`；
  - 例外 4（`rigcheck_selftest.py`）和 `--swatch` 两条 Blender 命令缺守卫；
  - 「怎么跑自检」表里 bpy 那一行的命令模板缺守卫；
  - `materials.md:5-6` 两条命令缺 `scripts/` 前缀和守卫。
- 构建类命令（冷启动构建 `build.py`、审计命令）**不加**守卫：它们跑在项目目录里，写缓存无害。在「怎么跑自检」那段补一句，说明这个区分。
- 交一份全目录命令清单 `_out/commands.txt`：每条命令的位置、类别（自检 / 构建 / 审计）、改没改。
- **实测**：照改完的命令把 `primitives_selftest.py`、`rigcheck_selftest.py` 和任意一个 bpy 自检各跑一遍，跑前跑后对比 skill 副本目录，交「新增文件 0」的读数。

## 2. 重复件上的紧固件怎么分组（报告 B2）

主控裁定：**紧固件组跟着它所在的原型件走。**
- 阵列或实例展开出来的重复件（例如 40 块履带板），它们共用一个原型件节点。原型件上的 4 颗同规格螺栓，算这个原型件下面的**一个** mount 节点。实例展开不新增节点。
- 逐件对照按原型件交一组（模型特写 + 参考局部）。另加一张阵列抽查图：随机挑 3 个实例做特写，看实例展开后紧固件有没有丢、有没有错位。

适用范围：实例与原型的规格、相对位置完全一致。
反例：张紧轮侧那几块螺栓规格不同的特殊板，要单独成一个原型件节点，它的紧固件另算一组。

写进 `levels.md` 紧固件那一条，补上履带板这个例子。若 `gate.py accept` 的字段需要表达「阵列抽查图」，请先看现有字段能不能表达；能表达就只改文档，不能才改 `gate.py`，并补自检正反两例。

## 3. 闭合链原语（报告 B1）

上轮登记成了 [待验证]。主控已实测这套拼法：跑道形闭环上 46 件刚好闭合，首尾间隙等于节距。这次把它做成原语：
- 在 `arrange.py` 新增 `loop_stations(B, nominal_pitch, phase=0.5)`：
  - 输入闭合折线（2D 或 3D 都行；末点不等于首点时自动接上）；
  - 节距取 `L / round(L / nominal_pitch)`；
  - 返回 `(stations, pitch, n)`，其中 stations 是 `[(p, t, s), …]`，直接复用 `starts_along`。
- 自检至少包括：
  - 跑道形闭环件数等于 `round(L / 名义节距)`；
  - 相邻站弦长与首尾站弦长都在节距的 ±2% 以内（容差写明理由）；
  - 3D 闭环（例如倾斜的圆）也能跑通；
  - 首尾已闭合和未闭合两种输入，结果一致；
  - **反向场景**：用「按索引等分点」的错误做法，首尾间隙偏离节距超过 10%，证明这个原语真在防这种错。
- `code-index.md`：
  - 「还没抽的原语」那条改成正式条目，状态 [自检]；
  - 内外轨长度差、最小转弯半径、链轮按齿形抬起这三点保留为使用须知；链轮抬起仍然按项目现写。
- 跑 `primitives_selftest.py` 和 `cold_check.py`，确认没带坏别的。

## 4. 5b 什么时候必做（报告 B3）

主控裁定：参考里有**可读的文字、编号、警示贴或标识**时，5b 必做，因为这些靠几何还原不了。只有纯色和磨损时，5b 才可选。
- 在 `detail-maps.md` 开头写清这条，含适用范围和反例。
  - 反例：标识是浮雕或冲压的凸字，走几何（§4b 的浮雕原语），不算 5b。
- `SKILL.md` 里「5b（可选）」的措辞，写进建议。

## 5. `gate/` 目录放在哪（报告 B5）

`gate.py` 的 docstring 里写了「项目目录下 `gate/` 子目录」，但 references 里没有一句。请在 `levels.md` §1c 开头补上：
- 位置：`<项目目录>/gate/`；
- 由 `gate.py init <项目目录>` 生成，已有文件不覆盖；
- 它是交付证据，要进版本控制。

再给一条 `SKILL.md` 建议句。

## 6. 残留：通用篇里的具体读数（报告 §6，共 10 条）

逐条处理，范围限于报告 §6 那 10 处：`geometry-math.md:62/68/78/95/99`、`levels.md:7/75/77`、`toolchain.md:5/15/85`、`scripts/sweep.py:15/205`、`scripts/audit_instances.py:14`、`scripts/instancing.py:17`、`scripts/roofkit.py:4/7`。
- 具体读数（mm、度、件数、对数、IoU 值、批次号）移进对应的 `case-*.md`。案例篇已有同一读数的，只删通用篇这边。
- 通用篇只留规则，加上「读数见 `case-…`」的指针。
- 领域词（牌楼、护臂作为对象类别）可以留，但不许作为「验证过」的标注出现在标题或表头里。例如 `levels.md:7` 的 `[已验证：一座牌楼…]` 改成 `[已验证：见 case-xiuxian]`。
- `roofkit.py` 是领域包，案例批次号（E1 / B3 / C1 / C2）改成「见 case-xiuxian」。
- 交 `MOVED.md`，体例同 SK2-fix。

## 7. 小项

- **报告 B6（编码）**：`facets.py` 等输出中文的自检，在入口加 `sys.stdout.reconfigure(encoding="utf-8")`，包 try。只改自检入口。
- **报告 B4 不改**：PowerShell 里 `ls` 是 `Get-ChildItem` 的别名，可以用。

## 8. 交付

在 `staging7/` 下交：
- `diffs/`：体例同前，锚点原文加替换后全文；
- `scripts/`：改过的脚本完整副本，以及各自的 `.diff`；
- `_out/`：`commands.txt`、缓存实测读数、`loop_stations` 自检和反向场景读数、`primitives_selftest` / `cold_check` 读数、名词自查；
- `MOVED.md`。

汇报格式：

```json
{"brief":"SK3-fix","fixed":["1","2","3","4","5","6","7"],
 "commands_fixed":N,"pycache_after_run":0,
 "loop_stations":{"selftest":"N/N","negative":"index-split seam off by X%"},
 "gate_py_changed":false,"ref_diffs":["..."],"scripts_changed":["..."],
 "moved":N,"noun_grep_hits":0,"for_lead_SKILL_md":[{"anchor":"...","suggest":"..."}]}
```

交付后停下，等主控验收。
