# 代码索引：脚本、关键函数、原理、自测

skill 只放**领域无关**的代码；具体物体的几何由执行模型按原理现写在项目里（SKILL "这份 skill 管什么"）。
用前先跑自测。纯 Python 的模块不依赖 Blender，可在系统 Python 里跑；标 bpy 的要在 Blender 里跑。
一键测几何原语层：`python -B scripts/primitives_selftest.py`（`-B` 不能省，理由见本节末「别在 skill 目录里留 `__pycache__`」）。

## 怎么跑自检

`SKILL.md` §0 说「用前先跑 selftest」，但调用方式有三种，还分纯 Python / bpy 两条通道。照下表挑一行，别凭印象。

**命令的工作目录**（先读这一条，再抄表里的命令）：

- `references/` 里的命令写成 `scripts/<脚本>`，基准是 **skill 根目录**；
- 脚本 docstring 里的命令直接写脚本名 `<脚本>`（docstring 里从不带 `scripts/` 前缀），基准是 **`scripts/` 目录**；
- 从**项目目录**调用时不要依赖当前目录，用 skill 的绝对路径：`python -B "$SKILL/scripts/cold_check.py" "$PROJ"`，Blender 侧同理 `--python "$SKILL/scripts/eval_audit.py"`。

- **适用范围**：所有手抄命令的场合（CI、派活单、README）。**反例**：在项目目录里照抄 `python -B scripts/cold_check.py`——那个 `scripts/` 是 skill 的，不是项目的，会直接报找不到文件。

| 类型 | 命令 | 归这一类的脚本 |
|---|---|---|
| 纯 Python，收 `--selftest` | `python -B scripts/<脚本> --selftest` | `formkit.py`、`refcalib.py`、`scanstruct.py`、`silhouette_iou.py`、`texture_gate.py`、`detail_tex.py`、`detail_decal.py`、`detailgen.py`、`decalsafe.py`、`poly2d.py`、`polyline.py`、`meshbuild.py`、`prims.py`、`sectionkit.py`、`cold_check.py`、`verify_packed.py`（`import bpy` 在函数里延迟导入，纯 Python `7/7`；bpy 通道下也照常能跑） |
| 纯 Python，`selftest` / `--selftest` **两种都收** | `python -B scripts/<脚本> --selftest` | `support.py`、`sweep.py`、`arrange.py`、`instancing.py`、`parts.py`、`bodies.py`、`camkit.py`、`multiview.py`、`profilefit.py`、`preview.py`、`variants.py`、`roofkit.py`；`gate.py` 也是两种都收 |
| bpy，参数放 `--` 之后 | `blender -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python scripts/<脚本> -- --selftest` | `eval_audit.py`、`anchor_export.py`、`rigcheck.py`、`layered_material.py`、`flowfield.py`、`rigkit.py`、`decalbake.py`、`maskrender.py`、`boolops.py`、`build_bpy.py`、`meshquery.py` |
| 例外 | 见下面四条 | — |

- **例外 1 `ref_trace.py`**：子命令式，`python -B scripts/ref_trace.py selftest`；`--selftest` 也能用（同一个入口的别名）。
- **例外 2 `primitives_selftest.py`**：它是几何原语层的一键总测，**直接运行**——`python -B scripts/primitives_selftest.py`（加 `--quick` 跳过 profilefit）；不要给它加 `--selftest`。
- **例外 3 `facets.py`**：不带参数直接跑就是自检（`python -B scripts/facets.py`，带 `--selftest` 也一样）；它那几个同门兄弟（`support` / `sweep` / `arrange` …）要带参数。
- **例外 4 `rigcheck_selftest.py`**：bpy 脚本，不带参数直接跑——`blender -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python scripts/rigcheck_selftest.py`；它和 `rigcheck.py -- --selftest` 走同一个入口，输出与退出码一致。
- **`layered_material.py` 的 `--swatch`**：色板自检是另一条命令 `blender -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python scripts/layered_material.py -- --swatch out.png`，和 `--selftest` 不是一回事。

**没有自检的 3 个**（`SKILL.md` §0 的「用前先跑 selftest」对它们不适用，别以为漏跑了）：

| 脚本 | 为什么没有 |
|---|---|
| `polys_bpy.py` | 要有真实 bpy 场景 + 项目的多边形汤才有意义，合成用例覆盖不到它对接口的假设 |
| `shot_rig.py` | 要真实场景与灯光，出图对不对只能用同机位对比判，没有可断言的期望值 |
| `audit_instances.py` | 要真实 `.blend` 与载体对象；合成一个两物互穿的场景只能证明它「会报」，证明不了判据对不对 |

