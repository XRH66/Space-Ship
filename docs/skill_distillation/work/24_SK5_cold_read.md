# SK5 冷读报告（DeepSeek 原文存档）

> 会话 session-5073edcd-9ae9-855e-95cf-3ff8931537e7，cwd 为空目录 `%TEMP%\coldread_sk5`。下面是执行方交回的原文，主控核对结论记在 ProjectStatus.md 与本文末尾。

```json
{"brief":"SK5","injected_files":["C:\\Users\\13179\\.dsh\\AGENTS.md","(session) dafeiyu_self_profile","(session) skill catalog"],"files_opened":34,"lines_read":3537,"steps":13,"selftests_run":8,"selftests_failed":0,"skill_dir_written":0,"stop_points":["开工对齐（§0）","检查点 A","检查点 B","检查点 C","检查点 D","方案族 / 歧义由用户定","E2/E3 附加环节是否做"],"blockers":2,"contradictions":3,"broken_refs":2,"project_leaks":4,"transfer_gaps":6}
```

# SK5 冷读报告

工作目录是空的临时目录（`C:\Users\13179\AppData\Local\Temp\coldread_sk5`）。全程只读 `C:\Users\13179\.dsh\skills\blender-reference-modeling\`；未打开 `X:\General-Project\` 下任何文件。

## 1. 注入文件与读取日志

### 1.1 会话启动时注入的指令文件

- **`C:\Users\13179\.dsh\AGENTS.md`**：DSH 全局工程执行协议 + 本机环境事实 + 宿主维护规则 + 用户约定。**其中有明显属于具体项目/本机的内容**：`wechat-agent/Handoffs/Handoff20261020DSH修复总结.md`、`X:/Backups/dsh-recovery-20261020-002034/`、DSH 插件 id/补丁脚本、`X:/Deskopt/DeepSeek Harness.lnk` 等。
- **避免方式**：只采用其中通用的工具选择、验证、汇报纪律；**没有打开它指向的任何项目文件、备份或宿主补丁**，也没有把其中的项目事实带进建模判断。建模结论只来自 skill 目录。
- 另外注入了 `dafeiyu_self_profile`（人设）和本会话技能目录（catalog），二者不是文件；`AGENTS.md` 是唯一实际注入的指令文件。

### 1.2 读取日志（按实际调用顺序，行数为实际读到的行）

| # | 文件 | 行数 | 为什么读 |
|---|---|---:|---|
| 1 | `SKILL.md` | 288 | 用 `skill` 工具加载入口；拿到阶段、检查点、文档索引 |
| 2 | `references/code-index.md` | 208 | 找脚本分组、自检命令、`arrange.loop_stations` 的履带专节 |
| 3 | `references/levels.md` | 188 | 构件树、八问、`gate/ident.json` 字段表 |
| 4 | `references/toolchain.md` | 190 | 执行通道、项目 `build.py` 的 import 写法、冷启动 |
| 5 | `references/animated-assets.md` | 83 | E1 层级、门/回转、材质坐标、`rigcheck` 证据 |
| 6 | `references/materials.md` | 103 | 成因分层、金属预设、黄色涂装钢改色 |
| 7 | `references/detail-maps.md` | 93 | 5b 五步、单侧内容与镜像门禁 |
| 8 | `references/fitting.md` | 156 | 相机、锚点链、多视图、停止口径 |
| 9 | `references/math-form.md` | 224 | 曲线性格、κ(s)、受控随机四条约束 |
| 10 | `references/geometry-math.md` | 132 | 截面/放样/叠层/安装件/小件原语 |
| 11 | `references/gn-patterns.md` | 59 | 构件库、实例化、GN 属性、性能 |
| 12 | `references/collab.md` | 151 | 停点、派活单、冻结与留痕 |
| 13 | `references/animation-delivery.md` | 63 | 检查点 D、打包、隔离重开、可复现 |
| 14 | `scripts/examples/project_skeleton/README.md` | 44 | 骨架目录、完整冷启动命令、约定 |
| 15 | `scripts/examples/project_skeleton/build.py` | 129 | `build.py` 的 import、枢轴、`expect` 写法 |
| 16 | `scripts/examples/project_skeleton/spec.py` | 95 | 数值源字段、`ANCHORS`、`expect()` |
| 17 | `references/blender-api.md` | 3 | 只读 1 行并用 grep 命中 #29/#30（退出码、bytecode） |
| 18 | `scripts/gate.py` | 250 | 头部 CLI + `check_ident` 全段 + `init/run` + 模板 |
| 19 | `scripts/cold_check.py` | 40 | CLI 与检查项 |
| 20 | `scripts/arrange.py` | 165 | 头部 + `loop_stations`/`group_noise`/`gap_scale` 精读 |
| 21 | `scripts/roofkit.py` | 55 | 头部两族、90° 限制、`build()` |
| 22 | `scripts/parts.py` | 40 | 面帧/落座/块/回转/铆钉函数表 |
| 23 | `scripts/instancing.py` | 40 | 记录、抖动、镜像、`points_to_blender` |
| 24 | `scripts/audit_instances.py` | 40 | 实例审计 CLI 与判据 |
| 25 | `scripts/rigcheck.py` | 40 | `pivot_report` / `sweep_interference` 签名 |
| 26 | `scripts/layered_material.py` | 290 | 头部 + 金属/朱漆预设 + `build` + 坐标换算段 |
| 27 | `scripts/detail_decal.py` | 40 | 文字、警示条、Logo 层函数表 |
| 28 | `scripts/decalsafe.py` | 40 | 镜像单侧门禁函数表 |
| 29 | `scripts/rigkit.py` | 45 | `add_pivot` 与装配原语 |
| 30 | `scripts/verify_packed.py` | 35 | 打包验真 CLI 与判据 |
| 31 | `scripts/texture_gate.py` | 35 | 通道契约门禁 CLI |
| 32 | `scripts/ref_trace.py` | 35 | `crop`/`trace`/`sympose` CLI |
| 33 | `references/scale-up.md` | 87 | 4a 标杆件、4c 铺开、批次、反同质化 |
| 34 | `references/case-xiuxian.md` | 51 | 只补读斗拱一件→实例化、瓦垄重排两段 |

合计约 **3537 行**。`grep` 只用于定位行号，不计入行数；没有通读全部脚本，按任务要求按需读。

## 2. 我理解的结构

### 2.1 入口

`SKILL.md` 是唯一入口，也是路由器：先讲“管什么/不管什么”、七条总原则、`0 → 1 → 1b ⇒ A → 2 → 3 → 4a → 4b ⇒ B → 4c → E1 → 5 ⇒ C → 5b → 6 → 7 ⇒ D → 8` 的流程，再把每一步的细节指向 `references/`。它本身只给到“阶段、判据、检查点、何时回退”这一层，不给字段级 schema、函数签名和逐条命令。

### 2.2 reference 分组

- **流程与判据**：`levels.md`（构件树、八问、L0–L4、`gate/ident.json` 字段）、`fitting.md`（相机、锚点、多视图、停止线）、`math-form.md`（曲线性格、方案族、受控随机）、`geometry-math.md`（截面、放样、叠层、安装件、小件）、`gn-patterns.md`（构件库、活修改器、GN 属性、散布）、`pitfalls.md`、`research.md`、`blender-api.md`。
- **生产阶段**：`scale-up.md`（4a/4b/4c）、`materials.md`（材质）、`detail-maps.md`（5b）、`animated-assets.md`（E1）。
- **交付与协作**：`animation-delivery.md`（E3 + D）、`collab.md`（停点与派单）、`toolchain.md`（通道与长会话）；`lighting-env.md` 是 E2 附加环节。
- **代码索引**：`code-index.md` 是脚本目录 + 自检命令表 + 闭合链排件专节。
- **案例**：`case-xiuxian.md`、`case-bracer.md`、`case-gauntlet.md`、`case-spaceship.md`，案例专用写法不应当作通用规则。

### 2.3 scripts 分组

- **方法层**：`gate.py`、`ref_trace.py`、`formkit.py`、`multiview.py`、`profilefit.py`、`camkit.py`、`refcalib.py`、`scanstruct.py`、`silhouette_iou.py`、`preview.py`、`variants.py`、`polys_bpy.py`、`eval_audit.py`、`audit_instances.py`、`cold_check.py`、`texture_gate.py`、`verify_packed.py`、`shot_rig.py`、`layered_material.py`。
- **几何原语层**：`support.py`、`facets.py`、`sweep.py`、`arrange.py`、`instancing.py`、`parts.py`、`bodies.py`、`primitives_selftest.py`。
- **S2 补充原语**：`poly2d.py`、`polyline.py`、`meshbuild.py`、`prims.py`、`sectionkit.py`、`detailgen.py`、`build_bpy.py`、`boolops.py`、`meshquery.py`、`detail_tex.py`、`detail_decal.py`、`anchor_export.py`、`rigkit.py`、`rigcheck.py`、`decalsafe.py`、`decalbake.py`、`maskrender.py`。
- **领域包**：`roofkit.py`（中式翼角屋顶转角，纯 numpy 多边形汤）。
- **示例**：`examples/ref02_refit.py`、`examples/project_skeleton/`。

### 2.4 哪些内容 `SKILL.md` 就能知道

阶段顺序、A–D 检查点、`gate.py` 的四个步骤名、“会不会动在 0 定”“会动就在 4c 后、5 前做”、5b 有可读标识必做、材质按成因分层、可动件用物体空间、交付要打包/隔离重开/可复现、文档索引。也就是说：**知道“该做什么、什么时候停、去哪找”**。

### 2.5 哪些必须跳 reference

- `gate/ident.json` 的字段与 role/八问/conform/section 的具体取值：必须看 `levels.md` §1c 和 `gate.py`。
- 每条自检的准确命令、哪些脚本没有自检：必须看 `code-index.md` §“怎么跑自检”。
- 项目 `build.py` 如何 import skill 脚本、`SKILL_SCRIPTS` 插到 `sys.path[0]`：必须看 `toolchain.md`。
- 门/回转/串联机构的父级与 `expect` 子树：必须看 `animated-assets.md` §1/§4。
- 黄色涂装钢怎么改色：必须看 `materials.md` §金属。
- 两侧文字不同怎么投：必须看 `detail-maps.md` §3。
- 履带闭合等距排件：必须看 `code-index.md` 的“闭合链排件”专节 + `arrange.loop_stations`。
- 冷启动完整命令与骨架：必须看 `examples/project_skeleton/README.md`。

## 3. 流程预演（13 步）

> 每一步的“停/问”都按 `SKILL.md:68` 与 `collab.md:16-25`：开工对齐一次 + A/B/C/D 四个检查点阻塞；阶段内自检、闸门、审计、回代自己做，不每步问“继续吗”。

### 步骤 0：开工前
- **读**：`SKILL.md` §0（71–82）、`toolchain.md` 的“无头 / 主 GUI”与“从项目脚本 import”（23–68）、`code-index.md` 的自检表（7–49）。
- **做**：列插件/Blender 版本，跑 selftest；决定无头副本还是主 GUI 租约；建 `spec.py` / `build.py` 骨架；**问清会不会动**（`SKILL.md:76`）。
- **产出**：通道决定、spec 骨架、自检记录。
- **停**：开工对齐 3–5 行；问：动不动、交付形式（`.blend`）、参考图各管哪个维度、是否需要动画/灯光（E2/E3）。

### 步骤 1：识别（拆件 + 八问 + 锚点）
- **读**：`levels.md` §0/§1/§1c；`ref_trace.py` 头部。
- **做**：`python -B <skill>/scripts/gate.py init <项目>` 生成 `gate/`；`ref_trace.py crop --roi ... --out ...` 给每个叶节点切局部放大图；`ref_trace.py trace/sympose` 量剪影与去位姿；有插件可用 `img_digest`/`img_probe`。
- **挖掘机树**：`root` → 履带底盘（履带板、驱动轮/引导轮/支重轮、机架）→ 回转上车（机棚、配重、驾驶室、动臂铰座）→ 工作装置（动臂、斗杆、铲斗、液压缸）。按 `levels.md:41-42`，**臂杆/箱体/桁架是 part，不是 support**；这台机器基本没有需要剪影拟合的 support 节点（除非把驾驶室曲面壳单列）。
- **产出**：`ident.json`（参考清点、视图表、歧义、树、八问、证据图）+ 锚点声明；`gate.py ident <项目>` 过闸。
- **注意**：`SKILL.md:102` 说 ident 闸要“锚点声明齐全”，但 `levels.md` §1c 和 `gate.py` 都没有 `anchors` 字段（见卡点 B2/C1）。

### 步骤 1b + 检查点 A
- **读**：`SKILL.md` §1b；`fitting.md` §0 的粗模口径。
- **做**：L0/L1 方盒/折线截面粗模；`preview.ortho` 平涂 → `silhouette_iou.compare`；正/侧/俯三视分别对；照片 3/4 只做目测并排，不强行同机位 IoU。
- **产出**：粗模对比图、叠图、`selfcheck.json`；`gate.py selfcheck`（会先重查 ident）。
- **停**：**检查点 A**，给用户看构件树/分件图/面型/截面/通透/跟形结论/放大图/粗模对比/锚点。用户 ok 后才进定级。
- **回退**：改了树 → 重跑 `gate.py ident`；粗模剪影不对 → 回 §1 八问⑦⑧。

### 步骤 2：定级
- **读**：`levels.md` §2。
- **做**：逐叶节点定 L0–L4 / skip，写 `skip_why`；规则件（履带板、螺栓组、警示贴）通常直接 L3；不确定的深度结构进歧义清单。
- **产出**：更新后的 `ident.json`，重过 `gate.py ident`。

### 步骤 3：拟合
- **读**：`fitting.md`（相机、锚点链、多视图）、`math-form.md`（曲线）。
- **做**：正交三视用 `OrthoView`/像素 mm 比；3/4 照片用 `camkit.Pinhole`/`multiview.joint_fit`；每个形参写“值 + 来源 + 误差 + 回代图”进 `measure.json`；`gate.py measure`。
- **停/问**：单视图定不了的深度结构（例如斗杆截面是折面还是曲面）出 2–3 个方案族（`math-form.md` 3.7），由用户定，不自己平均。
- **回退**：剪影与特征点打架 → 回 §1/§4b 查造型，不调权重。

### 步骤 4a：标杆件到材质级
- **读**：`SKILL.md` §4a、`scale-up.md` §1、`geometry-math.md` §2/§7、`parts.py` 函数表。
- **选件**：选结构最有代表性、接口最多的那件——挖掘机选**动臂**（串联铰点 + 液压缸座 + 截面变化），不是最好做的履带板；履带板另做“重复件模板”。
- **做**：先做一件到几何 + 材质 + 镜像/装配后状态三样都过；产出代码架构模板、派活单范式、冻结清单；材料验收两次（单件、镜像/装配后）。
- **停**：不单独停；等 4b 的检查点 B 一起看。

### 步骤 4b + 检查点 B
- **读**：`SKILL.md` §4b；`gate.py` 的 `check_accept`。
- **做**：每个有特征的件出特写，与参考局部**并排**；同机位 RGB + alpha 三联图；`silhouette_iou.compare`；`gate.py accept` 要求每个 mount 节点逐件对照、差异清单、三项审计 pass。
- **停**：**检查点 B**，给对比图、分件图（按构件类上色）、关键件特写、IoU 与审计数字、差异清单。
- **回退**：总览对上但单件不像 → 回 4b→4a；IoU 过线但零件缺失 → 4b 逐件对照；族参数不对 → §3。

### 步骤 4c：铺开
- **读**：`scale-up.md` §3。
- **做**：接口冻结（谁坐谁、让多少、嵌入深度、穿插白名单）写进 spec；每批 4–6 件，空间/写作用域不相交；跑通首件再并发；每批合龙 + 审计 + 送显；白模/标准/变体分开封。
- **产出**：全部静态件、批次记录、接口表。

### 步骤 E1：可动装配（这台挖掘机的核心）
- **读**：`animated-assets.md` 全篇；`rigkit.py` / `rigcheck.py`。
- **层级**：
  - `root → PIV_SLEW(Z) → PIV_BOOM(Y) → PIV_STICK(Y) → PIV_BUCKET(Y)`，用 `rigkit.add_pivot(name, location, axis, parent=...)` 逐级父化（`animated-assets.md:17`）。
  - 驾驶室门的铰链枢轴 `PIV_DOOR` 挂在 **`PIV_SLEW`** 下，不是根、也不是机棚的某个件（`animated-assets.md:17/20`）：门与机棚没有载荷关系，但会随上车一起回转；挂根的话车一转门留在原地。
  - 机棚、配重、发动机罩都挂 `PIV_SLEW`；履带底盘/机架挂根（不动）。
  - 材质坐标：**父链上有枢轴的件一律物体空间**（`TexCoord.Object/Normal`），包括自己不动但随上车回转的机棚和配重；判据就是“父链上有没有枢轴”（`animated-assets.md:25-27`、`materials.md:26`）。
- **证明建对**：
  - `spec.expect()` 生成 `{枢轴名: 整棵子树的网格}`（`spec.py:79-95`；`animated-assets.md:49-64`）。
  - `rigcheck.pivot_report(root, 15.0, expect=expect)`：检查层级路径、轴向、`location_error`、后代求值几何局部坐标不变、非后代世界零位移、`world` 材质名单、`missing/unexpected`。
  - `rigcheck.sweep_interference(pivot, lo_deg, hi_deg, steps=24, allow=..., refine=True)`：查动臂/斗杆/铲斗行程干涉、门开合、回转扫掠。
- **产出**：`pivot_report` JSON、干涉报告、层级表；`build.py` 打印 `BUILD_OK ... rig=pass`。

### 步骤 5 + 检查点 C：材质
- **读**：`materials.md` 全篇；`layered_material.py` 的 `build` 与预设。
- **做**：按功能分档（涂装钢、裸钢、铸件、橡胶/玻璃、贴花），不要一个材质走全资产；黄色涂装钢从 `metal_painted` 起步（见下）；三个尺度带（大/中/小）都要有内容；所有父链有枢轴的件用物体空间。
- **停**：**检查点 C**，给材质版与参考局部/同机位并排、三个尺度带特写、旋转 30–45° 零漂移证据。

### 步骤 5b：几何对齐细节贴图
- **读**：`detail-maps.md` §0–§3；`detail_decal.py`、`decalsafe.py`、`texture_gate.py`。
- **做**：几何冻结 → A 锚点导出（`anchor_export.collect_polys/draw_guide`）→ B 贴图/浮雕（`detail_tex`）→ B' 贴花（`detail_decal.tracked_text/fitted_text/hazard_strip`）→ C 通道契约（`Channel/compose_rgb`）→ D `texture_gate.py` → E 物体空间投影 + 朝外法线遮罩 + `pack()`。
- **两侧文字不同**：走 `detail-maps.md:64` 第三种情况——**两侧各做一层独立投影**，各自的锚点表与贴图，**不走镜像**；镜像会把浮雕/分缝/磨损位置也翻过去。两侧各出 1 张 1:1 近距离图，确认可读且无反字（`:71`）。只有“两侧内容一样但镜像反字”才用 `decalsafe`/`decalbake`（`:63`、`:73`）。

### 步骤 6：验收
- **做**：
  1. `eval_audit.py` 审求值后几何（非流形、退化、自交、法线）。
  2. `audit_instances.py` 查实例/对象干涉（履带板、螺栓组、阵列件），设计接触写白名单。
  3. `python -B <skill>/scripts/cold_check.py <项目>` 做静态检查（语法、未定义名、重复顶层函数、同目录兄弟 import）。
  4. 全新无头进程冷构建（完整命令见下）。
  5. `shot_rig.render_shots` 出总览 + 每类构件特写 + 接口特写。
- **回执**：先读 `degraded/skipped`，不等于 pass。

### 步骤 7 + 检查点 D：交付
- **做**：对象归位到前缀集合；清临时件；原点在接口中心、apply scale、法线朝外；`verify_packed.py --check` 查贴图内嵌/外部库/像素比；新进程 `--factory-startup` 隔离重开，对象/网格/贴图/库/动画通道数一致；交付文档每个数字绑定“可重跑命令 + 计数/哈希”；用当前源码从零冷重建一次比对。
- **停**：**检查点 D**，给交付清单 + 可复现声明。E2/E3 只在 D 之后由用户选择。

### 3.1 关键点（函数/命令级）

**动臂 → 斗杆 → 铲斗**
- `rigkit.add_pivot("PIV_BOOM", mm(loc), "Y", parent=root, range_deg=...)`；`PIV_STICK` 的 `parent="PIV_BOOM"`；`PIV_BUCKET` 的 `parent="PIV_STICK"`。
- 证明：`rigcheck.pivot_report(root, 15.0, expect={"PIV_BOOM":["BOOM_CORE","BOOM_SHELL","STICK","BUCKET"], ...})`，`expect` 必须列**整棵子树**；只写自己那级会把下级判成 `unexpected`（`animated-assets.md:49-64`）。再加 `sweep_interference` 查行程。

**驾驶室门 / 上车回转 / 机棚与配重**
- 门铰链枢轴父级 = `PIV_SLEW`；`PIV_SLEW` 父级 = `root`。理由：运动链，不是载荷链；门与机棚无载荷关系但共享回转（`animated-assets.md:17-20`）。
- 机棚、配重材质用**物体空间**，判据是父链上有 `PIV_SLEW`；旋转 30–45° 贴花/旧化零漂移（`animated-assets.md:25-28`、`materials.md:26-30`）。

**履带板沿闭合履带等距排**
- B = 驱动轮、引导轮、支重轮的外包络：每轮半径 + 板厚/2，相邻圆求外公切线，切点间连直线，圆上沿外侧取圆弧（`code-index.md:105-124`）。
- `arrange.loop_stations(B, nominal_pitch, phase=0.5)` → `(stations, pitch, n)`；`n = round(L / nominal_pitch)`，`pitch = L / n`，所以**首尾刚好接上**；不能按索引等分（`arrange.py:58-93`，`code-index.md:101`）。
- 每块板按站点的 `(p, t, s)` 做标架；注意弧长沿中性线、转弯处内外侧长度差、最小转弯半径、链轮齿形抬升（`code-index.md:102`）。

**履带板螺栓 / 配重块螺栓的节点**
- 按组：一圈法兰螺栓、一排铆钉、一列卡箍算**一个 mount 节点**（`levels.md:53`）；组内规格一致。
- 重复件上的紧固件跟着**原型件**走：一整圈履带板共用一个原型节点，实例展开不新增节点；逐件对照按原型交一组，另加一张随机 3 个实例的抽查图（`levels.md:56-59`）。配重块若为实例，同样处理；若规格不同（特殊板），单独成原型节点。
- 几何用 `parts.face_frame` + `seat_offset`/`surface_seat` 落座，`parts.rivet`/`parts.lathe`/`detailgen.hex_head` 出螺栓头（`geometry-math.md:91-101`、`code-index.md:137`）。

**黄色涂装钢**
- 起步：`layered_material.build("metal_painted", "M_BoomPaint", paint=LM._s2l((0.85, 0.62, 0.10)))`（示例值，按参考取色；线性 RGB）（`materials.md:74-79`）。
- 不改预设本体，不动 `METAL_DECL`；金属度/粗糙度沿用 `metal_painted` 的漆层 0 → 剥漆处 1.0、粗糙度 0.20–0.72；油污主要动粗糙度（`materials.md:59-85`）。
- 颜色是 sRGB 时先 `_s2l`；示例黄不是品牌工程黄。

**两侧文字不同**
- 不用镜像；两侧各一层独立投影，各自锚点表 + 贴图（`detail-maps.md:64`）。
- 门禁：两侧各 1 张 1:1 近图，确认可读、无反字（`:71`）；`decalsafe`/`decalbake` 只用于“镜像后反字”的同内容场景（`:63`、`:73`）。

**`build.py` 怎么 import skill 脚本**
```python
import os, sys
sys.dont_write_bytecode = True          # 必须在 sys.path.insert 之前
SKILL_SCRIPTS = os.environ["SKILL_SCRIPTS"]  # 或 -- --skill-scripts <路径>
sys.path.insert(0, SKILL_SCRIPTS)
import rigkit, rigcheck, layered_material
```
（`toolchain.md:52-68`；骨架 `build.py:42-52` 用 `_skill_scripts(sys.argv)` 同时支持 `-- --skill-scripts` 与环境变量。）

**无头冷启动完整命令**
```powershell
python -B "<skill>/scripts/cold_check.py" "<项目目录>"
& "<blender>" --background --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python "<项目目录>/build.py" -- --skill-scripts "<skill>/scripts"
```
判据：`COLD_CHECK pass`；`BUILD_OK objects=N pivots=M rig=pass` 且退出码 0（`project_skeleton/README.md:29-36`）。
**构建前静态检查**：`cold_check.py`，查语法、未定义名、同模块重复顶层函数、同目录兄弟模块 import/`__all__`；它**不能替代**冷启动构建（`code-index.md:69`、`cold_check.py:1-18`）。

### 3.2 停点、问什么、回退

| 停点 | 问什么 / 给什么 | 依据 |
|---|---|---|
| 开工对齐 | 会不会动、交付形式、参考权威维度、是否要 E2/E3 | `SKILL.md:68`、`:76` |
| A | 构件树/分件图/面型/截面/通透/跟形/放大图/粗模/锚点 | `SKILL.md:105-114` |
| B | 对比图/分件图/特写/IoU/差异清单 | `SKILL.md:175-181` |
| C | 材质版/三尺度带/旋转零漂移 | `SKILL.md:198-206` |
| D | 交付清单/打包/隔离重开/可复现声明 | `SKILL.md:224-231` |
| 方案族 | 单视图定不了的深度结构，由用户选，不平均 | `math-form.md:162-171` |
| 附加环节 | E2 灯光环境、E3 动画成片做不做 | `SKILL.md:49`、`animation-delivery.md:3` |

| 症状 | 回哪 |
|---|---|
| 审计全过但看着是另一种东西 | §1 八问⑦⑧、§1b |
| 剪影对上、单件不像 | §4b → §4a |
| IoU 过线但缺件 | §4b 逐件对照 |
| 剪影和特征点要求的相机打架 | §1 / §3，不调权重 |
| 叠层互穿 | `geometry-math.md` §6 |
| 镜像侧贴图消失/反字 | 5b、`animated-assets.md` §2–3 |
| 重建结果与成品不一致 | §7 检查点 D |

## 4. 工具试用

工作目录均为 skill 根目录；纯 Python 用 `-B`，Blender 用 `--python-expr "import sys; sys.dont_write_bytecode=True"` 放在 `--python` 之前。

| # | 命令 | 命令来源 | 结果 |
|---|---|---|---|
| 1 | `python -B scripts/primitives_selftest.py --quick` | `code-index.md:5`、`:27` | **通过**：support/sweep/arrange/instancing/facets/parts/bodies/multiview 全 ok，末尾 `scene ok {...}` |
| 2 | `python -B scripts/cold_check.py --selftest` | `code-index.md:69`（`cold_check.py:4` 同） | **通过**：`[self-test] cold_check: 17/17 pass` |
| 3 | `python -B scripts/gate.py --selftest` | `code-index.md:22`（`gate.py:9` 同） | **通过**：`gate selftest ok...`，exit 0 |
| 4 | `python -B scripts/arrange.py --selftest` | `code-index.md:22` | **通过**：闭合链 `n=46 pitch=80.094` 等，exit 0 |
| 5 | `python -B scripts/roofkit.py --selftest` | `code-index.md:22` | **通过**：真转角三档 sag 单调、椽扇净距、刀锋族两档，exit 0 |
| 6 | `& "X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe" -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python scripts/rigcheck_selftest.py` | `code-index.md:29` | **通过**：`self-test: 21/21 pass` |
| 7 | `& "<blender>" -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python scripts/layered_material.py -- --selftest` | `code-index.md:23`、`materials.md:6` | **通过**：`metal_bare/metal_painted/metal_anodized` 3 个预设 ok |
| 8 | `python -B scripts/verify_packed.py --selftest` | `scripts/verify_packed.py:9`（注意：`code-index.md:23` 把它列在 bpy 通道） | **通过**：`SELFTEST 7/7`（纯 Python 即可跑，见卡点 C2） |

- **失败**：0。
- **跑不起来**：0。
- **跑完后 skill 目录**：文件数初末均为 **72**；`**/*.pyc`、`**/__pycache__` 均为 **0**。没有新文件，也没有残留缓存。自检脚本只在各自临时目录里活动，未在 skill 目录写盘。

## 5. 卡点

| 编号 | 位置 | 问题 | 严重度 |
|---|---|---|---|
| B1 | `SKILL.md:220`、`toolchain.md:47`、`build.py:36-38`、`README.md:31` | `SKILL.md`/`toolchain.md` 给的冷启动命令是 `--python build.py`，没有 `-- --skill-scripts`；骨架 `build.py` 在既无 `--skill-scripts` 又无 `SKILL_SCRIPTS` 时 `SystemExit`。照 SKILL 的命令直接跑骨架会失败；README 才有完整命令 | **高** |
| B2 | `SKILL.md:102`、`levels.md:99-123`、`gate.py:68-76`/`148-270`、`spec.py:19` | SKILL 说 `gate/ident.json` 要“锚点声明齐全”，但 `levels.md` §1c 字段表和 `gate.py` 模板/校验都没有 `anchors`；`spec.py` 却写“→ gate/ident.json 的 anchors”。锚点声明没有 schema、没有闸门 | **高** |
| B3 | `spec.py:52-56`、`build.py:93-104` | 骨架 `MATERIALS` 的值是 `layered_material` 预设名，但 `build.py` 只按 key 建空材质（`materials.new("M_"+slot)`），从不 import/调用 `layered_material.build`。照骨架复制会得到无节点材质 | **中** |
| C1 | `SKILL.md:102` vs `levels.md:99-123`/`gate.py:148-270` | 同 B2 的口径冲突：SKILL 说锚点属于 ident 闸，字段表与校验器没有 | **高** |
| C2 | `code-index.md:23` vs `verify_packed.py:9` | 表里把 `verify_packed.py --selftest` 归到 bpy 通道；脚本 docstring 写 `python -B verify_packed.py --selftest`，实测纯 Python `7/7` 通过 | **中** |
| C3 | `materials.md:11` vs `layered_material.py:435` | 通用叠层第 1 条要求“底色 + 逐件色差（Object Info → Random）”，但 `lacquer` 用 `coord(inst=False)`，既不按 Random 平移纹理也不 `inst_tint`；朱漆预设没有逐件色差。复用到一排斗拱时会同色 | **中** |
| R1 | `layered_material.py:6` | docstring 说“见 `METAL_SPEC` 的 source”，但 `METAL_SPEC`（:149）没有 `source` 键；来源实际在 `METAL_SOURCE`（:140） | **低** |
| R2 | `layered_material.py:150` vs `:136`/`:635` | `METAL_SPEC["metal_bare"]["metallic"]=(0.95,1.00)`，`METAL_DECL` 是 `(1.00,1.00)`，`metal_bare()` 实际写 `Metallic=1.0`；元数据陈旧但 selftest 不查 `METAL_SPEC` | **低** |
| L1 | `animated-assets.md:27` | “一路到根都没有枢轴时，世界空间与物体空间等价”——只有对象变换是单位矩阵时才成立；件原点在接口中心时两者差一个平移，贴图会随对象位置偏移（不影响有枢轴件的结论） | **低** |
| L2 | `code-index.md:124` | 写“读数（一次性验收探针，**不随 skill 发布**）”，但这段读数和 320/260/210/180 的轮半径就在随 skill 发布的文件里；措辞自相矛盾 | **低** |
| L3 | `spec.py:14-17` vs `gate.py:156-158` | `spec.REFS` 是 dict 列表（id/path/use/authority），`gate.py` 的 `refs` 只接受字符串路径；若把 spec.REFS 原样填进 ident.json，会报“refs 为空”。注释说“→ ident.json 的 refs / views”，但没有说明要拆/转格式 | **低** |
| L4 | `detail-maps.md:34` vs `SKILL.md:62` | 纯文字/颜色贴花“走 sRGB + alpha，不进通道打包器”，所以 5b 的 C/D 对纯文字可写 n/a；但 SKILL 流程表把 5b 概括成“锚点 → 生成 → 通道门禁 → 挂载”，容易让人以为 C/D 必做。匾额这类场景需要自己判断 | **低** |

> 说明：B2 同时是“口径冲突（C1）”和“指向缺项（R1 类）”；B3 不阻断构建，但会让材质静默丢失，故列在卡点而非 blocker 计数。`blockers` 计 2（B1、B2），`contradictions` 计 3（C1–C3），`broken_refs` 计 2（锚点字段、`METAL_SPEC`）。

**读不懂 / 不知道下一步的地方**：
- 锚点到底写进 `ident.json` 的哪个键、什么结构，没有模板也没有字段表；我只能在 `spec.py` 看到 `ANCHORS` 的形状，无法确认闸门是否接受。
- 5b 对“纯文字贴花”是否必须走 C/D 没有一句话说死；`detail-maps.md:34` 暗示可以不走，但 `SKILL.md:62` 的概括会让人误以为必走。
- 骨架的 `MATERIALS` 与 `build.py` 脱节：不知道是“示例故意不接材质”，还是漏了。

## 6. 项目残留（通用篇，排除 `case-*.md`）

没有发现绝对路径、机器名或具体项目名；`toolchain.md:17` 的端口/路径明确标注“作者本机的示例”，`toolchain.md:142` 明确说项目清单放案例篇——这两处按题意不计，但注明是“作者本机 / 案例篇”标注。

发现的是**具体项目的实测读数**（未标“示例”，但多数注明“见 case-xxx”）：

| # | 位置 | 内容 | 性质 |
|---|---|---|---|
| 1 | `code-index.md:88` | “133 片实例 0 对”“与原版逐字节相同” | 案例读数，放在通用“回归”段 |
| 2 | `code-index.md:124` | 轮半径 320/260/210/180；偏差 2.0e-13 mm；offset_path 偏差 421.5 mm | 一次性探针读数，却写在发布文件里 |
| 3 | `gn-patterns.md:57-58` | 构建从 8 s 涨到 15–21 s；原网格 5 万、求值后约 38 万 | 具体项目性能读数 |
| 4 | `math-form.md:63` | 手取 14 点与密集取点误差差 4 倍 | 具体项目拟合读数 |

`code-index.md:190`、`levels.md:7` 等提到 `case-xiuxian.md`/`case-gauntlet.md` 的是**文档引用**，不是项目名泄漏；`code-index.md:194` 还明确写了“本机项目路径不进通用篇”。

## 7. 迁移题：单檐歇山顶四角木亭

> 依据：不重读已读文件，按需补了 `roofkit.py` 头部、`case-xiuxian.md` 两段、`instancing/audit_instances` 头部。

### 7.1 哪些主线环节可以跳过 / 写 n/a

- **E1 可动装配整节可跳过**：`SKILL.md:46-47` 说“会不会动在 0 定；会动才在 4c 后、5 前做”；`animated-assets.md:9-11` 明确“不会动就不建空物体、不做枢轴”。亭子不动 → 不建 `PIV_*`、不做 `add_pivot`。
- **枢轴证据 / 行程干涉写 n/a**：`animated-assets.md:47` 说纯静态资产写 `n/a`，不要生成空报告；`animation-delivery.md:32` 说纯静态没有枢轴，写 `n/a`，不要用空 JSON 冒充证据。
- **5 材质里的“可动件坐标”子项可写 n/a**：`animated-assets.md:27` 说父链无枢轴时世界空间与物体空间等价（严格说需对象变换为单位矩阵，见 L1）；`materials.md:26` 同。材质分层本身不能跳。
- **E2/E3 本来就可选**：`SKILL.md:49`、`animation-delivery.md:3`。
- **不能跳的**：5b 不能跳，因为匾额有可读文字（`detail-maps.md:7`：“有可读文字/编号/警示贴时必做，不是可选”）；`gate.py accept` 的三项审计也不能因为“不动”就免（`gate.py:329-397`、`code-index.md:180-190`），只是 `audit_instances` 只对需要审的阵列件用。
- **4c 不必跳，但可缩成“单总成 + 重复件批次”**：`scale-up.md:3-4` 的适用条件是“多总成/件数超过一轮能审完”；亭子仍有瓦垄、斗拱、椽等重复件，批次规则仍有用。

### 7.2 瓦垄与檐口起翘：沿什么曲线排、节奏和随机从哪来

- **瓦垄沿什么排**：`arrange.py:8-16` 的模型是“起点沿边界等距 → 按方向场推进 → 碰到停止条件就停”。瓦垄的起点沿**檐口边界折线** `B` 用 `starts_along(B, pitch, phase)`；每垄用 `march(p0, d, step, stop)` 沿屋面**坡向方向场**往下/往上推进；停止条件用 `dist_to_polyline`/`ray_polyline` 对正脊、当沟、屋面边界。`code-index.md:157` 明确把“瓦垄”列为这套面上排布的原语用例。
- **檐口起翘沿什么曲线**：`roofkit.py:6-11` 给两族（刀锋 / 真转角），`sag` 连续控制山面檐高；`TRUE_KEYS` 里的 `sag` 就是起翘节奏的连续参数。单条檐口线的“性格”用 `math-form.md:35` 的 κ(s) 分段（缓 → 起势 → 回收 → 收头），`formkit.kappa_curve` 积分出线，`fair_kappa` 按 σ 顺滑；不能用 `z=a|x|^p` 这种曲率单调的幂函数（`math-form.md:35` 明说会“越来越翘”，没有节奏）。
- **节奏与可控随机**：
  - 节奏：κ(s) 分段 + `fair_kappa(segs, σ)`；σ 下限由构造（等厚带自交、椽尾交叉）定，上限由“别把转折摊平”定（`math-form.md:136-145`）。
  - 瓦垄疏密：`gap_scale(S, nominal)` 按两侧邻距缩放件宽，翼角扇开处自然变宽/变窄（`arrange.py:156-162`）。
  - 成组随机：`arrange.group_noise(n, size, amp, seed)`：每 size 个一组共享偏移，再叠 20% 组内抖动（`arrange.py:150-153`）；单件再走 `instancing.jitter(recs, seed, dp, drot, dscl)`。
  - 四条约束：种子可复现、振幅写 spec、多尺度、接触面/对位点不动、均值为 0（`math-form.md:180-188`）。

### 7.3 斗拱成组复用：怎么建实例、怎么审计实例

- **建实例**：`gn-patterns.md:5-8` 的构件库套路——每类构件做 N 个带种子的变体，放进排除渲染的 kit 集合，集合内对象顺序 = 实例索引；排布算成 `(位置, 旋转, 缩放, 变体号)` 记录，写成点云属性，Geometry Nodes 的 `Instance on Points` 按索引取件。
- **代码**：`instancing.record(p, Y, Zhint, ...)` 出记录；`instancing.rotate_n(recs, 4, center)` 做四角对称展开；`translate`/`mirror` 做阵列/镜像；`points_to_blender(recs, name, coll)` 建点网格 + `rot/scl/var` 属性；`instancer_bpy(points_ob, kit_coll)` 建 GN 实例器（`instancing.py:57/74/90/104/126/143`）。
- **一朵斗拱**：按 `case-xiuxian.md:43` 的做法“一件做好 → 实例化”；一朵由斗、栱、昂等制式件组成，先把一朵做成 kit（或一朵一个嵌套 collection），再按开间/转角排布。四角亭可用 `rotate_n(recs, 4, center)` 做四面对称；对称在结构层，随机只在单件层（`gn-patterns.md:8`）。
- **审计实例**：`audit_instances.py:5-13` 的 CLI：
  ```powershell
  blender -b file.blend --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python scripts/audit_instances.py -- 载体A 载体B … --out out.json
  ```
  它按 depsgraph 展开实例为世界坐标 BVH，包围盒预筛后两两求交；`--objects` 是对象模式。**只审“本不该相交”的件**；设计上搭接/叠压的斗拱不要放进去，否则全是假阳性（`audit_instances.py:12`）。实例源件本身用 `eval_audit.py` 审；`gate.py accept` 的 `audits.audit_instances` 写 `out.json` 的 `verdict`（`code-index.md:188`）。

### 7.4 朱红油饰：从哪起步、和黄色涂装钢共用/不共用什么

- **起步**：`layered_material.build("lacquer", "M_Lacquer", col=..., faded=..., ...)`；预设 `MT_LACQUER` 在 `layered_material.py:56`，`lacquer()` 在 `:432-453`，`materials.md:53` 标 [已验证] 的“朱漆：褪色斑 + 竖向雨痕 + Voronoi 龟裂 + 剥落露灰白地仗”。颜色是线性 RGB；sRGB 先 `_s2l`。
- **共用**：同一个 `SB` 节点构造器；Object 空间坐标（`coord`）；同一套叠层顺序（底色 → 逐件色差 → 大尺度斑驳 → 结构纹理 → 风化 → 缝脏/AO → 棱损 → 粗糙度/凹凸同源，`materials.md:9-22`、`:83`）；`build(kind, name, **overrides)` API；`_s2l`；AO 棱损、`grime`、两级 Bump。
- **不共用**：金属度——朱漆是电介质（无 `Metallic` 输出），`metal_painted` 是漆层 0 → 剥漆处 1.0；剥落目标——朱漆露“灰白地仗”，涂装钢露铁；底材与预设参数——`lacquer` 有 `faded`/`craq`/`ground`，金属有 `paint`/`metal`/`chip_edge`；`METAL_DECL` 不适用。**注意**：`lacquer` 用 `coord(inst=False)`（`:435`），没有逐件色差；斗拱成排复用时需要项目里另加 `Object Info → Random` 或改预设（见迁移缺口 G4）。

### 7.5 匾额只在正面：走 5b 哪几步、哪几步可跳

- **走**：`detail-maps.md:20-29` 的 A → B' → E 是核心：
  - **A 锚点导出**：几何冻结后，`anchor_export.collect_polys(objs, projection)` + `draw_guide` 出匾额位置/尺寸锚点与 1:1 线框底图；
  - **B' 贴花**：`detail_decal.tracked_text`/`fitted_text` 写正面文字（字距、对齐可复算），必要时 `logo_layer`；
  - **E 挂载**：物体空间正交归一化 + 朝外法线遮罩，`pack()` 进文件。
- **按需**：若匾额有凸起边框/刻字浮雕，才走 **B**（`detail_tex` 的 `relief_*`/`polygon_sdf`）和 **C/D**（`Channel` + `compose_rgb` + `texture_gate.py`）；如果只是平面文字 + sRGB/alpha，`detail-maps.md:34` 明确说颜色/标识层“走 sRGB + alpha，不进通道打包器”，C/D 可写 n/a。
- **可跳**：`detail-maps.md:56-73` 的镜像处理整节可跳——本例是“只在一侧有内容”，按 `:62` 第一种情况“**不参与镜像：独立对象 / 独立贴花，按位置放**”；`decalsafe`/`decalbake`（`:73`）不需要。只在正面有字，不需要两侧各出图；但仍要出正面 1:1 近图确认可读（`:71` 的精神）。
- **不能跳**：A 必须在几何冻结前做（`:10`、`:15`）；E 的朝外遮罩必须有，否则背面/侧面会漏字（`:81`）。

### 7.6 迁移缺口

1. **E1 整节不适用**（显式 n/a，不算 skill 缺陷）：`SKILL.md:46-47`、`animated-assets.md:9-11/47`。挖掘机题里最重的“层级/枢轴/行程/物体空间”在亭子上全部用不上，只保留“不动就不建枢轴”。
2. **`roofkit` 只做 90° 翼角转角**：`roofkit.py:20-21` 明说“真转角只做矩形平面的 90° 角（plan_angle ≠ 90 直接报错）”，`:470-471` 直接 `NotImplementedError`；它也不含歇山顶的山花/博风/正脊收头。四角亭的 90° 角能用，但“单檐歇山”的山面三角形部分要项目现写。
3. **没有瓦垄/斗拱领域模块**：瓦垄只能按 `arrange.starts_along/march/gap_scale/group_noise` 现写，斗拱只能按 `gn-patterns` 的 kit + `instancing` 现搭；`case-xiuxian.md:43` 只有“一件做好 → 实例化”一句经验，案例代码不随 skill 发布（`code-index.md:192-196` 明确“项目路径只说明当时放在哪”）。
4. **朱漆预设没有逐件色差**：`layered_material.py:435` 的 `coord(inst=False)` 与 `materials.md:11` 的“底色 + 逐件色差”不一致；一排斗拱会得到同纹理，需要项目里补 `Object Info → Random` 或改预设。
5. **匾额没有专门条目**：全库只有 `math-form.md:62` 和 `ref_trace.py:25` 把“匾额”当作遮挡物提了一句；5b 的 A–E 是通用流程，没有“单面板 + 单面文字”的示例，锚点投影方向、字体/字距参数都要自己定。
6. **斗拱的设计接触没有现成审计口径**：`audit_instances.py:12` 明确“设计上搭接的件不要放进来”，而斗拱的斗/栱/昂本来就是设计接触；需要自己写白名单/分组审计，skill 只给“本不该相交”的判据。

---

**总评**：这个 skill 的入口和主干是清楚的，按 `SKILL.md → code-index → 对应 reference` 的路径能走完挖掘机这种“有参考、有重复、有可动、要材质、要交付”的硬表面任务；脚本自检 8/8 全过，且没有污染 skill 目录。真正挡路的是两处：**冷启动命令少了 `-- --skill-scripts`**，以及**锚点声明没有落到 `gate/ident.json` 的 schema/校验里**。迁移到亭子时，E1 自然退场，但屋面翼角/瓦垄/斗拱只有通用原语，没有现成领域件；朱漆预设还缺逐件色差。

---

## 主控核对（对照 skill 正式目录原文）

| 编号 | 结论 | 核对依据 | 修法归属 |
|---|---|---|---|
| B1 冷启动命令缺 skill 路径 | **属实，中** | `SKILL.md` §6 第 3 条、`toolchain.md`「改了模块要冷启动」只写 `--python build.py`；骨架 `build.py` 在既无 `--skill-scripts` 也无 `SKILL_SCRIPTS` 时 `SystemExit` | 文字：两处统一成 README 的完整命令 |
| B2 / C1 锚点声明无 schema、无闸门 | **属实，高** | `SKILL.md` §1「过关」把锚点列进 ident 闸；`levels.md` §1c 字段表、`gate.py` 模板与 `check_ident` 均无锚点字段；`fitting.md` §0b 定义四项，骨架 `spec.ANCHORS` 是另一套五项 | 代码：gate 加字段与校验，三处字段名统一 |
| B3 骨架材质没接 | **属实，中** | `build.py` 只 `materials.new("M_"+slot)`，`spec.MATERIALS` 的预设名从未用到 | 代码：骨架调用 `layered_material.build` |
| C2 verify_packed 自检归类 | **属实，低** | 主控实测纯 Python `SELFTEST 7/7`；`import bpy` 在函数内延迟 | 文字 |
| C3 朱漆无逐件色差 | **属实，中，范围更大** | `lacquer` / `plaster` / `stone` / `ground` 四个预设都 `coord(inst=False)` 且不调 `inst_tint`；与 `materials.md` 叠层第 1 条冲突 | 代码：加可选逐件色差，默认外观不变；或文档写明例外 |
| R1 / R2 METAL_SPEC 元数据 | **属实，低** | 文件头指 `METAL_SPEC` 的 source，实际在 `METAL_SOURCE`；`metal_bare` metallic 0.95 与 DECL 1.00 不一致 | 代码（小） |
| L1 「世界空间与物体空间等价」 | **属实，低** | 两者都不漂移，但纹理落位差一个对象变换 | 文字 |
| L2 「不随 skill 发布」措辞 | **属实，低** | 探针不发布，读数却写在发布文件里 | 文字 |
| L3 spec.REFS 与 gate refs 形状不同 | **属实，低** | `gate.py:156` 只收字符串 | 随 B2 一并处理 |
| L4 5b 纯文字是否走 C/D | **属实，低** | `SKILL.md` 表把 5b 写成固定四步；`detail-maps.md` C 的反例说颜色/标识层不进打包器 | 文字 |
| 迁移缺口 G6 设计接触无白名单 | **属实，中（主控升级为矛盾）** | `SKILL.md` §6 第 2 条要求白名单写「谁嵌谁、多少、为什么」，但 `audit_instances.py` 没有任何 allow 参数，docstring 只说「别放进来」 | 代码：加 allow 对 |
| 迁移缺口 G2 roofkit 范围 | 属实，低 | `code-index.md` roofkit 行没写「只做 90° 矩形平面、不含歇山山面」 | 文字 |
| 迁移缺口 G1 / G3 / G5 | 不算缺陷 | E1 本来就按「不动就不做」退场；领域件按通用原语现写是设计取舍 | — |
| 项目残留 | **属实，执行方报少了** | 报了 4 处；主控另扫出 `math-form.md` 约 12 处、`pitfalls.md` 5 处「本项目 / ref02」读数，`animation-delivery.md:5`「本项目只做到…」，`gn-patterns.md:57-58` 两条性能读数 | 文字：改写为「古建案例（case-xiuxian）」并把读数移进 case |

自检、`__pycache__`：主控复查 skill 目录无新文件、无缓存。
