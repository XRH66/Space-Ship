```json
{"brief":"SK2","files_opened":17,"lines_read":1402,"steps":12,"selftests_run":17,"selftests_failed":1,
 "stop_points":["开工对齐（目标/参考分工/冻结项/交付形式）","检查点 A（构件树+八问+粗模 IoU）","检查点 B（逐件对照+同机位 IoU+差异清单）","检查点 C（材质三尺度带+可动件零漂移）","检查点 D（打包+隔离重开+可复现声明）"],
 "blockers":5,"contradictions":2,"broken_refs":1,"project_leaks":4}
```

# SK2 · 冷读报告

## 1. 读取日志（按实际顺序）

先说明我"本来就会读的"：会话启动时 skill 工具注入了 `blender-reference-modeling` 的正文（15657 字符），我把它当入口，随后读原文件取行号，再按假设任务的需要往下跳。

| # | 文件 | 行数 | 当时为什么读 |
|---|---|---|---|
| 1 | `SKILL.md` | 280（全） | 入口。拿流程、检查点、文档索引 |
| 2 | `references/code-index.md` | 118（全） | §0 要求"清点本 skill 的 scripts"；也是唯一能查到函数名的地方 |
| 3 | `references/animated-assets.md` | 62（全） | 假设任务明写"能动"，SKILL 三处都指向它 |
| 4 | `references/materials.md` | 88（全） | "黄色涂装钢 + 磨损油污"，§5 指到这里 |
| 5 | `references/detail-maps.md` | 76（全） | "两侧文字不一样"，§5b 与 animated-assets §3 都指 §3 |
| 6 | `references/levels.md` | 180（全） | §1 说闸门字段表在 §1c，要建构件树就必须有它 |
| 7 | `references/toolchain.md` | 168（全） | §0 要"定执行通道"，交付要无头冷启动 |
| 8 | `references/collab.md` | 151（全） | §4a 的"派活单范式"和停点口径只在这里 |
| 9 | `references/animation-delivery.md` | 63（全） | 交付 `.blend` 的检查点 D 判据在 §3 |
| 10 | `references/fitting.md` | 62（L6–67） | 只有这里给 IoU 及格线口径与正交多视图捷径，没通读全篇 |
| 11 | `references/geometry-math.md` | 22（L82–103） | 铰座/销是"面上安装件"，干涉判据只有 §6b |
| 12 | `scripts/rigcheck_selftest.py` | 16（头） | 它的自检炸了，要看它怎么 import |
| 13 | `scripts/maskrender.py` | 14（头） | 对照：同目录能跑起来的脚本长什么样 |
| 14 | `scripts/rigcheck.py` | 26 + 14（L78–103、L198–211） | 核对文档写的 `pivot_report` / `sweep_interference` 参数是否真存在 |
| 15 | `scripts/rigkit.py` | 12 + 30（L241–252、L146–175） | 核对 `setup_mirror_origin` / `add_pivot` 的签名 |
| 16 | `scripts/examples/ref02_refit.py` | 30（头） | 想确认 examples 是不是也通用 |
| 17 | `scripts/cold_check.py` | 34（头） | SKILL §6 让先跑它，但 code-index 没给用法 |

另：`math-form.md`、`pitfalls.md`、`scale-up.md`、`gn-patterns.md`、`research.md`、`blender-api.md`、`lighting-env.md`、`case-*.md`（4 个）我**只 grep 了节标题**，没有打开正文——按"不要为答题通读"的约束。4 个 case 文件一行没读。

## 2. 我理解的结构

**入口**只有 `SKILL.md`：一份"该做什么 / 什么算过 / 不过回哪"的方法论，不含具体物体的几何代码（SKILL:10–12 明说）。它自带三样东西：七条总原则 + 四级标记（[已验证]/[实测]/[自检]/[待验证]，SKILL:26）、一张阶段表（SKILL:39–51，每步绑一个闸门）、一张回退表（SKILL:236–252）。