**别在 skill 目录里留 `__pycache__`**：import 兄弟模块会在 `scripts/` 下写 `.pyc`，攒下来会跟着 skill 一起发布。

- **判据是「谁 import 了 skill 模块」，不是「命令在哪个目录跑」**：`.pyc` 写在**被 import 的模块文件旁边**，所以不管当前目录在哪，只要这个进程 import 了 skill `scripts/` 里的模块，缓存就落在 `scripts/` 下。
- **由 skill 自己脚本起头的命令一律带守卫**：自检、色板（`--swatch`）、审计（`eval_audit` / `audit_instances`）、打包验真（`verify_packed --check`）。
- **两种守卫**：纯 Python 侧用 `python -B`，或在环境里设 `PYTHONDONTWRITEBYTECODE=1`；**Blender 侧不认这个环境变量**（它默认不读系统环境，见 `blender-api.md` #30），要在 `--python` 之前加一句 `--python-expr "import sys; sys.dont_write_bytecode=True"`：`blender -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python scripts/<脚本> -- --selftest`。
- **项目自己的 `build.py`** 不必在命令行上加守卫，但要在开头写一行 `sys.dont_write_bytecode = True`（放在 `sys.path.insert` 之前，见 `toolchain.md`「从项目脚本里 import skill 脚本」）：这一行管的是「这个进程之后 import 的东西都不写缓存」，比命令行参数可靠。
- **适用范围**：skill 目录会被发布或共享的场合（本 skill 就是这么用的）。
- **反例**：项目自己目录下的模块写缓存无害——项目不进版本控制、也不给别人拿走，那几个 `.pyc` 不用管。

跑完 `ls scripts/__pycache__` 确认没留下（`ls` 在 pwsh 里是 `Get-ChildItem` 的别名，可以直接用）。

## 方法层（识别、拟合、对比、审计、闸门）

