老大，这次我按派活单做了只读冷读：只跑了 skill 自己的自检，没有建 .blend，没有出图，也没有碰 `X:\General-Project\`。下面是回执。

```json
{"brief":"SK4","injected_files":["C:\\Users\\13179\\.dsh\\AGENTS.md"],"files_opened":29,"lines_read":1571,"steps":12,"selftests_run":7,"selftests_failed":0,"skill_dir_written":0,"stop_points":["开工对齐（§0）：参考分工/执行通道/会不会动/交付形式","检查点 A（§1b）：构件树+八问+粗模对比","歧义或方案族（§3）：单视图定不了的结构","检查点 B（§4b）：逐件对照+同机位 IoU","检查点 C（§5）：材质与零漂移","检查点 D（§7）：打包与可复现声明","附加环节 E2/E3 是否继续（D 之后询问）"],"blockers":8,"contradictions":3,"broken_refs":3,"project_leaks":5}
```

## 0. 注入的指令文件

- `C:\Users\13179\.dsh\AGENTS.md`：DSH 全局工程执行协议 + 本机环境事实 + 宿主维护规则（约 200 行）。
- 其中**明显属于具体项目的内容**：宿主维护一节的来源是 `wechat-agent/Handoffs/Handoff20261020DSH修复总结.md`，另有多条本机备份/工具路径（如 `X:/Backups/dsh-recovery-20261020-002034/`、`%LOCALAPPDATA%\dsh-tools\...`）。
- **怎么避免用到的**：本任务只读 skill 目录，上述项目段落与路径全部没有据此发起任何文件访问；只采用了与内容无关的机械约定（读写用 `read`/`grep`/`glob`、命令用 `pwsh`、先读后改）。skill 目录之外我唯一写过的文件是 `%TEMP%\cc_out.txt`（编码取证用）。

## 1. 读取日志（按时间顺序）

| # | 文件 | 读了多少 | 当时为什么读 |
|---|---|---|---|
| 1 | `SKILL.md` | 281 行（全） | 通过 `skill` 工具加载后的本体；先看阶段、检查点、文档索引，决定后面读谁 |
| 2 | `references/code-index.md` | 176 行（全） | SKILL §0/§6 反复指它；要拿自检命令和函数入口 |
| 3 | `references/animated-assets.md` | 65 行（全） | 假设任务有动臂/门/回转四类可动件，需要层级判据 |
| 4 | `references/materials.md` | 103 行（全） | 黄色涂装钢从哪起步、机棚/配重的坐标空间 |
| 5 | `references/detail-maps.md` | 82 行（全） | 两侧文字不一样、镜像不反字、5b 五步 |
| 6 | `references/toolchain.md` | 190 行（全） | `build.py` 怎么 import skill 脚本、无头通道与冷启动 |
| 7 | `references/levels.md` | 188 行（全） | 构件树/八问/闸门字段/紧固件分组（履带板螺栓就在这里） |
| 8 | `references/blender-api.md` | 74 行（全） | 核实 #28/#29/#30 与镜像遮罩 #24 是否真存在 |
| 9 | `references/collab.md` | 70/151 行 | 停点口径与派活单模板（读到 §6 前即够用） |
| 10 | `scripts/gate.py` | 60 行（490–549） | 确认 CLI、退出码、`init`/`all` 与 selftest 入口 |
| 11 | `scripts/rigkit.py` | 36 行（42–63、80–93） | 确认 `add_pivot`、`location_declared`、连通岛拆分 |
| 12 | `scripts/rigcheck.py` | 42 行（40–61、78–87、198–207） | 确认 `pivot_report` / `sweep_interference` 的真实签名 |
| 13 | `scripts/arrange.py` | 24 行（60–83） | 确认 `loop_stations` 的 phase、取整、首尾闭合规则 |
| 14 | `scripts/cold_check.py` | 85 行（150–209、366–390） | 确认 CLI 判据与 pyflakes 只认 undefined name |
| 15 | `scripts/shot_rig.py` | 45 行（1–45） | 确认 `render_shots` 的 shots JSON 格式 |
| 16 | `scripts/audit_instances.py` | 30 行（26–55） | 确认输出参数（这里发现文档写错） |

另有 **13 个 reference 只读第 1 行**取总行数（`math-form`、`fitting`、`geometry-math`、`animation-delivery`、`scale-up`、`pitfalls`、`research`、`gn-patterns`、4 个 `case-*`、`lighting-env`），未读内容。合计 29 个文件 / 1571 行。

> 运行目录说明：所有自检命令在 skill 里都写成 `scripts/...` 相对路径，我按它的写法把工作目录切到 skill 根再跑——会话 cwd 是个空临时目录，照抄会找不到文件。这条本身算卡点（见 5.1 B2）。

## 2. 我理解的结构

```
SKILL.md（唯一入口，281 行：8 条工程原则 + 阶段表 + 4 个检查点 + 回退表 + 索引）
├─ references/
│  ├─ 流程判据：levels（构件树/八问/L 级/闸门字段）
│  │            fitting（相机与族参数）· math-form（曲线与方案族）
│  │            geometry-math（截面/放样/叠层/安装件）· gn-patterns · pitfalls
│  │            research（何时必须查）· blender-api（带版本与失效条件的 API 实测）
│  ├─ 生产：scale-up（4a/4b/4c）· materials（5）· detail-maps（5b）· animated-assets（E1）
│  ├─ 交付与协作：animation-delivery（E3+检查点 D）· collab（停点/派活单）· toolchain（通道/import/长会话）
│  ├─ 附加：lighting-env（E2，主线交付后由用户选）
│  └─ 案例：case-xiuxian / case-bracer / case-gauntlet / case-spaceship
└─ scripts/（48 个）
   ├─ 方法层：gate · ref_trace · formkit · multiview · profilefit · camkit · refcalib · scanstruct
   │          silhouette_iou · preview · variants · polys_bpy · eval_audit · audit_instances
   │          cold_check · texture_gate · verify_packed · shot_rig · layered_material
   ├─ 几何原语层：support · facets · sweep · arrange · instancing · parts · bodies
   │  纯几何：poly2d · polyline · meshbuild · prims · sectionkit · detailgen
   │  bpy 适配：build_bpy · boolops · meshquery · detail_tex · detail_decal · anchor_export
   │            rigkit · rigcheck · decalsafe · decalbake · maskrender
   ├─ 领域包 roofkit.py（中式翼角）· 示例 examples/ref02_refit.py
   └─ 总测 primitives_selftest.py / rigcheck_selftest.py
