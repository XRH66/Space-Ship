```json
{"brief":"SK3","files_opened":10,"lines_read":1319,"steps":13,"selftests_run":10,"selftests_failed":0,"skill_dir_written":1,"stop_points":["§0 开工前对齐：清点工具、定执行通道、问清会不会动（SKILL.md:59-70）","检查点 A：构件树 + 八问 + 逐件放大图 + 粗模对比 + 锚点声明 + 歧义清单（SKILL.md:93-102）","检查点 B：同机位三联图 + IoU + 逐件对照 + 差异清单（SKILL.md:163-170）","检查点 C：材质并排 + 三尺度带 + 可动件旋转零漂移（SKILL.md:186-195）","检查点 D：打包验真 + 隔离重开 + 可复现声明（SKILL.md:212-220）","D 之后：E2 灯光环境 / E3 动画成片做不做（SKILL.md:37,280）"],"blockers":6,"contradictions":3,"broken_refs":0,"project_leaks":10}
```

## 先说一句方法学前提（影响本次测试有效性）

我不是严格零背景：会话启动时宿主**自动注入**了两份 `AGENTS.md`——全局那份，以及 `X:\General-Project\Space-Ship\AGENTS.md`。后者里已经有本机 Blender 路径、`-b --factory-startup --python` 的跑法、Cycles 开 GPU 的写法。我没有主动打开任何 `X:\General-Project\` 下的文件，但那些内容已经在上下文里了。所以下文凡是"命令怎么写"的判断，我都回查了 skill 里的出处，没有靠 AGENTS.md 的记忆；但"读起来顺不顺"这一项，多少被污染了。

另外：`X:\General-Project\Space-Ship` 是当前工作目录，而 skill 的案例篇里正好有 `case-spaceship.md`。这不算我主动读，但也不叫零背景。

---

## 1. 读取日志

| # | 打开的东西 | 行数 | 当时为什么要读 |
|---|---|---|---|
| 1 | `SKILL.md`（经 `skill` 工具注入正文） | 276 | 平时加载 skill 就是这一下。注入的是去掉 frontmatter 的正文（文件 281 行 − 5 行头） |
| 2 | （源码目录 `glob`，69 个文件） | — | 清点结构，不读内容 |
| 3 | `references/code-index.md` | 152 | SKILL.md:61 让我去"`gate.py ...` 另见 `code-index.md`『怎么跑自检』表"——脚本清单和自检命令只能这里拿 |
| 4 | `references/toolchain.md` | 186 | SKILL.md:61 指向它（import skill 脚本、无头通道、`--python-exit-code`） |
| 5 | `references/animated-assets.md` | 65 | SKILL.md:35 只有一句"层级按谁带着它动定"，要函数名和判据必须跳进来 |
| 6 | `references/detail-maps.md` | 76 | 任务里"两侧文字不一样"，SKILL.md:196 只说"镜像处理见 detail-maps.md" |
| 7 | `references/levels.md` | 180 | 八问与闸门字段表（§1c）、L3 排布原语清单（§4），SKILL 只给了一行摘要 |
| 8 | `references/materials.md` | 103 | 先 `grep` 到它有"黄色涂装钢"标题，直接读它回答"材质从哪起步" |
| 9 | `references/blender-api.md` | 74 | 核实 `#29`（CI 退出码）与 `#30`（`__pycache__`），这两条决定"失败能不能被 CI 判出来" |
| 10 | `scripts/layered_material.py`（分段） | 150 | 确认 `build()` 的 `**overrides` 怎么合、`paint=` 收什么值（120-164 / 630-691 / 88-107 / 692-701 / 108-120） |
| 11 | `references/geometry-math.md` §7–§8（91-127） | 37 | 紧固件、回转件、安装件落座的做法与函数名 |
| 12 | `SKILL.md` 1-8 与 272-281（二次打开） | 20 | 只为了拿准行号：确认 frontmatter 占 1-4 行、文档索引在 276-281 |

另有一批**只 grep、不进正文**的扫描（不计入行数）：9 个 md 的标题树、115 个 `.md`/`.py` 引用 token、20 个被引用的函数名、若干关键词（履带、回转、金属预设）。

合计：**10 个文件 / 11 次打开 / 1319 行**。没读：`fitting.md`、`math-form.md`、`collab.md`、`scale-up.md`、`gn-patterns.md`、`pitfalls.md`、`research.md`、`lighting-env.md`、`animation-delivery.md` 的正文，以及 4 个案例篇。