| 脚本 | 做什么 | 关键函数 / 用法 | 原理 | 自测 | 状态 |
|---|---|---|---|---|---|
| `gate.py` | 流程闸门：每步交付物是否齐、有无依据 | `init` 写模板；`ident / selfcheck / measure / material / accept / all`（`material` 查 `gate/material.json`，字段见 `materials.md` §4；卡片名在 skill 与项目的 `mechanisms/` 两处找） | SKILL 流程表 | `--selftest` | [实测] |
| `ref_trace.py` | 从参考取密集特征线、去拍摄位姿、透视矫正、截图配准 | `trace`、`crop`（切局部放大证据图，原图坐标在上方标签条，`--raw` 原样切拼图子视图给掩膜 / IoU 用）、`sympose`（`sym_pose` / `unpose`）、`rectify`、`register`、`red_marks` | `math-form.md` 3.1 | `selftest` | [实测] |
| `formkit.py` | 曲线、拟合、残差、稳健损失、顺滑、扫掠、距离场、随机 | `kappa_curve`、`wing_curve`、`offset_curve`、`tapered_stroke`、`fillet_seg`、`fair_kappa`、`fit_multistart`、`huber`、`signed_dist`、`discrete_curvature`、`smoothmax`、`rmf_frames`、`sweep / loft`、`polygon_sdf / relief_height`、`rng / noise1 / fbm1`、`poisson_disk` | `math-form.md` | `--selftest` | 曲线 [已验证]，其余 [自检] |
| `multiview.py` | 多视图联合拟合：每视图一台相机、共享族参数；逐参数 1σ 不确定度（"这组视图定得了它吗"） | `View(fwd0, up0, target, f).cam(x)`（相对基准姿态的小扰动，无万向锁）、`OrthoView`（正交视图）、`lm`、`joint_fit` → `theta / std / per_view` | `fitting.md` §2b、§4 | `selftest` | [自检] |
| `profilefit.py` | 支承体从剪影宽度拟合：轴 + a(v)、b(v)（两端值 + 一个鼓包）+ 超椭圆截面；单视图用扁率先验，双视图两向分别拟合 | `bump`、`Body`（`ring / surface / polys`）、`widths`、`fit`（`linear=True` = 直管对照） | `fitting.md` §5 | `selftest`（约 30 s） | [自检] |
| `camkit.py` | 针孔相机、沿视线对位、最低可见边残差 | `Pinhole`（project / slide）、`look_at`、`front_cam / fit_front_cam`、`envelope`、`line_residual`、`residual_pair` | `fitting.md` §1，`math-form.md` 3.6–3.7 | `selftest` | [实测] |
| `refcalib.py` | 正交参考图的像素↔世界标定：每屏轴一条带符号的仿射通道；对称轴用镜像 IoU 扫描定 | `Channel`、`View`（`world / pixel / box_world`）、`fold_interval`、`merge_span`、`mirror_axis` | `fitting.md` §2a、§2e | `--selftest` | [自检 + 对拍] |
| `scanstruct.py` | 结构实测的三个算子：颜色规则掩膜、逐列边界 / 游程投票 / 一维峰值、RDP 保角顶点与钳位命中率 | `luminance`、`mask_band / mask_above / mask_below / mask_diff / mask_absdiff`、`combine`、`strip_rows`、`label_components`、`keep_components`、`column_edges`、`edge_vote`、`peaks_1d`、`rdp_keep`、`clamp_hit_rate` | `fitting.md` §2d、§2e | `--selftest` | [自检 + 对拍] |
| `silhouette_iou.py` | 同机位剪影 IoU、多出面积、最差列 / 行、叠图；**四极 / 最宽列、最大暗块、特征点比对** | `compare`、`extremes`、`largest_component`、`dark_blob`、`g2_compare`；CLI 同前；`--selftest` | `fitting.md` §2e、§4 | `--selftest` | [已验证] |
| `preview.py` | 不开 Blender 的 z-buffer 平涂预览（多方案 × 多视角） | `zrender`、`ortho / persp / from_camkit`、`mask / outline` | `math-form.md` 3.7 | `selftest` | [实测] |
| `variants.py` | 方案族登记、统一指标表、对比拼版 | `registry`、`metrics_table`、`sheet` | `math-form.md` 3.7 | `selftest` | [实测] |
| `polys_bpy.py` | 多边形汤 ↔ Blender：按组成件、焊点、活 Bevel、原点在接口 | `save`（系统 Python）、`build_from`（bpy）、`stats` | `geometry-math.md` §3 | — | [已验证] |
| `eval_audit.py` (bpy) | 求值后审计：非流形、退化、自交、法线；**按对象列表审计 + 材质槽失效 + 合并 bbox** | `audit_object`、`audit_objects(objs)`；`-- COL_X --out a.json`；`--make-copies / --clear-copies`；`-- --selftest` | `geometry-math.md` §9 | `--selftest` | [已验证] |
| `audit_instances.py` (bpy) | 实例间 / 对象间干涉；**设计接触白名单**分两种：`--allow A,B` 放过**同一套内部**的接触，`--allow-cross A,B` 放过**跨套**的接触（如相邻履带板与销轴）。A / B 都是**被实例化的源对象名**（不是载体名），`A,A` 是同源件之间；对象模式下就是对象名。「一套」：集合实例空物体每个一套；GN 每个点一套。GN **每点只放一件**（`Pick Instance`）时 `persistent_id` 里没有点号，套号判不出 → 打 `SET_UNKNOWN`，该载体的对两样白名单都不放行、照常报违规。实例几何不是对象引用时（`Object Info` 没勾 `As Instance`、或 GN 现生成的几何）取不到源对象名，按载体名记，白名单就写载体名；勾上 `As Instance` 才按源对象名。命中的对进 `allowed_contacts` 带计数、不计入判定，其余照旧进违规列表（跨套的键带「（跨套）」，未知的带「（套号未知）」）。只做分流，不测穿透深度 | `-- 载体…`；`-- --objects 对象或集合…`；`-- --allow A,B`；`-- --allow-cross A,B` | `geometry-math.md` §9 | — | [实测] |
| `cold_check.py` | 冷启动前静态检查：① 语法（compile）② 未定义名字（有 pyflakes 用 pyflakes，没有则 AST 粗查）③ 同模块重复定义的顶层函数 ④ **同目录兄弟模块的 import 与 `__all__` 核对**——`from <同目录模块> import 名字`（函数体内的也算）里那个名字必须在对方模块顶层真的定义过，本模块 `__all__` 列的名字也必须真存在；**星号转出口、PEP 562 的 `__getattr__`、外层 `try` 捕 ImportError 的可选导入按「不可判定」放行**，`try … except ValueError` 包着的照样查；标准库 / 第三方 / bpy 不查。pyflakes 的 star 提示只作「注意」、不判 fail。**不能替代冷启动构建** | `python -B cold_check.py <构建目录或文件> [...]`（普通 Python，不进 Blender）；自检 `python -B cold_check.py --selftest` | SKILL §6 | `--selftest` | [已验证] |
| `texture_gate.py` | 贴图入节点前的通道契约门禁：每通道中性值 + 容差、Alpha 上限，不达标禁止接入 | `--contract c.json a.png…`；`--neutral B=0 --tol B=2 --alpha-max 95` | `detail-maps.md` | `--selftest` | [自检] |
| `verify_packed.py` (bpy) | 交付打包验真：磁盘图逐张 packed 且尺寸 > 0、外部库 0、像素比 1:1 | `blender -b x.blend --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python scripts/verify_packed.py -- --check [--json out.json]` | SKILL §7 检查点 D，`animation-delivery.md` | `--selftest` | [自检] |
| `shot_rig.py` (bpy) | 同机位出图（临时日光、临时关合成，渲完恢复） | `render_shots` | SKILL §6 | — | [已验证] |
| `layered_material.py` (bpy) | 成因分层材质，14 个预设（11 建筑 + 3 金属） | `build`、`swatch`、`selftest`、预设函数；金属预设的落点写在 `METAL_DECL`（阳极氧化：铝底金属度 1 + Coat 膜，自检同时核 Coat Weight 区间） | `materials.md` §5 | `--swatch` / `--selftest` | 建筑类 [已验证]；金属三预设 [待验证] |
| `flowfield.py` (bpy) | 物理走势场：下坡、转动 / 平移滑动、迎流、朝上、热源距离，按静止姿态算好存成网格属性；几何节点版可挂在 Mirror 之后 | `rest_matrix`、`bake_slope / bake_motion / bake_slide / bake_facing / bake_top / bake_heat`、`build_slope_group(rest_matrix=…)`、`build_display_material`、`read_attr` | `flow-fields.md` | `-- --selftest`（4 种位姿 + 冻结 + 镜像） | [自检] |

