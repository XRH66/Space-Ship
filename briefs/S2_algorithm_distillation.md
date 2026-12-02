# 派活单：S2 · 算法沉淀——把本项目验证过的算法抽进 skill

> 主控：Claude（2026-11-30）。执行：DeepSeek。
> 背景：S1 只把**方法和规则**合并进了正式 skill，**算法没进去**。这次是第二步，有三块：
> 1. `fitting.md`、`math-form.md` 一字未改，本项目的拟合教训只进了 `SKILL.md` §3 的两句话；
> 2. 约 1000 行经过验证的几何、审计、贴图、装配原语还留在项目里，skill 的 `scripts/` 一个都没收；
> 3. 用户纠偏的「形态」没有被总结出来。
> 本单分两段：**第一段（S2-A）清点后必须停下汇报**，等主控回复「继续 S2-B」才能开始第二段。

## 0. 硬约束

1. **不碰正式 skill**：`C:\Users\13179\.claude\skills\`、`C:\Users\13179\.dsh\skills\` 只能读，不能写。合并由主控做。
2. **写作用域**：只有 `docs/skill_distillation/staging2/`（你新建）。其它文件一律只读。项目源码只读，不准为了好抽取去改它。
3. 不碰活 GUI，不渲染，不打开封版 `.blend`。Blender 自测一律用无头空场景：`X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup --python <脚本>`，**不保存**。
4. **行为不许变**：抽出来的算法必须和项目原版在同一输入上给出相同结果（见 §2.3「对拍」）。改名、改接口可以，改算法不行。原版有已知 bug 的，先对拍保留原行为，再单独提修复，并写明差异。
5. **不设行数上限，但不许删功能**：单个脚本超过约 400 行就拆文件。任何原版功能被拿掉，都要写进删减清单，并写明理由。
6. 通用篇零项目名词（规则同 S1，grep 清单见 §3）。项目的具体数值放进 `case-spaceship.md` 的 diff，不进通用脚本的默认值。
7. 每条结论都要带来源，格式是「文件:行号」或「D 编号」。找不到来源的标「待核」。

## 1. 第一段（S2-A）：清点与方案（做完停下）

### 1.1 读这些

- **项目算法源**：
  - `modules/ship_kit.py`（1048 行）
  - `tools/analyze_ship_structure.py`
  - `tools/review_plan_overlay.py`
  - `tools/measure_assemblies.py`
  - `tools/export_detail_anchors.py`
  - `tools/gen_tex_top_fwd.py`（代表 5 个 `gen_tex_*`）
  - `tools/rig_ship.py`
  - `tools/portflip_lib.py`
- **拟合相关记录**：
  - `WorkLogs/WorkLog202611271815…`、`…1835…`、`…1940…`
  - `DECISIONS.md` 的 D004、D006、D011、D012、D017、D040
  - `docs/skill_distillation/work/11_rework_ledger.md` 的 R01、R06、R17–R20、R46
- **现有 skill**（只读，用来查重）：
  - `scripts/` 全部，重点是 `parts.py`、`facets.py`、`sweep.py`、`support.py`、`bodies.py`、`formkit.py`、`profilefit.py`、`camkit.py`、`audit_instances.py`、`eval_audit.py`
  - `references/fitting.md`、`math-form.md`、`geometry-math.md`、`collab.md`、`code-index.md`
- **用户纠偏证据**：`11_rework_ledger.md` 中「发现者」列含用户的全部条目（约 22 条）。

### 1.2 交付 `staging2/00_inventory.md`

**A. 算法候选表**，一行一个函数或一组函数：

| 列 | 内容 |
|---|---|
| ID | 自编 |
| 源 | 文件:行号，以及函数名 |
| 做什么 | 一句话 |
| 当时解决了什么问题 | D 编号或 R 编号 |
| 是否领域无关 | 是 / 否 / 拆开后是 |
| 与现有 skill 重复 | 写出 `脚本:函数`；没有就写「无」 |
| 建议去向 | 新脚本名，或并入哪个现有脚本 |
| 依赖 | 纯 Python / numpy / bpy |
| 对拍方案 | 用什么合成输入、比什么 |

至少逐个过一遍下面这些，每个都要给出结论，「不收」也要写理由：
- **ship_kit**：`ear_clip`、`offset_path`、`clip_half_2d`、`clip_z`、`clip_path_z`、`SB`、`prism_*`、`plate_holes_x`、`SectionXZ`、`chamfer_plane`、`polytope_from_planes`、`clip_to_poly_*`、`build_bvh`、`bvh_overlap_pairs`、`raycast_frame`、`audit_objects`、`gen_*` 细节生成器；
- **analyze_ship_structure**：轮廓与斜坡实测；
- **review_plan_overlay**：把方案画回参考图；
- **measure_assemblies**：总成框实测与 IoU；
- **export_detail_anchors + gen_tex_***：锚点导出、SDF 浮雕与倒角生成核心；
- **rig_ship**：连通岛拆分、枢轴分组、镜像原点；
- **portflip_lib**：文字框门禁、共享中心解析、框内翻转、旋转烘焙。

**B. 拟合教训提炼**：把本项目拟合怎么做、怎么错、怎么改，整理成准备写进 `fitting.md`、`math-form.md` 的条目清单。每条写出来源，以及它会落在哪一节。至少覆盖：
1. 尺寸锚点链：声明、换算基准、改锚点后整链重推；
2. 按构件边界先切开包络，再在单件单面内拟合；
3. 窗口 / 钳位 / 滤波的命中率报告与作废规则；
4. 结构实测方法（颜色阈值、边界扫描、斜坡角）与「目测只给初值」；
5. 单视图定不了的量写成「先验 + 重校条件」；
6. 方案画回参考图、逐条否决的评审法。

**C. 用户纠偏形态表**：把用户发现的那些条目按**纠偏形态**归类。例如：
- 画红线 / 圈图；
- 高倍放大截图；
- 手绘草图；
- 一句直觉词（如「像积木」「灰蘑菇」）；
- 指出「规则用过头了」。

每类写三件事：
- 典型条目（R 编号）；
- 当时的翻译方式：从用户的话到可执行约束；
- 翻译时最容易犯的错，例如把局部纠偏写成无条件规则。

**E. 「用途驱动」落实检查**：主控已在正式 skill 里新增总原则 7「用途驱动」，同时改了拆件依据、八问①（`levels.md`）、§4c 细节、§5 旧化，来源写在 `case-spaceship.md` §11b。请逐篇检查以下 reference，找出哪些地方仍然只按形状或外观决定分件、细节、材质，没有从用途推导：
- `scale-up.md`
- `detail-maps.md`
- `materials.md`
- `geometry-math.md`（§7 面上安装件）
- `gn-patterns.md`

列出「文件:行号 / 现状 / 建议补一句什么」，在 S2-B 里交成 diff。抽出来的细节生成器（`gen_*`）的接口也要能接收「用途」参数，或者在文档里写明它对应什么用途。

**D. 风险**：哪些算法依赖本项目的坐标约定（+X 半边、-Y 船头等），抽出后需要参数化。

### S2-A 交付汇报（停在这里）

```json
{"brief":"S2-A","candidates":N,"accept":N,"merge_into_existing":N,"reject":N,
 "new_scripts":["..."],"fitting_items":N,"correction_forms":N,"risks":["..."],"questions_for_lead":["..."]}