**reference 分四组**（SKILL:275–280 的索引就是这个分组）：

- **流程与判据**：`levels.md`（拆件、八问、ident.json 字段表）、`fitting.md`（相机与拟合）、`math-form.md`（曲线与方案族）、`geometry-math.md`（几何原理）、`gn-patterns.md`、`pitfalls.md`、`research.md`、`blender-api.md`。
- **生产阶段**：`scale-up.md`（标杆件/铺开）、`materials.md`、`detail-maps.md`（5b）、`animated-assets.md`（E1 可动）。
- **交付与协作**：`animation-delivery.md`（E3 + 检查点 D）、`collab.md`、`toolchain.md`；附加环节 `lighting-env.md`。
- **案例**：`case-xiuxian / case-bracer / case-gauntlet / case-spaceship`，设计上是"读数与项目路径的唯一去处"（code-index:107）。

**scripts 分三组**（code-index 表格分组）：

- **方法层**（识别/拟合/审计/闸门）：`gate`、`ref_trace`、`formkit`、`multiview`、`profilefit`、`camkit`、`refcalib`、`scanstruct`、`silhouette_iou`、`preview`、`variants`、`polys_bpy`、`eval_audit`、`audit_instances`、`cold_check`、`texture_gate`、`verify_packed`、`shot_rig`、`layered_material`。
- **几何原语层**（领域无关，纯 numpy 或纯 bpy）：`support/sweep/arrange/instancing/parts/bodies`，以及 S2 那批 `poly2d/polyline/meshbuild/prims/sectionkit/detailgen/build_bpy/boolops/meshquery/detail_tex/detail_decal/anchor_export/rigkit/rigcheck/decalsafe/decalbake/maskrender`。
- **领域包**：`roofkit.py`（中式翼角，唯一一个领域专属的）。

**只看 `SKILL.md` 就能知道的**：阶段顺序与四个检查点、每步产出与闸门、七条总原则、"先大后小一轮一层"、送显不阻塞/检查点阻塞、E1 在 4c 之后 5 之前、E2/E3 是附加环节。

**必须跳 reference 才知道的**（这些 SKILL 只给名字不给内容）：ident.json 到底有哪些字段、哪些组合会被闸门拦（levels §1c）；IoU 及格线按什么口径定（fitting §0 表）；构件树里 support/part 的划线（levels:41–42）；紧固件什么时候算一个节点（levels:53）；pivot_report/sweep 的返回字段与判据（animated-assets §4）；贴花镜像的两种做法与门禁（detail-maps §3）；打包六项（animation-delivery §3）；无头/租约/冷启动的具体命令（toolchain）。

一句话：**SKILL 给"该问什么"，reference 给"答案长什么样"**。这个分层很清楚，我照着能走。真正难的地方是"答案之间的接口"——比如 SKILL 只说"可动件坐标"，你得跳到 materials §5 才看到"可动件用物体系 z"，再跳 animated-assets §2 才知道为什么。

## 3. 流程预演（12 步）

先定口径：单位 mm，1 BU = 1 m，+X 朝前、Z 上，原点在履带接地中心（fitting:8）。参考分工——正视定高与宽、侧视定长与工作装置姿态、俯视定轨距与回转中心、3/4 照片**只定立体关系与质感，不进相机拟合**（fitting:58）。

**S0 开工对齐（停 1）**
读 `SKILL.md`→`code-index.md`→`toolchain.md`。跑一遍各脚本 `--selftest` 算开工体检。定通道：新代码先走无头副本（toolchain:23）。问用户三件事：①"能动"的具体行程要不要给（铲斗收斗角、回转角）；②参考图原图能不能给（现在只有三视图 + 一张照片，型号字可读性要确认）；③交付只交 `.blend` 还是连验证图一起。

**S1 识别（读 `levels.md` §0–1c + `fitting.md`）**
`ref_trace.py crop` 给每个候选节点切局部放大图；`img_probe`→`img_measure` 出像素读数（toolchain:66）。建树：