## 几何原语层（领域无关，纯 numpy，各带合成 selftest）

| 脚本 | 做什么 | 关键函数 | 原理 | 状态 |
|---|---|---|---|---|
| `support.py` | 支承查询：高度场 / 多边形汤射线；参数曲面支承 | `Support.from_func / from_polys / union`（`z`、`normal`、`room`、`drape`）；`Surface(f(u, v))`（`point / normal / frame / line_u / line_v / offset / grid_polys / shell_polys`） | `geometry-math.md` §1 | [实测] |
| `facets.py` | 绕支承的折面硬表面板；层间净距 | `clear_scale`、`facet_ring`、`split`、`loft_scale`、`min_gap`、`dirs_around`、`solve_up`、`rho`、`ray_hit` | `geometry-math.md` §2、§3、§6 | [实测] |
| `sweep.py` | 曲线网络 + 沿网络放样（2.5D / 3D 标架，斜接，闭合） | `Network`、`stations / stations3`、`join`、`decimate`、`limit_rate`、`slope`、`sweep`、`loft_polys` | `geometry-math.md` §4、§8 | [实测] |
| `arrange.py` | 面上 / 线上排布：起点、推进、停止、收口、成组随机；**闭合环上等弧长排件**（履带 / 链条 / 传送带） | `starts_along`、`loop_stations`（闭合环：件数取整使首尾刚好接上）、`march`（步长可为函数）、`fit`、`group_noise`、`gap_scale`、`ray_polyline`、`dist_to_polyline`、`resample` | `levels.md` §4，下面的「闭合链排件」 | [实测]；`loop_stations` [自检，含反向场景] |
| `instancing.py` | 实例记录、抖动、对称群、叠层下放、通用 GN 实例器 | `record`、`jitter`、`mirror`、`rotate_n`、`translate`、`stack_drop`、`instancer_bpy` | `geometry-math.md` §6 | [实测] |
| `parts.py` | 面上安装件与小件：安装面标架、落座、开窗块、回转件、铆钉；软件与小五金：皮带、带扣、带环、闭合截面环 | `frame`、`face_frame`、`seat_offset`、`surface_seat`、`block`、`lathe`、`rivet`、`tube_loop`、`rounded_rect`、`torus`、`angle_plate`、`tapered_bar`、`buckle`、`keeper`、`strap` | `geometry-math.md` §7、§7b、§8 | 铰座 / 销 / 铆钉 [实测，抽自护臂]；皮带 / 带扣 / 带环 [自检] |
| `bodies.py` | 剪影体（两视剪影 → 超椭圆截面放样）与浮雕板（轮廓台地 → 高度场闭合实体） | `superellipse`、`silhouette_body`、`width_from_mask`、`relief_slab` | `levels.md` §3、§5 | [自检] |
| `primitives_selftest.py` | 一键全测 + 串起来的合成场景（`--quick` 跳过 profilefit） | — | — | — |