---

## 2. 我理解的结构

**入口**：`SKILL.md`（281 行）。读完这一份能拿到：七条总原则 → 流程框图 → 每步"产出 / 闸门 / 参考节号"表 → A/B/C/D 检查点与停点规则 → §0–§8 的正文（每步一段短文）→ §10 回退信号表 → §11 六条纪律（X1–X6）→ 文档索引 → 代码索引。它是一张**路由表 + 判据骨架**，不是操作手册。

**`references/`（21 篇）**，实际分四组，但目录里是平铺的：

- 方法/判据：`levels.md`（构件树、八问、闸门字段、L0–L4）、`fitting.md`（相机与族参数拟合、IoU 口径、锚点链）、`math-form.md`（曲线与方案族）、`geometry-math.md`（现有几何原理：支承、折面、放样、倒角、叠层、干涉、安装件、小件）、`gn-patterns.md`、`pitfalls.md`、`research.md`、`blender-api.md`（30 条 API 实测）。
- 生产阶段：`scale-up.md`（4a/4b/4c 的细化）、`materials.md`、`detail-maps.md`（5b）、`animated-assets.md`（E1）。
- 交付与协作：`animation-delivery.md`（E3 + D）、`collab.md`、`toolchain.md`、`lighting-env.md`（E2）。
- 索引与案例：`code-index.md`（47 个脚本的函数照抄表 + 自检命令表）、`case-xiuxian/bracer/gauntlet/spaceship.md`。

**`scripts/`（47 个 .py）**，`code-index.md` 自己分四层：方法层（`gate`/`ref_trace`/`formkit`/`multiview`/`silhouette_iou`/`preview`/`eval_audit`/`cold_check`/`verify_packed`/`layered_material`…）、几何原语层（`support`/`facets`/`sweep`/`arrange`/`instancing`/`parts`/`bodies` + `primitives_selftest`）、S2 抽取层（`poly2d`/`prims`/`sectionkit`/`detailgen`/`rigkit`/`rigcheck`/`decalsafe`/`decalbake`/`maskrender`…）、领域包（`roofkit`）+ 一个 `examples/ref02_refit.py`。

**只看 `SKILL.md` 就知道的**：步骤顺序与每步产出、五个停点、闸门脚本叫什么、L0–L4 的分级含义、回退表（症状→回哪一步）、证据三件套、以及"最终要交什么"。

**非跳 reference 不可的**：

- 每个节点到底要填哪些字段、八问的每一问写什么（`levels.md` §1/§1c）；
- 可动件的三种层级情形和具体函数（`animated-assets.md` §1）——SKILL.md:35 只有一行概述，函数名、判据、反例全在那边；
- IoU 及格线 0.8 / 0.9 的来由（`fitting.md` §0）——SKILL 只说"按 `fitting.md` §0 的口径"；
- 材质从哪个函数起步、颜色怎么传（`materials.md` §配方要点）——SKILL.md:188 只给了文件名；
- 单侧文字怎么不反（`detail-maps.md` §3）；
- `build.py` 怎么 import skill 脚本、无头命令怎么写全（`toolchain.md` 52-64、157）；
- 每个脚本的调用方式（`code-index.md` §怎么跑自检）——**四种跑法 + 四个例外**，不查表必踩。

---

## 3. 流程预演（假设任务）

### 0. 开工前（读 `SKILL.md:59-70` + `toolchain.md` 连接通道节）

清点插件（列目录、`addon_utils.modules()`）、清点 `scripts/`、实测环境、**定通道**（无头副本 vs 主 GUI 租约）、**问清会不会动**——本任务已答"会动"，所以进材质前必须先完成装配、材质坐标从第一天就按物体空间定。

**停**：确认通道（无头为主 / 要不要动用户 GUI）、确认四个动作的活动范围（动臂/斗杆/铲斗的角度区间、门开合角、回转角）——这些是 `animated-assets.md` §0 要求的表，用户不给就自己定并声明。

### 1. 识别（`levels.md` §0–§1 + `ref_trace.py crop`）

四张图 → 参考清点表（每张写权威维度）、五类分类、视图表（正/侧/俯 = primary，3/4 照片 = aux）。拆件：`root / 下车(履带架) / 履带板组 / 回转支承 / 上车 / 机棚 / 配重 / 驾驶室 / 门 / 动臂 / 斗杆 / 铲斗 / 液压缸 / 标牌`。每个叶节点切一张局部放大图：`python -B scripts/ref_trace.py crop`。写 `gate/ident.json`（模板：`python scripts/gate.py init <项目目录>`，`levels.md:73`）。