```
root(assembly)
├─ UC 履带底盘(part) ── 履带板组(mount)、支重轮组(mount)、张紧轮(mount)
├─ SR 回转支承(mount)
├─ UP 上车(part) ── 机棚(part)、配重(part)+配重块螺栓组(mount)
│   ├─ CAB 驾驶室(part) ── 门(part)+铰座×2(mount)+把手(mount)
│   ├─ BOOM 动臂(part) ── 铰座×2、销、液压缸(mount)
│   │   └─ ARM 斗杆(part) ── 铰座、销、铲斗液压缸
│   │        └─ BKT 铲斗(part) ── 齿(mount)、铰座
│   └─ 液压缸组(mount)
└─ 标识组(detail → 独立贴图对象)
```

每个叶节点答八问（levels:61–70）。**履带板螺栓、配重块螺栓按组建节点**：一条履带上的同规格螺栓算**一个** mount 节点，不是一颗一个（levels:53）；只有规格不同或用户单独指出过的才单列。写 `gate/ident.json`（字段表 levels:91–117），用 `gate.py init` 出模板再填。

**S1b 自检 + 粗模 → 检查点 A（停 2）**
`bodies.silhouette_body` 用正视+侧视剪影做整车剪影体（levels:136）；`preview.ortho` 出平涂，`silhouette_iou.compare` 对正/侧/俯各算一次 IoU，正交口径 ≥0.9（fitting:15）。交用户：树 + 每件面型/截面/通透/跟形 + 放大图 + 三视叠图 + 锚点声明（锚点取轨距，查一手标准，fitting:18）。

**S2 定级**：履带板/螺栓/齿/字 = L3；动臂斗杆 = L2–L3；铲斗 = L2；液压缸按 L2。歧义点留给用户：缸径与行程、履带链节数（单视图定不了）。

**S3 拟合**：三条正交视图各一台 `multiview.OrthoView`，族参数共享，`joint_fit` 出 `theta/std`；`std` 与要求的精度可比就说明这组视图定不了它（fitting:62），加视图或列入歧义。透视照片只做目测并排。

**S4a 标杆件**：选**动臂**（接口最多：两端铰座 + 缸铰点 + 内部加强）。折面板截面用 `facets.facet_ring / loft_scale` 保每条弦不进支承（geometry-math §2/§3）；铰座用 `parts.face_frame` 取标架、`seat_offset` 按占地范围实测最高点落座、`block` 出开窗盒、`lathe` 出销（geometry-math:96–101）。同时把材质做到 `metal_painted`——见 S5。

**S4b 逐件对照 → 检查点 B（停 3）**：每个铰座/缸/齿出特写与参考局部并排（结论以"像/不像/缺失"开头），加同机位三联图 + IoU；填 `gate/accept.json` 的三个审计键（code-index:97）。

**E1 装配（4c 之后、5 之前，SKILL:34）**