回归：用 support / sweep / arrange / instancing 重写一个旧项目的导出，产出与原版逐字节相同；用它们做非建筑的一类薄片叠甲件，自交与实例对数为 0（哈希与读数见 `case-xiuxian.md`、`case-bracer.md`）。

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

**B 从哪来**（履带 / 链条的闭合外形）：B 是**驱动轮、引导轮、支重轮的外包络**。每个轮的圆按「半径 + 履带板厚的一半」放大，**相邻两圆各求一条外公切线**，两个切点之间连直线段；在每个圆上，从上一段的入切点到下一段的出切点**沿外侧**取圆弧。直线段和圆弧首尾相接，就是一条闭合折线 B。

外公切线的二维算法（轮按**绕行顺序**给出，Rᵢ = rᵢ + 板厚/2）：

```python
u = (c2 - c1) / d,          d = |c2 - c1|             # 前提 d > |R1 - R2|，否则一圆被另一圆包住，没有外公切线
b = (R1 - R2) / d,          s = sqrt(1 - b*b)         # b = sin β，s = cos β
n = b*u + s*perp(u)                                  # u·n = sinβ ⇒ (c2+R2*n) - (c1+R1*n) 与 n 垂直
tangents = (c1 + R1*n, c2 + R2*n)                    # n 取 ±perp 两条，选远离轮心多边形中心的那条
```

圆弧按**弧长步长**采样（`Δθ = step / Rᵢ`），直线段不用采样——一根段就是一个端点对。

- **这一步算项目几何，按项目现写**：轮心位置、半径、板厚都来自你项目的 spec（这个 skill 不替你定）。
- 能直接用的原语只有两个：`arrange.resample(B, step)`（整条 B 拼好之后统一重采样）与 `arrange.loop_stations(B, 节距)`（排件）；切线点与圆弧要按上面的公式自己算。
- **反例**：`polyline.offset_path(轮心折线, t)` **不能**用来生成这条外包络——它只吃**一个**距离 t，各轮半径不同时偏出来的不是包络；内角点走的是**斜接**，得到的是尖角而不是绕轮的圆弧。只有所有轮半径完全相同时它才碰巧等价。
- **适用范围**：轮系驱动的履带、链条（轮半径可以各不相同）。**反例**：皮带 / 同步带这类软带不取外包络——它本来就贴形，直接两根外公切线 + 两段圆弧即可，不需要板厚补偿。
- **前提：参与的轮都要在外包络上**（真的碰到链 / 带）。缩在包络里面的轮——例如抬起不着地的支重轮——要先剔除，再按相邻顺序求切线；否则相邻切线会硬绕过它，B 自交。判法：B 拼好后做一次自交检查，有交点就回头查哪个轮不在包络上。**反例**：中间一个支重轮比两侧抬高一点、仍留在表里，B 出现 1 处自交 [实测]。
- 圆弧按弧长步长采样后，顶点在圆上，但每根弦会切进轮内约 `step² / (8·Rᵢ)`。步长按允许的切入量反推，不要只看顶点误差。
- **读数**：验收探针本身**不随 skill 发布**（它在抽取/校正工作区里，编号见抽取工作记录）；下面是它当时跑出来的数，只作量级参考——四个半径 320 / 260 / 210 / 180 的轮，B 的**顶点**到圆心的最近距离与 Rᵢ 的最大偏差 **2.0e-13 mm**，B 不自交；同样的轮心折线改用 `offset_path` 偏移时，最近距离偏差最大 **421.5 mm**。

### 几何原语层（S2 新增，从实战项目抽出，均带 `--selftest` 与项目原版对拍）

纯核心不 import bpy；标 bpy 的是适配层。对拍报告与判据见抽取工作记录。