```

**只读 `SKILL.md` 就能知道的**：阶段顺序与每步产出、四个检查点和"收官就是 D"、停点纪律（送显不阻塞、检查点阻塞）、L0–L4 定级表、构造顺序（截面→放样→站点→倒角→装配）、材质七层与"父链有枢轴就用物体空间"、"有可读标识时 5b 必做"、验收五项、交付三件、§10 回退表。

**必须跳 reference 才知道的**：
- 闸门要填哪些字段、什么算"模板原文"（`levels.md` §1c；SKILL 只说"过 `gate.py ident`"）。
- 每个脚本怎么跑自检（`code-index.md`「怎么跑自检」表，三种调用方式）。
- 闭合履带为什么不能按索引等分、`loop_stations` 的取整规则（`code-index.md` §闭合链排件）。
- 可动件三种层级情形与 `pivot_report` 证据项（`animated-assets.md` §1/§4）。
- 金属预设的改色方式（`paint=` 覆盖，不碰 `METAL_DECL`）与 `_s2l`（`materials.md`）。
- 镜像侧单侧内容的门禁与烘焙（`detail-maps.md` §3）。
- `sys.path` / `SKILL_SCRIPTS` / `--python-exit-code` 位置（`toolchain.md`、`blender-api.md` #29/#30）。

## 3. 流程预演（假设任务）

### 3.1 十二步

| 步 | 读 | 调 / 做 | 产出 | 停点 |
|---|---|---|---|---|
| 1 开工 | `SKILL.md` §0、`collab.md` §1–2 | 列工具插件与 `addon_utils.modules()`；定通道=无头副本；确认"会动"（四类都动） | 开工对齐 3–5 行：四张参考分工（三视图定长宽高、3/4 照片只定立体关系）、冻结项、交付形式 | **停**，问分工与"门朝哪侧开/两侧文字内容" |
| 2 识别 | `levels.md` §0/§1 | 参考清点+五类分类+视图表；建构件树（履带底盘/回转上车/工作装置/驾驶室/配重）；每节点八问；`ref_trace.py crop` 切局部图 | `gate/ident.json` + 锚点声明（如"履带接地长=参考像素×标定"） | — |
| 3 自检+A | `SKILL.md` §1b、`levels.md` §1b | 粗模（方盒/折线截面）→ `preview.py` + `silhouette_iou.py`；`gate.py ident` → `gate.py selfcheck` | 构件树+分件图+粗模对比图 | **停 A** |
| 4 定级 | `SKILL.md` §2 | 逐件 L0–L4；履带板/螺栓直接 L3，油污/划痕走 L4→材质 | 复核后的 ident.json | — |
| 5 拟合 | `fitting.md`、`math-form.md` | `refcalib.py`/`camkit.py`/`multiview.joint_fit`；`gate.py measure` | 每个形参：值+来源+误差+回代图 | 单视图定不了的（门铰方向、履带节距）出方案族，**停**给人选 |
| 6 标杆件 | `scale-up.md` §1 | 选动臂（接口最多）做到材质级；`layered_material.build` | 代码架构模板+冻结清单 | — |
| 7 对照+B | `SKILL.md` §4b | 逐件特写 vs 参考局部；同机位 RGB+alpha+IoU；`gate.py accept` | 对比图+差异清单 | **停 B** |
| 8 铺开 | `scale-up.md` §3 | 每批 4–6 件、写作用域不相交；接口冻结写进 spec | 全部总成 | — |
| 9 可动 | `animated-assets.md` | `rigkit.add_pivot` 串链、`parent_keep_world`；`rigcheck.pivot_report`/`sweep_interference` | 枢轴证据 JSON | — |
| 10 材质+C | `materials.md` | `metal_painted` + `lock_materials_to_object_space`；三尺度带；固定侧光 | 材质版 | **停 C** |
| 11 贴花 | `detail-maps.md` | `anchor_export.py` → `detail_decal.py` → `texture_gate.py` → `decalsafe.py` | 两侧 1:1 图 | — |
| 12 验收/交付+D | `SKILL.md` §6–7 | `eval_audit.py`、`audit_instances.py`、`cold_check.py`、冷启动、`verify_packed.py` | `.blend` + 可复现声明 | **停 D**；之后再问 E2/E3 |

### 3.2 七个硬问题

**① 动臂→斗杆→铲斗层级，怎么证明建对**
`rigkit.add_pivot("PIV_BOOM", loc, "Y", parent=root, range_deg=(0,45))` → `parent_keep_world(boom, PIV_BOOM)`；`add_pivot("PIV_STICK", ..., parent=PIV_BOOM)`；`add_pivot("PIV_BUCKET", ..., parent=PIV_STICK)`。父链为 `root→PIV_BOOM→PIV_STICK→PIV_BUCKET→件`。
证明：`rigcheck.pivot_report(root, test_angle=15, expect={"PIV_BOOM":[动臂网格…],"PIV_STICK":[斗杆…],"PIV_BUCKET":[铲斗…]})`，看层级路径、`axis`、`range_deg`、`location_error`（对 `location_declared`）、后代**求值几何**在枢轴局部坐标不变、非后代世界坐标零位移、`expect` 的 missing/unexpected；再用 `sweep_interference(PIV_BOOM, 0, 45, steps=24, allow=[…])` 查行程干涉。依据：`animated-assets.md:17`、`:44–45`。

**② 门和回转挂哪，理由；机棚/配重用什么坐标空间，判据**
`PIV_SWING` 挂根（轴 Z）；门 `PIV_DOOR` 挂 `PIV_SWING`，不挂根、也不挂机棚上的件。理由原文：门与机棚之间没有载荷关系，但门必须随上车走；挂根则"车一转门就留在原地"（`animated-assets.md:17`、反例 `:20`）。
机棚、配重父链上有 `PIV_SWING` → **物体空间**（`TexCoord.Object/Normal`），世界空间会在回转时滑走；判据是"父链上有没有枢轴"（`materials.md:26`）。验收要转两个枢轴：只转回转，看"朝上褪色"这类只看世界 z 的效果**恰好不变**，看不出问题，必须再转一个会俯仰的（动臂）并盯噪声纹理（`materials.md:28`）。批量改：`rigkit.lock_materials_to_object_space([...])`。

**③ 履带板等距排，首尾怎么接**
`L = arrange.arc(B)[-1]`；`st, pitch, n = arrange.loop_stations(B, 名义节距)`，内部取 `pitch = L / round(L/名义节距)`，件数先取整，所以首尾刚好接上；`phase=0.5` 让首件不压在接缝上；末点≠首点自动闭合。每站 `(p, t, s)` 直接做标架摆板。
**不能按折线顶点索引等分**：自检里反向场景接缝偏差 1056%（`primitives_selftest` 输出 80.094 vs 926.1）。转弯处按中性线取弧长，内外侧长度不同要微调或允许重叠；先量最小转弯半径再定节距（`code-index.md:82–95`）。

**④ 履带板螺栓 / 配重块螺栓的节点**
都是 **mount 节点，按组**：一圈/一排同规格算一个节点，组内规格一致（`levels.md:53`）。重复件上的紧固件**跟着原型件走**——一整圈履带板共用一个原型件节点，原型件上的螺栓是它下面的一个 mount，**实例展开不新增节点**；逐件对照按原型交一组，另加一张随机 3 实例的阵列抽查图，`accept.json` 里同 node 再交一条 `pieces`（`levels.md:56–59`）。几何用 `detailgen.hex_head/ring_bolt` 或 `parts.rivet`，按 `parts.face_frame` 落座。张紧轮旁规格不同的特殊板要单独成原型、另算一组（`:58`）。

**⑤ 黄色涂装钢从哪起步，颜色怎么传**
```python
import layered_material as LM
LM.build("metal_painted", "M_BoomPaint", paint=LM._s2l((0.85, 0.62, 0.10)))
```
覆盖参数是**线性 RGB**，传 sRGB 先过 `_s2l`；只换漆色不动预设本体，`METAL_DECL` 不用改、`--selftest` 照过（`materials.md:69–79`）。示例黄是随手取的，按参考取色，检查点 C 固定侧光再定（`:81`）。金属度 0（漆）→1（剥漆）、粗糙度 0.20–0.72 沿用；双尺度噪波 `Scale ≈ 0.53 / 特征长度`（`:89`）。

**⑥ 两侧文字不同，怎么保证镜像侧不反字**
不走镜像：两侧各做**独立贴花层**，各自一个正交投影方向、各自锚点表（`detail-maps.md:16–17`、`:59`）。遮罩用 `sign(镜像零点的物体坐标) × 物体空间法线`，只在该侧成立（`blender-api.md` #24）；注意这条只在"部件不绕其它轴旋转"时成立，会转的门/机棚要么用随件局部轴、要么把遮罩烘进贴图（`animated-assets.md:29`）。
门禁：`texture_gate.py --contract ...` + `decalsafe.gate_box/gate_image/resolve_centers/apply_flips/verify_texture`；两侧各出 1:1 近图，确认可读、无反字、遮罩没归零，只在一侧通过不算过（`detail-maps.md:60`）。若确实要先镜像再改字：`decalbake.bake_mirror_rotation` 烘成真拷贝，再只翻内容块（`:59`、`:62`）。

**⑦ `build.py` 怎么 import、冷启动命令、构建前静态检查**
```python
import os, sys
sys.dont_write_bytecode = True          # 必须在 sys.path.insert 之前
sys.path.insert(0, os.environ["SKILL_SCRIPTS"])   # 或从 -- --skill-scripts 取
import rigkit, rigcheck, layered_material, eval_audit
```
（`toolchain.md:52–67`；`-B`/`--python-expr` 的守卫原理见 `blender-api.md` #30）
```powershell
# 构建前静态检查（纯 Python，不进 Blender）
python -B "C:\Users\13179\.dsh\skills\blender-reference-modeling\scripts\cold_check.py" "D:\proj\excavator"