- **动臂 → 斗杆 → 铲斗**：`rigkit.add_pivot("PIV_BOOM", 根部销心, "Y", parent=root, range_deg=(-30,45))`；`add_pivot("PIV_ARM", 肘点, "Y", parent=PIV_BOOM, range_deg=(-120,20))`；`add_pivot("PIV_BUCKET", 斗销心, "Y", parent=PIV_ARM, range_deg=(0,150))`。各段网格 `parent_keep_world` 挂到对应枢轴下；若某段是并模的，先 `split_mesh_by_islands`。**证明建对**：`rigcheck.pivot_report(root, test_angle=45, expect={"PIV_BOOM":[动臂网格], "PIV_ARM":[...], "PIV_BUCKET":[...]})`，读 `location_error`（应 ≤ tol）、后代**求值几何**在枢轴局部坐标不变、非后代世界坐标零位移、`pivots_without_range` / `pivots_without_location` 为空、`expect` 的 `missing/unexpected` 为空；行程用 `sweep_interference(pivot, lo_deg, hi_deg, steps=24, allow=[("PIV_BUCKET","GND_*")], refine=True)`，铲斗贴地这类设计接触进 `allowed_contacts` 不计 hits（animated-assets:41–42）。
- **驾驶室门**：`add_pivot("PIV_DOOR", 铰链轴线上的点, "Z", parent=PIV_SWING, range_deg=(0,95))`，门网格挂其下。**这里有个坑**：若门装在回转的上车上，父级必须是回转枢轴——`animated-assets.md:17` 却把"舱门"举为"独立活动件直接挂根下"的例子（见 §5 卡点 4）。我的判法是它落在第 18 行"父级转动必须带动子级"的例外里，串起来。
- **上车回转**：`add_pivot("PIV_SWING", 回转中心, "Z", parent=root, range_deg=(-360,360))`，整个上车总成（含动臂链、驾驶室门）都挂在它下面。`sweep_interference` 对它要跑**整圈**，并 `allow` 履带底盘与上车的设计间隙对。
- 独立活动件（不需要联动）按 animated-assets:17 挂根下；**两个互不联动的件不要互为父子**（同条反例）。

**S5 材质 → 检查点 C（停 4）**
起点 `layered_material.build("metal_painted", name, **覆盖参数)`（SKILL:187、materials:4）。**注意脚本里没有黄色预设**：`metal_painted` 的漆色是灰 0.34/0.36/0.38 且明写"设计取值，按项目参考改"（materials:62,66）；改色要同步改 `METAL_DECL`，否则 `--selftest` 挂（materials:70，我实测这条自检是活的）。叠层按 materials:9–20：逐件色差 → 大尺度斑驳 → 结构纹理 → 风化（油污只动粗糙度）→ 缝脏 AO → 棱损（涂装件用同一遮罩剥漆露金属）→ 粗糙度/凹凸同源。按功能分档：机棚漆面、动臂铸钢、液压杆镀铬、履带板磨光，各一档（materials:72）。可动件一律物体系：`rigkit.lock_materials_to_object_space(materials)`（animated-assets:24）。判据：转任一枢轴 30–45°，贴花与旧化零漂移（materials:26）。

**S5b 细节贴图（型号字 / 警示贴）**
`anchor_export.collect_polys/draw_guide` 出锚点与 1:1 底图 → `detail_tex` 出三场 → `detail_decal.tracked_text / hazard_strip` 出字与贴花 → `texture_gate --contract` 过门禁 → 挂载（detail-maps:18–23）。
**两侧文字不一样 → 根本不该靠镜像**：做成两个独立内容块（两侧各一份），各自用物体系正交投影（detail-maps:53 第一种做法）；如果几何确实用了 MIRROR 修改器，就用 `decalbake.bake_mirror_rotation` 烘成绕指定轴 180° 的真拷贝，或 `decalsafe.apply_flips` 只翻内容块不动浮雕与分缝（detail-maps:56）。门禁是 `decalsafe.gate_image / verify_texture` + **两侧各出 1 张 1:1 近距离图**，一侧过不算过（detail-maps:54）。

**S6 验收**：`eval_audit.audit_objects`（求值后）→ `audit_instances`（履带板阵列、螺栓组；报"最大穿透深度/最小间隙/白名单命中数"而不是"0 对"，geometry-math:89）→ `cold_check.py <dir>` → 全新无头进程重建一次 → `shot_rig.render_shots` 出总览 + 每类构件特写 + 接口特写。

**S7 交付 → 检查点 D（停 5）**：`verify_packed.py --check`（贴图逐张 packed 且尺寸 > 0、外部库 0、像素比 1:1）→ `--factory-startup` 隔离重开比对对象/网格/贴图/库/动画通道数 → `pivot_report` 的 JSON 随包交（D 只核对在不在、字段全不全，不重跑，animation-delivery:30）→ 每个数字绑"可重跑命令 + 计数或哈希"→ md5。