| 脚本 | 依赖 | 做什么 | 关键函数 | 原理 | 状态 |
|---|---|---|---|---|---|
| `poly2d.py` | 纯 | 二维闭环：耳切（原样 + 修正版）、45° 切角、半平面 / 带裁剪 | `area2`、`dedupe_poly`、`chamfer_rect`、`point_in_polygon`、`ear_clip`、`ear_clip_exact`、`clip_half_2d`、`clip_z`。**新代码用 `ear_clip_exact`**；`ear_clip` 为对拍保留原行为，它在「反折顶点恰好落在候选耳边上」时会重复覆盖 | `geometry-math.md` §2b、§4 | [自检 + 对拍] |
| `polyline.py` | 纯 | 开放折线：点线距、斜接偏移、按坐标带逐段裁剪（不越界外推） | `seg_dist`、`offset_path`、`clip_path_z` | `geometry-math.md` §2b | [自检 + 对拍] |
| `meshbuild.py` | 纯 | 焊接收集器与盒体：顶点池按位置焊接、面带槽键、4×4 帧 | `Collector`、`m4_apply`、`box`、`box_local` | `geometry-math.md` §2b、§3 | [自检 + 对拍] |
| `prims.py` | 纯 | 实体原语：棱柱、带孔板、回转（开放 / 闭合剖面）、环板 | `prism_x/y/z`、`prism`、`plate_holes`、`lathe_open`、`revolve_closed`、`ring_plate` | `geometry-math.md` §2b、§3 | [自检 + 对拍] |
| `sectionkit.py` | 纯 | 恒定截面对象：facet 命名、面上参数化取点、带、路径、切向、面上标架 | `ConstantSection`（`at / param / band / path_of / tangent / offset / place_on`、`winding_ok`） | `geometry-math.md` §2b、§7 | [自检 + 对拍] |
| `detailgen.py` | 纯 | 带用途标签的小件生成器：六角头、圆帽、螺栓环、环形贴花、百叶、沉槽、铭牌 | `PURPOSES`、`check_purpose`、`hex_head`、`hex_frustum`、`round_cap`、`ring_bolt`、`ring_decal`、`louver`、`slot`、`label`、`label_framed` | `geometry-math.md` §7、§8 | [自检 + 对拍] |
| `build_bpy.py` | bpy | 收集器落地为对象：材质槽重排、补洞、倒角 + 加权法线；带孔板的 tessellator 适配 | `finish`、`add_bevel`、`extrude`、`surface_patch`、`matrix_from`、`mathutils_triangulator` | `geometry-math.md` §3、§5 | [自检 + 对拍] |
| `boolops.py` | bpy | 布尔与半空间平面切；剪影棱柱裁切 | `clean`、`union`、`cut`、`intersect`、`chamfer_plane`、`polytope_from_planes`、`clip_to_silhouette` | `geometry-math.md` §2b、§6b | [自检 + 对拍] |
| `meshquery.py` | bpy | BVH 查询：射线贴面标架、对象间干涉三角对 | `build_bvh`、`overlap_pairs`、`raycast_frame` | `geometry-math.md` §6b、§7 | [自检 + 对拍] |
| `detail_tex.py` | numpy + PIL | 几何对齐贴图核心：世界两轴 → 像素投影、像素网格 SDF、浮雕三场、模糊/曲率、RGB 通道打包 | `Projector`、`polygon_sdf`、`segment_distance`、`oriented_box_sdf`、`relief_groove / slot / louver / rivet / pad`、`gaussian_soft`、`binomial_blur5`、`curvature_from_height`、`two_scale_difference`、`curvature_band`、`Channel`、`compose_rgb` | `detail-maps.md` §0–2 | [自检 + 对拍] |
| `detail_decal.py` | PIL + numpy | 贴花层：字距文字、chevron、45° 警示条、条码块、单侧 Logo、半分辨率预览、core+halo 自发光 | `load_font`、`tracked_text`、`fitted_text`、`text_width`、`chevron`、`hazard_strip`、`hazard_indexed`、`barcode_block`、`logo_layer`、`line_layer`、`preview_composite`、`pack_emissive` | `detail-maps.md` §1 | [自检 + 对拍] |
| `anchor_export.py` | bpy + PIL | 求值网格 → 逐对象 bbox + 按世界法向过滤的 2D 多边形 + 1 m 网格底图 | `Projection`、`collect_polys`、`draw_guide`、`build_anchor_document`、`save_anchor_document` | `detail-maps.md` §1 A | [自检 + 对拍] |
| `rigkit.py` | bpy | 装配原语：连通岛拆分、换父保世界、串联枢轴、镜像零点、对称误差、材质坐标改写、归组接口 | `split_mesh_by_islands`、`parent_keep_world`、`add_pivot`、`symmetry_error`、`setup_mirror_origin`、`bind_mirror`、`remove_duplicate_side`、`lock_materials_to_object_space`、`route_by` | `animated-assets.md` §1–3 | [自检 + 对拍] |
| `rigcheck.py` | bpy | 枢轴证据与行程干涉：求值几何局部坐标、位置核对、世界材质、层级期望、允许接触、区间加密 | `pivot_report`、`sweep_interference`（自检在 `rigcheck_selftest.py`） | `animated-assets.md` §4 | [自检，含反向场景] |
| `decalsafe.py` | numpy | 镜像侧单侧内容门禁：8 连通、框门禁、跨图共享翻转中心、逐字节复核 | `components`、`gate_box`、`gate_rect`、`gate_image`、`resolve_centers`、`gate_target_alpha`、`apply_flips`、`verify_texture`、`flip_image` | `detail-maps.md` §3 | [自检 + 对拍] |
| `decalbake.py` | bpy | 把 MIRROR 烘成绕指定轴 180° 的真拷贝，并按参数校验计数/岛/外表面法线 | `bake_mirror_rotation` | `detail-maps.md` §3 | [自检 + 对拍] |
| `maskrender.py` | bpy | Workbench 平涂透明底三视 RGBA 掩膜 + 求值网格特征点 | `setup_workbench`、`add_ortho_camera`、`render_views`、`evaluated_points`、`feature_point`、`feature_points` | `detail-maps.md` §1 A，`fitting.md` §2e | [自检 + 对拍] |