# 无头冷启动（开关必须在 --python 之前）
& 'X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe' --background --factory-startup `
  --python-exit-code 1 --python "D:\proj\excavator\build.py" -- --skill-scripts "C:\Users\13179\.dsh\skills\blender-reference-modeling\scripts"
```
CI 判失败就靠 `--python-exit-code 1`（`blender-api.md` #29），所以 `build.py` 里不能吞异常、不能无条件 `sys.exit(0)`；`cold_check` 自身有 issue 也返回 1（`cold_check.py:383`）。
打包验真：`blender -b out.blend --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python "<skill>\scripts\verify_packed.py" -- --check --json packed.json`。

## 4. 工具试用

`$BLENDER` = `X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe`；纯 Python 侧都在 skill 根下跑（因为命令是 `scripts/...` 相对路径）。

| # | 命令 | 命令出处 | 结果 |
|---|---|---|---|
| 1 | `python -B scripts/primitives_selftest.py` | `code-index.md:5`（例外 2 在 `:19`） | **通过**：support/sweep/arrange/instancing/facets/parts/bodies/multiview/profilefit 全 ok，`scene ok {'instances': 64, 'stations': 41, 'polys': 154, 'drop': 19.0}` |
| 2 | `python -B scripts/gate.py --selftest` | `code-index.md:14`（`gate.py` 两种都收）、`:47` | **通过**：模板不过/填全过，15 类反例逐条被拦 |
| 3 | `python -B scripts/cold_check.py --selftest` | `code-index.md:13`、`:61` | **通过**：`17/17 pass`（输出编码问题见 5.1 B8） |
| 4 | `python -B scripts/decalsafe.py --selftest` | `code-index.md:13` | **通过**：`9/9 pass` |
| 5 | `python -B scripts/texture_gate.py --selftest` | `code-index.md:13` | **通过**：`SELFTEST 5/5` |
| 6 | `$BLENDER -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python scripts/rigcheck_selftest.py` | `code-index.md:21` | **通过**：`21/21 pass` |
| 7 | `$BLENDER -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python scripts/layered_material.py -- --selftest` | `code-index.md:15`、`materials.md:6` | **通过**：三金属预设 metallic/roughness 落在 `METAL_DECL` 区间 |