**回退触发**（直接抄 SKILL:236–252 + animated-assets:56–62 + detail-maps:69–76）：转一下贴花就滑 → 回 S5 坐标空间；只一侧的件动 → 回 E1 层级；转动后对称差变大 → 回镜像零点；剪影过线但某件不像 → 回 S4a；两侧字有一个反了 → 回 S5b §3；审计求值后自交而原网格干净 → 回 S4a 站点/倒角。

## 4. 工具试用

环境：`Python 3.12.4`；`blender.exe -b --factory-startup`（4.5.12 LTS，自带 Python 3.11.11）。以下 17 个自检，16 通过 / **1 跑不起来**。

| 脚本 | 调用 | 结果 |
|---|---|---|
| `gate.py` | `--selftest` | 通过（逐条列出 40+ 种拦法） |
| `silhouette_iou.py` | `--selftest` | 通过 14/14 |
| `decalsafe.py` | `--selftest` | 通过 9/9 |
| `detail_decal.py` | `--selftest` | 通过 11/11 |
| `texture_gate.py` | `--selftest` | 通过 5/5（**控制台中文乱码**，GBK/UTF-8 问题，不影响结论） |
| `primitives_selftest.py` | 直接跑 | 通过（support/sweep/arrange/instancing/facets/parts/bodies/multiview/profilefit 全 ok） |
| `detail_tex.py` | `--selftest` | 通过 22/22 |
| `detail_decal.py` | 同上 | 通过 |
| `formkit.py` | `--selftest` | 通过 19 项 |
| `ref_trace.py` | `selftest`（**注意不是 `--selftest`**） | 通过：亚像素 589 点 RMS 0.130 px |
| `layered_material.py` | `-- --selftest` | 通过：metal_bare/painted/anodized 三预设，节点 43/44/39，金属度粗糙度落在声明区间 |
| `rigcheck.py` | `-- --selftest` | 通过 21/21 |
| `verify_packed.py` | `-- --selftest` | 通过 7/7 |
| `eval_audit.py` | `-- --selftest` | 通过 8/8 |
| `anchor_export.py` | `-- --selftest` | 通过 8/8 |
| `maskrender.py` | `-- --selftest` | 通过 5/5（往 `%TEMP%\tmpXXXX\` 写了 3 张 PNG） |
| `decalbake.py` | `-- --selftest` | 通过 4/4 |
| **`rigcheck_selftest.py`** | `--python rigcheck_selftest.py` | **失败** `ModuleNotFoundError: No module named 'meshquery'`（从 scripts 目录当 cwd 跑也一样） |

失败原文：

```
Traceback (most recent call last):
  File "...\scripts\rigcheck_selftest.py", line 10, in <module>
    import meshquery
ModuleNotFoundError: No module named 'meshquery'
```

它不是坏文件——它的 docstring 第 4 行写着"Run through `rigcheck.py --selftest`"，走那条路是 21/21 全过。问题是它长得像一个能直接跑的脚本。

**另外两个探针**（不算自检，但一个新读者一定会踩）：

```
> python scripts\ref_trace.py --selftest
usage: ref_trace.py [-h] {trace,rectify,register,sympose,crop} ...
ref_trace.py: error: unrecognized arguments: --selftest      # EXIT=2