### 原语的跨领域用例

| 原语 | 接口要点 | 屋面里的用例 | 别处的用例 |
|---|---|---|---|
| 支承查询 | 高程 / 法向 / 边界 / 剩余距离；来源可以是函数，也可以是多边形汤（numpy 射线，不依赖 Blender） | 屋面壳射线取瓦的高程（替掉公式外推后，檐口瓦接上了瓦当） | 车身、船壳、桌面、甲面 |
| 曲线网络 | 节点 + 边，每边带顶线和两侧外向；节点处斜接 / 圆滑，斜接附近剔站 | 正脊 → 戗脊分叉 | 管路、栏杆、家具框架、护手 |
| 沿网络放样 | 截面 = f(站点, 支承, 剩余距离)；站距下限、宽度限坡、端头收口；同拓扑环 | 当沟、盖脊、连檐板 | 线脚、门框、包边、焊缝、密封条 |
| 面上排布 | 起点沿边界等弧长 → 方向场推进 → 停止场（离网络的距离）；成组随机；按对称群镜像 | 瓦垄 | 鳞片、木板、砖、铆钉、甲片、键帽 |
| 实例与对称群 | 记录 (位置, 标架 = 轴 + 法向提示, 缩放, 变体)；抖动规格；对称群展开；Blender 侧通用点云 + GN | 椽、瓦、瓦当、滴水四角展开 | 车轮、椅腿、灯具阵列 |
| 叠层净距 | 弯曲支承上多层直杆：弦拱高差 + 横滚下棱 + 抖动 / 微弯余量 → 下层让位量 | 飞椽压檐椽 | 甲板压龙骨、面板压框架、层叠甲片 |
| 浮雕 | 平面轮廓（参数曲线 × 对称群）× 高度剖面（台地 / 距离场拱起）；同拓扑环 | 瓦当 | 团花、回纹、徽标、铭牌 |
| 折面板 | 折线截面绕支承；数值外扩系数；同 f / 相似截面保共面；射线净距二分求倾角 | — | 科幻护臂叠板、护片、腕甲；家具框板、机壳面板 |
| 剪影体 | 多视剪影切片 → 超椭圆截面放样；单视深度出方案族；主轴可为曲线（`bodies.silhouette_body`） | 套兽 / 脊饰（待做） | 吻兽、器物把手、载具外壳粗形 |
| 面上安装件 | 专设平折面 → 四角标架 → 占地内实测最高点落座；柔性面用面帧（`parts.face_frame / seat_offset / surface_seat`） | — | 铰座、凸台、铭牌、开关、带扣、门把手座、合页 |
| 支承体拟合 | 轴 + 两向尺寸曲线（两端 + 鼓包）从剪影宽度拟合（`profilefit.fit`）；直线规整的刚性件不用它 | 柱身收分 | 手臂、腿（肢体）、瓶腹、机身 |
| 小五金 / 型材 | 圆环、折角片、收分方杆（`parts.torus / angle_plate / tapered_bar`） | — | 吊环拉手、包角、角码、家具腿、桁杆 |