**停**：检查点 A（SKILL.md:93-102）——树 + 八问结论 + 放大图 + 粗模对比 + **锚点声明**（`fitting.md` §0b：锚点是什么、怎么测、误差预算）。歧义清单在这里问用户（例如"履带是几段直线+几段圆弧""配重块是整体还是分块"）。

### 2. 定级（`SKILL.md:104`）

履带板、螺栓、配重块 = L3（规则阵列）；动臂/斗杆/铲斗壳体 = L2–L3；液压缸 = L3；贴字 = 5b 的贴花层。

### 3. 拟合（`fitting.md` + `refcalib` / `silhouette_iou`）

三视图接近正交 → 每屏轴一条带符号仿射通道（`refcalib.Channel/View`）。形参（履带接地长、轨距、臂厚、斗容轮廓、各铰点位置）逐个写"值 + 来源 + 误差 + 回代图"进 `gate/measure.json`。**铰点位置是最吃紧的量**：它同时受三视图约束，`multiview.joint_fit` 能出逐参数 1σ（"这组视图定得了它吗"）。

### 4. 4a 标杆件（`scale-up.md` §1）

选**动臂**（接口最多：根部铰、斗杆铰、两个缸铰、管夹）。到材质级为止；顺带产出三样：截面派生模板、派活单范式、冻结清单（铰点坐标、枢轴名、材质槽）。

### 5. E1 可动装配（`animated-assets.md` §1）——本任务的重点

层级（**按"谁带着它动"定**，`animated-assets.md:17-18`）：

```
ROOT
└─ PIV_SWING            # 上车回转，绕 Z
   ├─ PIV_BOOM          # 动臂根部铰
   │  └─ PIV_STICK      # 斗杆铰
   │     └─ PIV_BUCKET  # 铲斗铰
   ├─ PIV_DOOR          # 驾驶室门
   ├─ 机棚 / 配重 / 驾驶室壳体
   └─ 液压缸（父级按"缸筒跟着谁、活塞杆顶着谁"拆两段挂）
```

- 动臂→斗杆→铲斗是**载荷链**，`rigkit.add_pivot(name, location, axis, parent=...)` 逐级父化（签名见 `rigkit.py:146`），父枢轴转动时整条子链刚性跟随。
- **门挂 `PIV_SWING` 下，不挂根、也不挂机棚**。理由写在 `animated-assets.md:20`：门与机棚之间没有载荷关系，但门会随上车回转——挂根车一转门就留在原地，挂机棚则是把运动链当载荷链串。
- **上车回转枢轴挂根**：总成不动，才挂根（同 §1 第③条）。
- **机棚、配重、驾驶室壳体的材质用物体空间**。判据是**父链上有没有枢轴**（`materials.md:26`、`animated-assets.md:27`），不是"这件自己动没动"。机棚自己不转但父链上有 `PIV_SWING`，所以必须物体空间；改写用 `rigkit.lock_materials_to_object_space(materials)`（`rigkit.py:261`）。
- **证明建对了**：`rigcheck.pivot_report(root, test_angle, expect=..., allow_world_materials=...)`（`rigcheck.py:78`）出每个枢轴的 JSON：层级路径、`location_error`、后代**求值几何**在枢轴局部坐标不变、非后代世界坐标零位移、`world` 材质名单（有则说明该改物体空间）；再用 `rigcheck.sweep_interference(pivot, lo_deg, hi_deg, steps, allow, refine)`（`rigcheck.py:198`）查行程干涉。证据随检查点 D 交。
- **一个容易漏的验收点**：只转回转枢轴（竖轴）看不出材质坐标错——按世界 z 的"朝上褪色"绕 Z 转不变。必须**再转一个会俯仰的枢轴**（动臂/斗杆）并盯住回转件上的噪声纹理（`materials.md:28` 明确写了这一条）。

### 6. 履带板：沿闭合履带等距排 + 首尾接（`code-index.md:152`）

那里写着：**没有现成原语**，标 [待验证]，用两层拼：