```

## 2. 第二段（S2-B）：实现（等主控回复「继续 S2-B」后才开始；主控会裁定收哪些）

1. **`staging2/scripts/`**：按主控裁定的清单写通用脚本。
   - 领域无关命名；
   - 纯几何核心与 bpy 适配层分开，纯核心不 import bpy；
   - 坐标约定参数化；
   - 每个脚本都带 `--selftest`，用合成数据，标 [自检]。
2. **对拍**：`staging2/parity/` 下每个脚本配一个对拍测试。在合成输入上同时调用项目原版函数（只读 import）和新脚本，比较输出：几何比顶点和面，数值比误差，图像比逐像素。结果写入 `staging2/parity/report.json`。对拍不过不准交付。
3. **reference 的 diff**，格式同 S1，写明锚点和新增内容，不整篇重写：
   - `fitting.md`、`math-form.md`：写入 B 部分的拟合教训；
   - `geometry-math.md`：只在新脚本需要原理说明时补；
   - `collab.md`：新增一节「用户纠偏的形态与翻译」，内容来自 C 部分，节内留一个小节「用户补充」，由主控填写；
   - `code-index.md`：登记新脚本；
   - `case-spaceship.md`：写入项目专有数值，以及原函数到新脚本的对照表。
4. **删减清单** `staging2/REMOVED.md`：原版里没抽进来的功能，每条写明去向或理由。

### S2-B 交付汇报

```json
{"brief":"S2-B","scripts":["..."],"selftest":{"<script>":"pass|fail"},"parity":{"<script>":"pass|fail"},
 "ref_diffs":["..."],"removed_rows":N,"project_noun_grep_hits":0,"open":["..."]}
```

再附一句：哪个算法抽得最没把握，原因是什么。

## 3. 项目名词自查清单

除 `case-spaceship.md` 的 diff 外，以下名词命中数必须为 0：
- `老大`、`D0`、`MID08`、`SPD_`、`FWD_`、`ENG_`、`POD_`、`TRS_`、`A1.A`、`土星`、`Saturn`、`反重力`、`Antigravity`、`DeepSeek`、`X:\`、`PID`、`整船`、`舰`；
- 本项目的任何具体坐标常数。