## 示例脚本

| 脚本 | 做什么 | 状态 |
|---|---|---|
| `examples/ref02_refit.py` | **案例脚本**：复现 `case-xiuxian.md` 阶段六那张拟合表（手取 14 点 → 去位姿 → 双拐点）。文件头的常数（`AX` / `GY` / `MMPX` / `XS`）与默认参考图都是那个案例的读数，只作写法参考；**换项目必须全部重量**，不要把这些数字当默认值 | [实测] |
| `examples/project_skeleton/` | **项目骨架**：`spec.py`（数值源字段模板，每行注明对应哪个 `gate/*.json`）+ `build.py`（读 spec、建最小件、挂一个枢轴）+ `README.md`（目录怎么放、冷启动命令）。全是示例值，**换项目必须全部重量** | [实测：`cold_check` pass、冷启动 exit 0、删字段 exit 1] |

## 领域包

| 脚本 | 做什么 | 状态 |
|---|---|---|
| `roofkit.py` | 中式翼角屋顶转角：刀锋族 / 真转角族（sag 连续），输出多边形汤与残差线。**范围**：只做**矩形平面的 90° 转角**（`plan_angle` ≠ 90° 直接 `NotImplementedError`）；不含歇山山花、博风、正脊收头——那几样按项目现写 | [实测] |

### 闸门要的三个审计键，各自由谁产出

`gate.py` 的 `check_accept` 要求 `accept.json` 的 `audits` 里三个键都是字符串 `"pass"`；三个键的来源此前没有写明，这里补齐。

| `audits` 键 | 谁来产出 | 写进 `accept.json` 的值 |
|---|---|---|
| `eval_audit` | `blender -b x.blend --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python scripts/eval_audit.py -- COL_A COL_B --out audit.json` | 逐对象判定后人工汇总的 `"pass" / "fail"` |
| `audit_objects` | 在 Blender 会话里 `r = eval_audit.audit_objects([...])`，读 `r["verdict"]` | `r["verdict"]`（`"pass" / "fail"`） |
| `audit_instances` | `blender -b x.blend --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python scripts/audit_instances.py -- 载体… --out out.json`（`--json` 现在也能用，是 `--out` 的别名） | `out.json` 的 `verdict` |

报告本体（对象数、各项计数、`bad_slots`、bbox）不塞进 `accept.json`，进工作记录；`accept.json` 那三个位置只放状态字符串。

## 项目里的参考写法

本机项目路径与逐项目录**不进通用篇**：每个案例的参考写法在各自的案例篇末节「项目里的参考写法」——`case-gauntlet.md`（叠层链、折面板放样、安装件落座、相机拟合）、`case-bracer.md`（只用原语层做薄片排布 / 包边 / 系带）、`case-xiuxian.md`（曲线拟合、方案族、屋面原语回归）。

那几节是**案例专用写法**（含该项目的路径与读数），只作参考，不是通用原语；案例篇本身随 skill 一起发布，但里面的项目路径只说明「当时放在哪」，不要照抄到新项目。没有这些文件时只看原理文档和原语即可。

## 还没抽的原语（下一个案例用到时再抽，带合成 selftest）

2026-11-21 已抽：面上安装件、回转件与开窗块、软件与小五金（`parts.py`），支承体拟合（`profilefit.py`），多视图联合相机（`multiview.py`），剪影体与浮雕板（`bodies.py`）。都只过了合成自测，下一个真实项目里用到时要记读数、改状态。

2026-11-30 S2-C 又补：贴图 SDF/贴花、锚点导出、装配/枢轴证据、镜像内容门禁与烘焙、剪影掩膜。仍未抽的项与边界见抽取工作的删减清单。

- 剪影体的曲线主轴（现在只支持直轴）。
- 支承体截面扭转 φ(v)、轴线弯曲（`fitting.md` §5 表示里有，`profilefit` 还没实现）。
- 浮雕的锐利轮廓版本（台地放样而不是高度场，避免锯齿）。
- 剪影项进多视图联合拟合（现在 `multiview` 只用特征点；剪影微调的参考写法见 `case-gauntlet.md`）。
- 履带 / 链条的闭合链排件已抽成 `arrange.loop_stations`（见上面「### 闭合链排件：履带、链条、传送带」一节）。`arrange.march` 是沿方向场逐步推进、不按弧长，别拿它排闭环。