```python
L = 闭合折线总长                       # 先把首点接到末尾，闭合
pitch = L / round(L / 名义节距)         # 整数件才能刚好闭合
st = arrange.starts_along(B_closed, pitch, phase)   # 站位 / 切向 / 弧长 s
# 每块板：按站标架摆（父级 = 履带架；每板是独立件，便于后面出 GLB/干涉）
```

- 弧长**沿中性线**取，不沿外轨：转弯处外轨被拉长，内外侧板长不同（履带板本来就没贴死，允许微重叠）。
- 转弯半径要先量：全刚性板半径太小会互穿。
- 链轮处的板**按齿形抬一段**——原文说"不在原语范围内，按项目现写"。
- 只有要把**履带内侧导轨带本身**扫成一圈实体时才用 `sweep.join(legs, closed=True)`（`sweep.py:63`）；否则板是逐件。
- 首尾接：靠 `pitch = L/round(L/名义节距)` 保证整数块，**不许按索引对齐**，否则最后一块和第一块错开半块。

### 7. 螺栓节点（`levels.md:53` + `geometry-math.md` §7–§8）

- 紧固件**按组建节点**，不是一个螺栓一个节点：一圈法兰螺栓、一排铆钉各算**一个 mount 节点**，组内规格一致；`gate.py accept` 按 mount 节点数算逐件对照，整组只欠一张。
- 建法：`parts.rivet(o, ez, ex, r, h, sink, seg=16, tag="rivet")`（`parts.py:101`），六角头用 `detailgen.hex_head`，螺栓环用 `detailgen.ring_bolt`；落座抬到"占地范围内实测最高点 + 0.1–0.3 mm 间隙"（`geometry-math.md:97`，共面贴合会被审计报相交）。
- 配重块螺栓：沿配重块边缘一圈 → 一个 mount 节点，实例展开。
- **履带板螺栓**是本任务最容易卡的地方，见 §5 卡点 B2。

### 8. 4b 对照 + 检查点 B（`SKILL.md:163`）

逐件特写 vs 参考局部（结论以"像 / 不像 / 缺失"开头）、同机位 RGB+alpha 三联图、`silhouette_iou.compare` 出 IoU 与 `worst_cols`。IoU 及格线**看结果之前定**并写理由（照片/手绘 0.8，正交图 0.9，`fitting.md` §0）。

### 9. 4c 铺开（`scale-up.md` §3）

接口冻结（铰点、枢轴名、让位量写成键）、每批 4–6 件、每批合龙 + 审计 + 送显。

### 10. 材质 + 检查点 C（`materials.md`）

黄色涂装钢**从这里起步**（`materials.md:76-81` 原文示例）：

```python
import layered_material as LM
LM.build("metal_painted", "M_BodyPaint",
         paint=LM._s2l((0.85, 0.62, 0.10)))    # 线性 RGB；sRGB 先过 _s2l
```

- `build(kind, name, axis="X", k=1.0, **overrides)`（`layered_material.py:692`）把 overrides 合进预设（`:694`），所以只换 `paint=`，**不动 `PRESETS`、不改 `METAL_DECL`、`--selftest` 照样过**；要改预设本体时才同步 `METAL_DECL`。
- 颜色一律**线性** RGB；`paint` 默认是 (0.34,0.36,0.38) 的灰（`layered_material.py:116`），示例那个黄明确标注"不是哪个品牌的工程机械黄"。
- 金属三预设仍是 [待验证]（只过合成自检），所以检查点 C 必须实拍并排看。
- 三个尺度带（小物体按构件尺寸等比换算，`materials.md:34`）：大 = 分件色差与整片磨旧，中 = 棱边磨亮带 / 划痕簇 / 油污，小 = 拉丝与微凹坑。判据是特写里能数出来。

### 11. 5b 贴花：两侧文字不一样

两条合法做法（`detail-maps.md:52-56`）：
1. **不参与镜像**：把两侧字做成独立对象/独立贴花，按位置放；
2. **镜像后只翻内容块**：只翻文字层，不动浮雕与分缝位置。

门禁：`decalsafe.gate_box / gate_image / resolve_centers / apply_flips / verify_texture`（`decalsafe.py`），几何侧 `decalbake.bake_mirror_rotation` 把 MIRROR 烘成绕轴 180° 的真拷贝。判据：**两侧各出 1 张 1:1 近距离图，都可读、无反字、遮罩没归零**——只在一侧通过，5b 不算过。

### 12. 6 验收（`SKILL.md:204-211`）