0 失败、0 跑不起来。

**目录残留**：跑前 69 个文件 / 3 个目录；跑后 69 个文件 / 3 个目录，`*.pyc` 0 个、`__pycache__` 0 个、比 00:17 新的文件 0 个。两条守卫（`-B` 与 `--python-expr`）都真生效，没有要记的写入命令。

## 5. 卡点

### 5.1 读不懂 / 不知道下一步

| # | 位置 | 问题 | 严重度 |
|---|---|---|---|
| B1 | `SKILL.md:66`、`scale-up.md:9–14` | 要求"单一数值源 spec 模块 + 生成器"，但全文没有 spec 的字段模板或最小骨架（`code-index.md:142` 唯一的示例是案例拟合脚本）。冷读者得自己发明项目目录与 spec 键名 | 中 |
| B2 | `SKILL.md:61`、`code-index.md:11–15`、`levels.md:95` | 所有自检命令写 `scripts/...`，但从没说"在 skill 根下运行"；而 `primitives_selftest.py:5` 自己的 docstring 写成 `python -B primitives_selftest.py`（暗示 cwd=scripts）。两种基准混用，cwd 是项目目录时会直接找不到文件 | 中 |
| B3 | `detail-maps.md:56–62` | 只写了"单侧内容"（只在一侧）与"镜像后翻转内容块"；"两侧内容各不相同"要自己推出"两张独立投影"，无专条 | 中 |
| B4 | `code-index.md:82–95` | 只说"给定闭合折线 B"怎么排；B（驱动轮/引导轮/支重轮外包络）属于项目几何，skill 明确不管（`SKILL.md:12`），冷读者会在"履带形状凭什么"处停住 | 中 |
| B5 | `SKILL.md`（通篇） | 会话里同时存在 `blender-modeling`(v2.6) 与 `blender-reference-modeling`，描述都覆盖"参考图→Blender→交付"，本 skill 未说明两者关系或取舍 | 低 |
| B6 | `animated-assets.md:44` | `pivot_report(expect=...)` 只说会报 missing/unexpected，数据结构（`{枢轴名: [mesh 名…]}`）只在 `rigcheck.py:78–85` 的 docstring 里 | 低 |
| B7 | `code-index.md:158`、`audit_instances.py:8/37` | 文档给的 `--json` 脚本不认（详见 5.3），CI 里会静默不产 JSON | 低 |
| B8 | `cold_check.py:372` vs `:387` | `--selftest` 分支绕过 `main()`，不重设 stdout 编码；重定向时输出是 GBK（实测用 936 解码正常），UTF-8 CI 日志会乱码。真正的 CI 路径（`main()`）不受影响 | 低 |