> blender -b --factory-startup --python scripts\layered_material.py --selftest
unknown argument, loading as file: --selftest
Error: Cannot read file "...\Temp\--selftest": No such file or directory   # EXIT=1
```

**写盘**：跑完全部自检后，`scripts\` 下多出 `__pycache__\` 共 **19 个 .pyc**（16 个 cpython-312 来自系统 Python，3 个 cpython-311 来自 Blender）。这是唯一写进 skill 目录的东西，来自 import 兄弟模块，不是脚本显式写文件。我也没绕过——没有去删。

## 5. 卡点

**A. 会实际挡住推进的（blockers）**

1. **`blender -b --python build.py` 里 import skill 脚本会失败。** `toolchain.md:46` 说"几何在系统 Python 里算…在 Blender 里 `build_from` 成件"，`animated-assets.md:41–42` 整条验收都是函数级调用（`rigcheck.pivot_report`），但没有一处说要把 `scripts/` 加进 `sys.path`。实测 `import rigcheck` 无 path 时报 `ModuleNotFoundError`，加了才 `IMPORT_OK True`。这条只写在 `scripts/build_bpy.py:29` 的注释里。— **中高**。（`toolchain.md:46`、`animated-assets.md:41`、`build_bpy.py:29`）

2. **Blender 退出码不反映脚本异常，自检会假阳。** 同一个 `rigcheck_selftest.py`：不加参数 `EXIT=0` 且抛了 Traceback；加 `--python-exit-code 1` 才 `EXIT=1`。`SKILL.md:207` 与 `toolchain.md:23` 给的无头命令都没有这个参数，`SKILL.md:60`"用前先跑 selftest"也没提。— **中**。（`SKILL.md:60`、`SKILL.md:207`、`toolchain.md:23`）

3. **selftest 的 CLI 有三种写法，且没一处汇总。** `gate.py:544` 两种都收；`ref_trace.py:340` 只收 `selftest`；其余收 `--selftest`；bpy 类还要放在 `--` 之后。`SKILL.md:60` 只说"跑 selftest"。`code-index.md` 逐行标了，但要逐个看 19 行。— **中低**。（`SKILL.md:60`、`ref_trace.py:340`、`gate.py:544`）

4. **"独立活动件直接挂根下"与"父级转动必须带动子级"在挖掘机上互斥。** `animated-assets.md:17` 把**舱门**举为"独立活动件"的例子，第 18 行又说"父级转动必须带动子级时才串"。驾驶室门在会回转的上车上：照 17 挂根，车一转门就留在原地。SKILL 第 35 行同样的二分法。我的结论是它属于 18 行的例外，但文档没有第三档"独立动作 + 必须跟随某个父总成"。— **中**。（`animated-assets.md:17–18`、`SKILL.md:35`）

5. **黄色涂装钢没有可用的现成起点。** `metal_painted` 的漆色是灰（0.34/0.36/0.38），明写"设计取值，按项目参考改"；改色必须同步 `METAL_DECL` 否则自检挂；而且三个金属预设整体是 **[待验证]**——只过了合成自检，没在真实项目上验收过渲染（`materials.md:57`、`SKILL.md:187`）。也就是说"写实涂装钢"这条路上，唯一的标准件本身还没被验证过。— **中**。（`materials.md:4,57,62,66,70`）

**B. 含混 / 说法打架（contradictions）**

6. **阶段 1 就要往 `measure.json` 写数，但 measure 闸门在阶段 3。** `SKILL.md:89`"这一步量到的数字直接写进 `gate/measure.json`（阶段 3 再补全）"；`SKILL.md:44` 表里 measure 是阶段 3 的闸门。一个读者在阶段 1 不知道该不该跑 `gate.py measure`。— **低**。

7. **"可动件"的定义在材质篇与装配篇之间留了缝。** `materials.md:26` 说"静止件可以用世界坐标"，`animated-assets.md:24` 说"件从不离开原点时…不必批量改写"。上车的机棚在世界空间里是静止的吗？它会跟着回转。两份文档都没给"静止但随父总成整体运动"这一档。— **低**。（`materials.md:26`、`animated-assets.md:24`）

**C. 指向不存在/对不上的地方（broken_refs）**

8. **`scripts/rigcheck_selftest.py` 作为"可运行脚本"是断的。** 它自己的 docstring（第 4 行）说应该经 `rigcheck.py --selftest` 跑，但文件名与 `code-index.md:65` 的"自检在 `rigcheck_selftest.py`"让它看起来像入口；直接跑必炸（第 10 行 import）。— **中低**。（`rigcheck_selftest.py:4,10`、`code-index.md:65`）

> 其余交叉引用我逐条核过，**都是真的**：`pivot_report(root, test_angle, *, expect, allow_world_materials)`、`sweep_interference(pivot, lo, hi, steps, *, allow, refine)`、`add_pivot(..., range_deg=)`、`setup_mirror_origin(scene, root_name, origin_name, collection_name)`、`location_declared`（`rigkit.py:50` 写、`rigcheck.py:123` 读）、`verify_packed --check`、`gate.py` 的 `cold_read` 字段（`gate.py:78`）、`fitting.md §0/§2b`、`levels.md §1c`、`geometry-math §6b` 全部存在。这一点比一般 skill 干净。

**D. 不知道该干什么的地方**

9. **履带是闭合链条，没有对口的原语。** 履带板沿闭合环阵列、还要跨主动轮/负重轮转弯——`arrange.march` 是沿线推进、`sweep` 有闭合放样，但"沿闭合路径等弧长布板 + 两端姿态匹配"没有现成写法，`code-index.md:78` 的用例只写到"瓦垄/鳞片"。得自己拼。— **低**。（`code-index.md:38,78`）

10. **`cold_check.py` 没有自检、也没有在 code-index 里给用法。** SKILL 让它在交付前跑，`cold_check.py:3` 的用法是 `python cold_check.py <dir_or_file>`，但要知道"传项目构建目录"得打开脚本头。— **低**。

11. **SKILL §0 说"用前先跑 selftest"，但 4 个脚本根本没有 selftest**（`cold_check`、`polys_bpy`、`shot_rig`、`audit_instances`，`code-index.md:22,24,25,28`）。一个照着 §0 做 checklist 的读者会以为漏跑了。— **低**。

## 6. 项目残留（通用篇，即 `case-*.md` 之外）

`code-index.md:107` 明写规则"本机项目路径与逐项目录不进通用篇"，`toolchain.md:120` 也重申。实际扫下来：

| # | 位置 | 内容 | 判断 |
|---|---|---|---|
| 1 | `toolchain.md:17–36`、`:9`、`:94–95` | 端口 `:9876` / `:9877`、`POST /plan`、`/lease`、`/act`、`K.dsh_txn_api`、`K.dsh_kit` | 作者本机的 DSH 插件；**已自标"是 DSH 插件在作者本机的示例"**，严重度低 |
| 2 | `toolchain.md:5` | "一座牌楼工程（数十个网格、四百多片阵列实例、二十来个材质）" | 具体项目规模读数，指向 `case-xiuxian.md`；低 |
| 3 | `math-form.md:165` | "某牌楼案例的 ref02 仰拍…约 9 px" | 具体项目读数（有案例名与图号）；低 |
| 4 | `scripts/examples/ref02_refit.py:22`、`:60` | 硬编码 `AX=369.0, GY=786.0, MMPX=20.0, XS=180.0`；参考图名 `ref02-stone-pailou-736x811.png` | 项目读数进了 `scripts/`（非 case 目录）；脚本自述"作者本机项目，不随 skill 发布"，但仍可运行不了别人的图；低 |

没有发现 `X:\`、`C:\Users\...`、`General-Project`、`13179` 这类本机绝对路径（grep 命中 0）。`variants.py:62` 的 `C:\Windows\Fonts\msyh.ttc` 是跨平台字体回退链的一环，同条还列了 macOS 路径，不算残留。领域名词（椽、斗拱、瓦当、护臂、铰座）按约定不计。

**顺带一条不算残留但值得说**：`case-xiuxian.md` 从文件名看是"修仙"，`toolchain.md:5` 却说读数是"牌楼"的——案例文件名与内容主题对不上，未来检索会绊一下。我没打开它，只从引用关系看出来的，标"待核"。