`eval_audit.audit_objects(objs)` 审**求值后**几何；`audit_instances.py` 审件间与实例（带穿透深度判据，白名单写"谁嵌谁、多少、为什么"）；`shot_rig.render_shots` 出总览 + 每类构件特写 + 接口特写。回执先读 `degraded`/`skipped`，不等于通过。

### 13. 7 交付 + 检查点 D（`SKILL.md:212`）

`scripts/verify_packed.py -- --check`（打包、外部库 0、像素比 1:1）、新进程 `--factory-startup` 打开验对象/网格/贴图/库/动画通道数、小图渲一张 0 报错、声明逐项绑"可重跑命令 + 计数/哈希"。源码重建失败 = 交付未完成。

### 14. `build.py` 与 CI

```python
# toolchain.md:52-64 的原样做法
import os, sys
SKILL_SCRIPTS = os.environ["SKILL_SCRIPTS"]      # 由调用方给，不写死
sys.path.insert(0, SKILL_SCRIPTS)                # 插 0 位，避免被项目同名模块遮住
import rigkit, rigcheck, polys_bpy, eval_audit, layered_material
```

```bash
# 静态检查（纯 Python，不进 Blender）
python -B "<skill>\scripts\cold_check.py" <项目构建目录或 build.py>
# 无头冷启动构建
"X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe" --background --factory-startup \
  --python-exit-code 1 --python build.py -- --skill-scripts "<skill>\scripts"
```

`--python-exit-code 1` **必须写在 `--python` 之前**，写在后面不生效、异常仍然退 0（`blender-api.md` #29 实测五种跑法）。这就是 CI 能判出失败的唯一开关。

**回退**：一律按 `SKILL.md:237-254` 的表——剪影对上但单件不像 → §4b→§4a；相机与特征点打架 → §1/§3 不调权重；贴花随旋转漂 → §5 坐标空间；重建结果与成品不一致 → §7 检查点 D。

---

## 4. 工具试用

命令全部照 `code-index.md`「怎么跑自检」表原样抄，工作目录都是 skill 根。

| # | 命令 | 出处 | 结果 |
|---|---|---|---|
| A | `python -B scripts/cold_check.py --selftest` | `code-index.md:13`（表第一行） | 通过：17/17 |
| B | `python -B scripts/gate.py --selftest` | `code-index.md:14`（两收那行） | 通过（约 40 条反例逐条拦） |
| C | `python -B scripts/silhouette_iou.py --selftest` | `code-index.md:13` | 通过：14/14 |
| D | `python -B scripts/ref_trace.py selftest` | `code-index.md:18`（例外 1） | 通过：trace RMS 0.130 px、sym_pose 3.80→0.25 px |
| E | `python -B scripts/facets.py` | `code-index.md:20`（例外 3，不带参数） | 通过 |
| F | `blender -b --factory-startup --python-exit-code 1 --python scripts/rigcheck_selftest.py` | `code-index.md:21`（例外 4，不带参数） | 通过：21/21 |
| G | `blender … --python scripts/layered_material.py -- --selftest` | `code-index.md:15` | 通过：3 个金属预设，节点数 43/44/39，金属度与粗糙度落在 `METAL_DECL` 区间 |
| H | `blender … --python scripts/verify_packed.py -- --selftest` | `code-index.md:15` | 通过 7/7 |
| I | `blender … --python scripts/eval_audit.py -- --selftest` | `code-index.md:15` | 通过 8/8 |
| J | `python scripts/primitives_selftest.py` | `code-index.md:5`（一键总测，**原文没带 `-B`**） | 通过：9 个原语 + 合成场景 |

- G/H/I 我按 `code-index.md:32` 的规矩在 `--python` 前加了 `--python-expr "import sys; sys.dont_write_bytecode=True"`；F 和 J 按原文照抄，没加。
- **覆盖面**：表里四种行（纯 Python `--selftest` / 两种都收 / bpy 参数放 `--` 之后）各跑了，四个例外（`ref_trace` 子命令、`primitives_selftest` 直接跑、`facets` 无参数、`rigcheck_selftest` 无参数）也各跑了一条。
- **故意没跑**：`layered_material.py -- --swatch out.png`（要写 PNG，任务禁止出图）；`rigkit` / `decalbake` / `maskrender` / `boolops` / `build_bpy` / `meshquery` / `anchor_export` 这几条没跑。
- **失败 0 条，没有"跑不起来"。**