### 5.2 两个文件说法矛盾

| # | 位置 | 矛盾 | 严重度 |
|---|---|---|---|
| C1 | `code-index.md:158` ↔ `audit_instances.py:8` | 前者写 `--json out.json`，后者（及其解析 `:37`）只认 `--out out.json` | 中 |
| C2 | `code-index.md:164` ↔ `case-xiuxian.md:177` | 说案例篇末节「项目里的参考写法（不随 skill 发布）」，但这一节确实随目录发布，`case-*.md` 也都在 `references/` 里且被 `SKILL.md:281` 索引 | 低 |
| C3 | `SKILL.md:61` ↔ `code-index.md:11–15` | 说 3 个无自检脚本"照「怎么跑自检」表挑命令"，但那张表只列有自检的，3 个在下一张表（`:24–30`） | 低 |

### 5.3 断链 / 指向不存在的东西

| # | 位置 | 问题 | 严重度 |
|---|---|---|---|
| R1 | `code-index.md:158` | `--json` 参数不存在（脚本 `else` 分支会把它当对象名吞掉） | 中 |
| R2 | `code-index.md:63` | `--python verify_packed.py` 少 `scripts/`；其余命令一律 `scripts/<脚本>`，按 skill 根跑会找不到脚本 | 低 |
| R3 | `code-index.md:176` | "见下面的「闭合链排件」节"，该节在 `:82`，在本行之上 | 低 |