### skill 目录里新出现了什么

基线 69 个文件，跑完 83 个，**多出 `scripts/__pycache__/`，共 14 个 `.pyc`**，来源可精确归到两条命令：

| 写入者 | 新文件 | 证据 |
|---|---|---|
| **F**（`rigcheck_selftest.py`，没加 guard） | `meshquery.cpython-311.pyc`、`rigkit.cpython-311.pyc`、`rigcheck.cpython-311.pyc` | cpython-311 = Blender 自带的 3.11；三个模块正是 `rigcheck_selftest → rigcheck → rigkit / meshquery` 的 import 链 |
| **J**（`python scripts/primitives_selftest.py`，原文没 `-B`） | `support`/`sweep`/`arrange`/`instancing`/`facets`/`parts`/`bodies`/`formkit`/`multiview`/`camkit`/`profilefit`，共 11 个 `cpython-312.pyc` | cpython-312 = 系统 Python |
| A–E、G–I（都带 `-B` 或 guard） | **0 个** | 两次 diff 之间没有新增 |

按派活单要求：**没删，也没绕**。它们现在还躺在 `scripts/__pycache__/` 里。这恰好复现了 `code-index.md:32` 和 `blender-api.md` #30 写的那件事——但**只复现了一半**：原文第 5 行和第 21 行那两条命令本身就没有守卫。

---

## 5. 卡点

### 读不懂 / 不知道下一步

- **B1（中）`code-index.md:152`**：履带/链条的"沿闭合路径等弧长排件"标 [待验证]，明说"没有现成原语"，链轮处的板"不在原语范围内，按项目现写"。而这是本任务最核心的几何之一。不是看不懂，是**知道该往哪写但没有可调用的件**，也无法从自检里知道这套拼法跑没跑过。
- **B2（中）`levels.md:53`**："紧固件按组建节点"的判据只覆盖"一圈法兰螺栓、一排铆钉"——两者都长在**同一个**件上。履带板是 40 个重复件、每件 4 颗同规格螺栓：算"每板一组"（40 个 mount 节点，40 张对照图）还是"整履带一组"（1 个节点）？这条直接决定 `gate.py accept` 要交多少逐件对照，`levels.md:53` 和 `SKILL.md:163` 都没给答案。
- **B3（低）`SKILL.md:196`**：5b 标"（可选）"，但"两侧字不一样 + 警示贴"按 `detail-maps.md:3` 必然要做。正文没有一句"有丝印就必须做 5b"，冷读者会在 4c 之后停一下。
- **B4（低）`code-index.md:32`**：收尾检查写"跑完 `ls scripts/__pycache__` 确认没留下"。本机是 pwsh，没有 `ls`；照抄会报错，然后有人可能以为"没留下"。
- **B5（低）`scripts/gate.py:6`（脚本 docstring）/ `levels.md:73`**：只写了 `python gate.py init <项目目录>`，正文只提"写进 `gate/ident.json`"。`gate/` 目录在哪一层、要不要进版本控制、`ident` 子命令的路径怎么传，都没有一句话。
- **B6（低）**编码：同一条 `facets.py`，第一次跑中文乱码（`"Բ��ʽ�е�"`），第二次跑正常；`cold_check.py` 那次也整段乱码。不知道是脚本、控制台还是采集层的锅，但从 skill 侧没有任何说明。

### 两个文件说法互相矛盾

- **C1（中）`code-index.md:5` vs `code-index.md:32`**：第 5 行"一键测几何原语层：`python scripts/primitives_selftest.py`"没带 `-B`，第 32 行明令"纯 Python 侧用 `python -B`"。实测照第 5 行跑，往 `scripts/` 写了 11 个 `.pyc`。第 5 行是全文第一句"用前先跑自测"，最容易被照抄。
- **C2（中）`code-index.md:21` vs `code-index.md:32`**："例外 4"给的 Blender 命令没带 `--python-expr` 守卫，第 32 行明令 Blender 侧必须加（"Blender 侧不认这个环境变量"）。实测照第 21 行跑，写了 3 个 `.pyc`。
- **C3（低）`materials.md:5` vs `code-index.md:15`**：前者写 `--python layered_material.py -- --selftest`（无 `scripts/` 前缀、不提 guard），后者写 `scripts/<脚本>` 并受第 32 行的 guard 约束。两处都不是不能用，但一个陌生读者会得到两条不同的命令行。

### 指向不存在的文件 / 节号 / 条目 / 脚本 / 函数

**0 条。** 核对方式：

- 115 个 `.md` / `.py` token 全部解析到真实文件；未解析的都是设计上就在项目里的（`build.py`、`spec.py`、`gen2.py`、`__init__.py`、`sib_good.py` 等 cold_check 自检用的临时夹具名），以及案例篇里的本机文件名——后者按任务规则不属通用篇。
- 20 个被正文点名的函数（`bind_mirror`、`split_mesh_by_islands`、`hex_head`、`ring_bolt`、`relief_slab`、`surface_seat`、`bake_mirror_rotation`、`instancer_bpy`…）全部在对应脚本里 `def` 得到，签名也对得上。
- 12 处节号抽查全部存在：`fitting.md` §0/§0b/§1–§6、`math-form.md` 3.1/3.6/3.7、`collab.md` §1/§2/§6、`scale-up.md` §3.3、`geometry-math.md` §6b/§7/§7b、`levels.md` §1c/§3/§4/§5、`detail-maps.md` §3、`animated-assets.md` §2–3、`blender-api.md` #28/#29/#30。
- 唯一"看起来像坏引用"的：`code-index.md:140` 只列三个案例篇，没提 `case-spaceship.md`——但 `SKILL.md:281` 列了，且 `case-spaceship.md` 确实没有"项目里的参考写法"那一节，所以第 140 行是对的，不是漏。

---

## 6. 项目残留（通用篇，`case-*.md` 之外）

**先说排除项**：通用篇里没有一条本机绝对路径（`X:\` / `C:\` 一个都没有，全库正则 0 命中）。`default-workspace/…` 只出现在案例篇。`toolchain.md:17` 的端口与路径标注是「**作者本机的示例**」；`materials.md:78` 的黄标明「**示例值**，按参考取色」——这两处按规则不算残留，标注类型已注明。

**算残留的（具体读数 / 案例批次号进了通用篇，且只写"读数见 case-*.md"，没有「示例」或「作者本机」标注）**：

| # | 位置 | 内容 | 严重度 |
|---|---|---|---|
| 1 | `references/geometry-math.md:62` | "加密站离已有站 0.6 mm → 倒角自交" | 低 |
| 2 | `references/geometry-math.md:68` | "夹紧法在收拢段把两折点挤到 19.8° / 21.4° → 自交" | 低 |
| 3 | `references/geometry-math.md:78` | "尾板没进求解 → 与下层 29 面相交" | 低 |
| 4 | `references/geometry-math.md:95,99` | "铰座折面 18°–62°"、"离上一层前缘留净距 2.5 mm" | 低 |
| 5 | `references/levels.md:7` | 标题行内 `[已验证：一座牌楼按 台基/柱/额枋/斗拱/屋面 拆]`——用具体工程作验证标注 | 低 |
| 6 | `references/levels.md:75,77` | `[实测：科幻护臂]`、表头"科幻护臂那次能抓到什么"——通用篇的表格用具体案例命名列 | 低 |
| 7 | `references/toolchain.md:5,15` | "对象是一座牌楼工程"、"牌楼与两个护臂项目" | 低 |
| 8 | `references/toolchain.md:85` | "桥墩加宽 10% 时 IoU 降到 0.915"（具体试件读数） | 低 |
| 9 | `scripts/sweep.py:15,205`、`scripts/audit_instances.py:14`、`scripts/instancing.py:17` | "四角自交 57 处"、"牌楼脊骨架曾多剔 1 站"、"224 件报 63 对"、"63 → 0" | 低 |
| 10 | `scripts/roofkit.py:4,7` | "case-xiuxian E1 / B3 / C1 / C2"——案例内部批次号直接写在领域包里 | 低 |

补充一句判断：这些读数几乎都紧跟"读数见 `case-gauntlet.md`"的指针，读的人不会误以为它是通用阈值；但按 `SKILL.md:221-232` 自己立的规矩（"通用篇只写『设阈值，并说明怎么定』；项目的具体取值进案例篇"），它们确实越线了。**这是 skill 违反了它自己写的规则，不是它没写规则。**

另外提一处：`case-spaceship.md` 里出现了 `B0_mid08_v13c.md`、`BUILD_CONVENTIONS.md`、`REMOVED.md`、`ProjectStatus.md` 等本机文件名——它属案例篇，按任务规则不计入，但和当前工作目录同名，值得主控知道。