> 核对过的引用均成立：`geometry-math.md` §7b、`fitting.md` §2b/§5、`math-form.md` 3.1/3.6/3.7、`collab.md` §1/§2/§6、`blender-api.md` #24/#28/#29/#30（是表格行号不是标题）、`case-xiuxian.md` 附 A（`### A.`）。

## 6. 项目残留（通用篇）

`references/` 下 grep `[A-Za-z]:\`、`Users\`、`13179`、`General-Project`：**0 条本机路径**；"作者本机"只有 1 处且已标注（`toolchain.md:17` "端口、路径是 DSH 插件在作者本机的示例"），按规则不算。

具体读数内联在通用篇的有 5 处（都带案例归属或指向案例篇，但没有「示例」二字）：

| # | 位置 | 内容 | 标注情况 |
|---|---|---|---|
| 1 | `fitting.md:14` | "0.75 左右 [实测：护臂]" | 标了案例名，非「示例」 |
| 2 | `geometry-math.md:55` | "上下层 18 面相交" | 末尾指向 `case-gauntlet.md` |
| 3 | `geometry-math.md:68` | "夹紧法…自交；改成等比压缩后为 0" | 指向 `case-gauntlet.md` |
| 4 | `math-form.md:66` | "误差只有 23 mm" | 写"某项目"，指向 `case-xiuxian.md` |
| 5 | `pitfalls.md:59` | "加密站离已有关键站只有 0.6 mm" | 读数见 `case-gauntlet.md` |

另外：`护臂`、`牌楼`、`椽`、`瓦当`、`驾驶室门`、`机棚`、`配重` 都是领域名词作举例，按规则不算残留；项目代号只以文件名形式出现（`case-xiuxian.md` 等，`toolchain.md:5`、`levels.md:7`、`math-form.md:63` 等处），未给路径或本机信息。

---

一句话总结：这个 skill 的"骨架"很硬——阶段/闸门/证据链/回退表都在 `SKILL.md` 里，自检 7 条全绿且确实不往 skill 目录写缓存；真正卡人的是**项目骨架（spec/build.py）没有模板**、**命令的相对路径基准没写**，以及 **`audit_instances` 的输出参数文档和脚本对不上**。这三处修掉，冷读者基本能自己走到底。