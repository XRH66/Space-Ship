```json
{"brief":"SK1","files_opened":20,"lines_read":1904,"steps":12,"stop_points":["开工对齐：关节轴/范围、是否要动画或约束、端部工具与线缆","尺度锚点：参考图无比例尺，需一个可查证的已知尺寸","三视图主次与冲突取舍（primary 选哪张）","检查点 A：构件树/面型/镂空/锚点","检查点 B：逐件对照与同机位 IoU","检查点 C：材质三尺度带与旋转零漂移","检查点 D：打包与可复现声明"],"blockers":5,"contradictions":3,"broken_refs":4,"project_leaks":14}
```

边界说明：我只读了 `C:\Users\13179\.dsh\skills\blender-reference-modeling\` 内的文件，没有碰 `X:\General-Project\Space-Ship`，没有写任何文件，没有运行 Blender。下面的“流程预演”是对假设任务的推演，不代表已经执行。

---

## 1. 读取日志

先由 skill 加载器读入 `SKILL.md` 全文（14859 字符），再用 `read` 重读一次拿行号；`glob` 列了目录（73 个文件，其中 26 个是 `__pycache__`）。此后按流程需要逐个打开：

| 顺序 | 文件 | 读了多少行 | 当时为什么要读 |
|---|---|---|---|
| 1 | [SKILL.md](<C:/Users/13179/.dsh/skills/blender-reference-modeling/SKILL.md>) | 277（全文） | 入口。先看流程表、阶段产出和文档索引，判断这个任务落在哪几步 |
| 2 | [levels.md](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/levels.md>) | 172（全文） | §1 要求出 `ident.json`，得先看八问和 §1c 字段表长什么样 |
| 3 | [animated-assets.md](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/animated-assets.md>) | 57（全文） | 任务明说“关节要能转动”，这是 E1 的唯一专文 |
| 4 | [code-index.md](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/code-index.md>) | 86（全文） | 要知道每一步能调哪个脚本、函数叫什么 |
| 5 | [toolchain.md](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/toolchain.md>) | 168（全文） | 定执行通道（无头副本 / 主 GUI 租约）、长会话运维、无插件时怎么走 |
| 6 | [fitting.md](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/fitting.md>) | 85（全文） | 正/侧/3-4 三张图怎么联合定相机、正交图怎么量 |
| 7 | [materials.md](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/materials.md>) | 70（全文） | “写实材质”是任务硬要求，先看叠层顺序和尺度带 |
| 8 | [animation-delivery.md](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/animation-delivery.md>) | 60（全文） | 交付是打包好的 `.blend`，检查点 D 的判据在这里 |
| 9 | [geometry-math.md](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/geometry-math.md>) | 125（全文） | 机械臂是硬表面：截面、放样、倒角、层间净距、安装件都在这 |
| 10 | [scale-up.md](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/scale-up.md>) | 85（全文） | 4a 标杆件和 4c 批次铺开的具体做法 |
| 11 | [collab.md](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/collab.md>) | 82（全文） | 确认“什么时候停、停几次”，以及派活单模板 |
| 12 | [blender-api.md](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/blender-api.md>) | 30（50–79 行） | 只为核对被引用的 §6、§8 到底写了什么，没通读 |
| 13 | [gate.py](<C:/Users/13179/.dsh/skills/blender-reference-modeling/scripts/gate.py>) | 250（1–120、273–402 行） | 闸门是硬门；要看子命令、ident/selfcheck/accept 的实际字段要求 |
| 14 | [eval_audit.py](<C:/Users/13179/.dsh/skills/blender-reference-modeling/scripts/eval_audit.py>) | 60（1–60 行） | 看它输出什么 verdict，能否对上 accept.json 的三项审计 |
| 15 | [layered_material.py](<C:/Users/13179/.dsh/skills/blender-reference-modeling/scripts/layered_material.py>) | 69（1–30、40–64、548–561 行） | 确认预设清单里到底有没有金属/涂装 |
| 16 | [cold_check.py](<C:/Users/13179/.dsh/skills/blender-reference-modeling/scripts/cold_check.py>) | 77（1–30、60–84、85–106 行） | 核对 SKILL §6 里“cold_check + --factory-startup”这个说法 |
| 17 | [shot_rig.py](<C:/Users/13179/.dsh/skills/blender-reference-modeling/scripts/shot_rig.py>) | 30（1–30 行） | 确认 `render_shots` 和机位参数存在 |
| 18 | [audit_instances.py](<C:/Users/13179/.dsh/skills/blender-reference-modeling/scripts/audit_instances.py>) | 30（1–30 行） | 确认 `--objects` 两两模式存在 |
| 19 | [preview.py](<C:/Users/13179/.dsh/skills/blender-reference-modeling/scripts/preview.py>) | 30（1–30 行） | 确认 `ortho` / 掩膜能在不开 Blender 时出粗模对比图 |
| 20 | [research.md](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/research.md>) | 61（全文） | 参考图没有比例尺，得确认“什么时候必须查”里有没有尺寸/材料物理量 |

另外做了几次检索，只读命中行、没有通读：用 grep 扫了全部 reference 的二级/三级标题（核对节号）、脚本里的函数名与 CLI 参数、以及项目名词的分布。`pitfalls.md`、`gn-patterns.md`、`math-form.md`、`detail-maps.md`、`lighting-env.md`、四个 `case-*.md` 只看到标题/命中行，没有通读——对这次的机械臂任务，它们不是必经点。

---

## 2. 我理解的结构

### 2.1 入口与主干

`SKILL.md` 是唯一入口，277 行里装的是“顺序 + 判据 + 去哪找”，不装具体几何代码。结构是：

```
SKILL.md
├─ 边界（管什么/不管什么）+ 七条总原则 + 可信度标记（[已验证]/[实测]/[自检]/[待验证]）
├─ 流程图（0→8，E1 在主线内，E2/E3 是主线后的附加）+ 阶段产出/闸门表
├─ §0–§11 逐阶段：做什么 / 产出什么 / 过什么闸 / 常见错
├─ §10 回退表（什么症状回哪一步）
├─ 贯穿纪律 X1–X6
└─ 文档索引（21 个 reference + 4 个 case）
```

真正“执行”时，`SKILL.md` 负责告诉你**现在在第几步、下一步的门是什么、该翻哪本**；具体字段、阈值、公式、脚本参数全在 reference。

### 2.2 reference 怎么分组

按文档索引和实际内容，是四类加一类：

| 组 | 文件 | 管什么 |
|---|---|---|
| 流程与判据 | `levels.md`、`fitting.md`、`math-form.md`、`geometry-math.md`、`gn-patterns.md`、`pitfalls.md`、`research.md`、`blender-api.md` | 构件树/八问/闸门字段；相机与拟合；曲线与方案族；截面/放样/倒角/净距；GN；坑表；查证边界；API 实测 |
| 生产阶段 | `scale-up.md`、`materials.md`、`detail-maps.md`、`animated-assets.md` | 标杆件与铺开；材质；5b 贴图；E1 可动装配 |
| 交付与协作 | `animation-delivery.md`、`collab.md`、`toolchain.md`、`lighting-env.md` | 检查点 D；人机分工与停点；执行通道与长会话；E2 灯光 |
| 代码 | `code-index.md` | 脚本、函数、CLI、自测、状态 |
| 案例 | `case-xiuxian.md`、`case-bracer.md`、`case-gauntlet.md`、`case-spaceship.md` | 项目记忆，不是通用流程 |

### 2.3 scripts 怎么分组

`code-index.md` 自己分了三层，我照它的口径：

- **方法层（17 个）**：`gate.py`、`ref_trace.py`、`formkit.py`、`multiview.py`、`profilefit.py`、`camkit.py`、`silhouette_iou.py`、`preview.py`、`variants.py`、`polys_bpy.py`、`eval_audit.py`、`audit_instances.py`、`cold_check.py`、`texture_gate.py`、`verify_packed.py`、`shot_rig.py`、`layered_material.py`。识别、拟合、对比、审计、出图、闸门。
- **几何原语层（8 个，纯 numpy）**：`support.py`、`facets.py`、`sweep.py`、`arrange.py`、`instancing.py`、`parts.py`、`bodies.py`、`primitives_selftest.py`。
- **领域包（1 个）**：`roofkit.py`（中式翼角屋顶——其实不领域无关，是唯一的特例）。
- **示例（1 个）**：`examples/ref02_refit.py`，只在 `math-form.md` 和 `case-xiuxian.md` 里被引用。
- 另外目录里还躺着 26 个 `__pycache__/*.pyc`（cpython-311 与 312 两套），不属于任何一层。

### 2.4 拿到 `SKILL.md` 就能知道 / 必须跳 reference 才知道

**只看 `SKILL.md` 就能知道：**
- 阶段顺序和四个检查点（A/B/C/D），每步该产出什么、过哪个闸；
- E1 在主线内、必须在 §0 就问“会不会动”；E2/E3 是交付后由用户选的附加环节；
- 七个总原则、证据三件套、回退表、X1–X6 纪律；
- 以及“这个任务大概长什么样”：识别 → 粗模 → 定级 → 拟合 → 标杆件 → 对照 → 铺开 → 材质 → 验收 → 交付。

**必须跳 reference 才知道：**
- `ident.json` / `selfcheck.json` / `accept.json` 的**确切字段与枚举**（`levels.md` §1c、`gate.py` 模板）——不看就填不对闸门；
- 粗模/细模的 IoU 具体档位、正交多视图的捷径、1σ 判据（`fitting.md` §0/§2b/§4）；
- 截面怎么设计、f 怎么求、站点怎么排、倒角与净距的硬约束（`geometry-math.md` §2–§6）；
- 材质叠层顺序、三个尺度带、金属配方（`materials.md`）；
- 枢轴层级、物体空间、旋转零漂移（`animated-assets.md`）；
- 检查点 D 的逐项清单和“源码重建失败=交付未完成”（`animation-delivery.md`）；
- 租约/无头/长会话三步心跳（`toolchain.md`）；
- 每个脚本的函数名和 CLI（`code-index.md`）；
- 停点节奏与派活单模板（`collab.md`）。

---

## 3. 流程预演（机械臂任务，12 步）

假设三张图：正视、侧视（接近正交）、一张 3/4 透视；要求造型 + 写实材质 + 关节可转 + 打包 `.blend`。

**S1 开工对齐（§0）**
- 读：[SKILL.md:57-67](<C:/Users/13179/.dsh/skills/blender-reference-modeling/SKILL.md#L57-L67>)、[animated-assets.md:7-11](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/animated-assets.md#L7-L11>)、[toolchain.md:19-26](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/toolchain.md#L19-L26>)、`research.md` §1。
- 调：实际执行时先清点环境（插件 `catalog` / `addon_utils.modules()`）；本次测试不跑 Blender。
- 产出：通道决定（新代码先在无头副本跑）、关节表草案（J1–J6 轴/范围/联动）、尺度锚点候选、交付形式。
- **停**：是（开工对齐）。问四件：① 六个关节是否都要真动画/约束，还是只要“能转的枢轴”；② 有没有一个可查证的绝对尺寸（法兰螺栓圆、底座螺栓距、臂展）——三张图没有比例尺；③ 正/侧/3-4 哪张是 primary，冲突时以哪张为准；④ 末端工具、线缆包、铭牌要不要建。
- 回退：无。

**S2 识别（§1）**
- 读：`SKILL.md` §1、[levels.md:7-65](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/levels.md#L7-L65>)、`fitting.md` §2b。
- 调：`python scripts/ref_trace.py crop <ref> --roi x0 y0 x1 y1 --out crops/...` 切每个叶节点的局部放大图；需要剪影宽度时 `trace`；`python scripts/gate.py init <项目>` 出模板。
- 产出：`gate/ident.json`（五类分类、视图表、歧义清单、构件树、八问、初定级）+ 局部图 + 尺寸锚点声明。
- 闸：`python scripts/gate.py ident <项目>`。
- **停**：通常不单独停；歧义清单里的“背面、关节内部、配重/平衡缸是否存在”并入检查点 A 一起问。
- 回退：面型/通透/跟形判错 → §1b 自检。

**S3 自检 + 粗模（§1b ⇒ 检查点 A）**
- 读：`SKILL.md` §1b、`levels.md` §1b、`fitting.md` §0/§6、`preview.py` 说明。
- 调：L0/L1 方盒与折线体 → `preview.ortho` 出正/侧平涂 → `python scripts/silhouette_iou.py A.png B.png --align none --out ...`；3/4 只做目测并排。
- 产出：`gate/selfcheck.json`、`blockout_compare.png`。
- 闸：`gate.py selfcheck`。注意它要求 `user_review = ok`（[gate.py:308-310](<C:/Users/13179/.dsh/skills/blender-reference-modeling/scripts/gate.py#L308-L310>)），所以必须先给用户看，闸才可能过。
- **停**：检查点 A——构件树/分件图 + 每件面型、截面、通透、跟形 + 放大图 + 粗模对比 + 锚点声明。
- 回退：剪影不对 → 回 §1 查拆件/面型；只是相机不对 → 回 §3 重拟。

**S4 定级（§2）**
- 读：`SKILL.md` §2、`levels.md` §2。
- 产出：逐件 L0–L4/skip 复核，更新 `ident.json` 并重过 `gate.py ident`。
- 停：无。

**S5 拟合（§3）**
- 读：`fitting.md` §0–§6；需要方案族时再看 `math-form.md` 3.1/3.6/3.7。
- 调：正/侧用实测 px/mm 直接对（正交捷径）；3/4 用 `camkit`/`multiview.joint_fit`；迭代用 `silhouette_iou.py`。
- 产出：`gate/measure.json`——每个形参的值、来源、误差、回代图。
- 闸：`gate.py measure`。
- **停**：若 3/4 与正/侧比例打架，按 `fitting.md` §2b 以 primary 为准、不取平均，冲突处进歧义清单；若某参数 1σ 与精度要求相当，加视图或问用户。
- 回退：数据互斥 → 回 §1/§4b 查形，不调权重。

**S6 标杆件（§4a）**
- 读：`SKILL.md` §4a、`geometry-math.md` §2/§3/§5/§7、`scale-up.md` §1、`parts.py` 函数说明、`materials.md` 金属段。
- 调：`polys_bpy.build_from` 成件；`parts.block/lathe/face_frame` 做关节座、销、安装面；Bevel 活修改器。
- 产出：选接口最多的那件（多半是肩部壳体或前臂）做到几何+材质；外加代码架构模板、冻结清单、派活单；材质在**旋转姿态**下再验一次。
- 停：若首件结构仍有歧义，回检查点 A 前问清。
- 回退：`SKILL.md` §4a 末：回 §1 或 §2。

**S7 逐件对照 + 同机位（§4b ⇒ 检查点 B）**
- 读：`SKILL.md` §4b、`scale-up.md` §2。
- 调：`shot_rig.py`（固定机位、临时侧光、临时关合成）、`ref_trace.py crop` 切参考同部位、`silhouette_iou.py` 出 IoU 与最差列/行。
- 产出：`gate/accept.json`（对比图、逐视图 IoU、pieces、differences、audits）。
- 闸：`gate.py accept`——需要三项审计 pass；这里会撞上 `audit_objects` 的断链（见 §4.3）。
- **停**：检查点 B——三联图 + 分件图 + 关键件特写 + IoU/审计数字 + 差异清单。
- 回退：按差异分类回 §1/§3/§4a/§4b，一轮只改一层。

**S8 铺开（§4c）**
- 读：`SKILL.md` §4c、`scale-up.md` §3。
- 产出：接口冻结表（谁坐在谁上、让多少、嵌入深度、白名单）、每批 4–6 件、白模/标准/变体分开封版。
- 停：不阻塞；每批合龙后送显。若用户说“像积木”，先拆层，不在表面贴细节。
- 回退：同批空间/写作用域冲突 → 重排批次。

**S9 E1 可动装配（4c 后、5 前）**
- 读：`animated-assets.md` 全文。
- 调：一个根空物体；每个关节一个枢轴空物体；件挂枢轴下；并模对象按连通岛拆分；材质与贴花用物体空间。
- 产出：根→关节→件的层级、枢轴位置/轴向/范围表（写进数值源）、旋转 30–45° 的零漂移证据。
- **停**：关节轴方向与活动范围必须用户确认——静止图推不出来。
- 回退：转一下只带动半个件 → 拆连通岛；贴花滑 → 改物体空间。

**S10 材质（§5 ⇒ 检查点 C）**
- 读：`materials.md` 全文；金属反照率/粗糙度范围按 `research.md` 查一手来源。
- 调：`layered_material.py` 只能当节点结构模板——`KINDS` 里没有金属（见 §4.1 B3），金属/涂装要照 `materials.md:52` 的配方自写。
- 产出：按功能分档（铸钢骨架、哑光装甲、缎面烤漆、阳极氧化、橡胶/线缆）、三个尺度带都有内容、可动件物体空间。
- **停**：检查点 C——材质版与参考局部并排，三尺度带可数，旋转零漂移。
- 回退：像塑料 → 补中尺度；旋转漂移 → 坐标空间。

**S11 验收（§6）**
- 读：`SKILL.md` §6、`geometry-math.md` §6b/§9、`toolchain.md` 坑表。
- 调：`eval_audit.py`（求值后）、`audit_instances.py`（实例 + `--objects` 两两）、`cold_check.py`、无头 `--factory-startup` 冷重建、`shot_rig.py`。
- 产出：三项审计、冷重建记录、总览/特写/接口图；另外手工抽查关节全行程的干涉（skill 没有这一步，见 §4.1 B1）。
- **停**：若关节在行程内自碰撞，问用户“设计如此还是模型错”，不自行删面掩盖。
- 回退：求值后自交 → 倒角/站点；件间互穿 → 净距/白名单。

**S12 交付（§7 ⇒ 检查点 D）**
- 读：`animation-delivery.md` §3–§4、`SKILL.md` §7。
- 调：`blender -b x.blend --python verify_packed.py -- --check --json out.json`；隔离重开；存盘 md5；逐项绑定可重跑命令。
- 产出：打包 `.blend` + 清单 + 成品图 + 可复现声明；另附枢轴层级表（D 不查，但任务要求关节能转，得自己补证据）。
- **停**：检查点 D。
- 回退：缺图/粉图 → 重新打包；源码重建不一致 → D 未完成，登记差异，不写“100% 同步”。

---

## 4. 卡点

### 4.1 读不懂 / 不知道下一步（5 条）

**B1 [高] 串联关节链没有对应做法，照文档做会拆架。**
[animated-assets.md:15-18](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/animated-assets.md#L15-L18>) 写的是“根节点一个空物体；每个可动件一个枢轴，**挂在根下**；件作为枢轴子级”。这对舱门、炮塔这类独立活动件成立；六轴机械臂必须肩→肘→腕逐级父化，否则转肩只有上臂动、前臂留在原地。§4 验收（[34-39 行](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/animated-assets.md#L34-L39>)）只有对称/零漂移/层级/可复现，没有活动范围、限位、全行程自碰撞。`SKILL.md` 也只说 E1 在 4c 后 5 前（[SKILL.md:34](<C:/Users/13179/.dsh/skills/blender-reference-modeling/SKILL.md#L34>)）。我到这里不知道：该按串联链还是全挂根下；交付要不要骨骼/约束；行程干涉要不要做、做到什么程度算过。

**B2 [中] 工业臂的 link 算 part 还是 support，两处说法会把人带偏。**
[levels.md:39](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/levels.md#L39>) 明确说“刚性的箱体、框架、腿是 part……机械件常常没有 support”；但 [levels.md:43](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/levels.md#L43>)、[fitting.md:73](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/fitting.md#L73>)、[SKILL.md:80](<C:/Users/13179/.dsh/skills/blender-reference-modeling/SKILL.md#L80>) 都把“手臂”当 support 的典型例子（那是人臂/护臂语境）。工业臂的臂杆是刚性铸件，按前者应是 part；按后者会被要求写 `profile_source`/`deliver`（字段见 [levels.md:102](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/levels.md#L102>)、[gate.py:64](<C:/Users/13179/.dsh/skills/blender-reference-modeling/scripts/gate.py#L64>)）。识别阶段就要拍板，拍错整棵树和构造顺序都偏。

**B3 [高] 写实金属材质没有可跑的起点。**
[SKILL.md:184](<C:/Users/13179/.dsh/skills/blender-reference-modeling/SKILL.md#L184>) 说材质“起点 `scripts/layered_material.py`”；实际 `KINDS` 的 11 个预设全是建筑材质（`tile/ridge/bed/wood/lacquer/frame/plaster/stone/stone_dark/ground/moss`，见 [layered_material.py:550-551](<C:/Users/13179/.dsh/skills/blender-reference-modeling/scripts/layered_material.py#L550-L551>)），没有金属/涂装。`materials.md` 的金属配方标着 [待验证] 且注明“护臂案例只做到几何，材质没做”（[materials.md:52](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/materials.md#L52>)）。到阶段 5 只能照文字自写节点图，没有可对照的验收样例。

**B4 [中] 检查点 D 不验枢轴/层级/自由度。**
[animation-delivery.md:23-30](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/animation-delivery.md#L23-L30>) 的 D 清单只查贴图、外部库、色彩管理、路径、隔离重开；§1（[7-12 行](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/animation-delivery.md#L7-L12>)）只查帧范围/帧率/动画通道数。一个枢轴挂错、层级断掉的 `.blend` 仍然可以过 D。任务要求“关节要能转动”，但 skill 没规定交付前拿什么证据证明这一点。

**B5 [中] 紧固件算 mount 还是 detail，会直接改变 B 阶段工作量。**
[levels.md:47](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/levels.md#L47>) 的判据是“做错了用户会不会单独指出它”；但 [gate.py:371](<C:/Users/13179/.dsh/skills/blender-reference-modeling/scripts/gate.py#L371>) 要求**每个 mount 节点**都出逐件对照（[SKILL.md:166](<C:/Users/13179/.dsh/skills/blender-reference-modeling/SKILL.md#L166>) 同）。机械臂上几十颗螺栓/螺钉若都算 mount，逐件对照的工作量会爆炸；算 detail 又要写 `route`。skill 没给工业紧固件的口径。

### 4.2 两个文件说法互相矛盾（3 条）

**C1 [中] 粗模 IoU 到底 0.8 还是 0.9。**
[SKILL.md:94](<C:/Users/13179/.dsh/skills/blender-reference-modeling/SKILL.md#L94>) 和 [fitting.md:83](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/fitting.md#L83>) 都说粗模“IoU ≈ 0.8 就停”；但 [fitting.md:15](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/fitting.md#L15>) 的表给“渲染图 / 工程图式正交视图，同机位、无遮挡 ≈ 0.9”。本任务的正/侧就是正交图，按 0.8 会过早收手，按 0.9 又和“0.8 即停”的正文冲突。

**C2 [低] “只在 A/B/C/D 停”与“开工、收官也要等”。**
[SKILL.md:54](<C:/Users/13179/.dsh/skills/blender-reference-modeling/SKILL.md#L54>) 说“只在 A/B/C/D 四个检查点停下给用户看”；[collab.md:20-23](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/collab.md#L20-L23>) 的节奏表还有“开工：要（3–5 行对齐）”和“收官：要”。口径不一致，冷读时会犹豫开工要不要阻塞。

**C3 [中] “通用篇只写怎么定阈值”与通用篇里的项目读数打架。**
[SKILL.md:226](<C:/Users/13179/.dsh/skills/blender-reference-modeling/SKILL.md#L226>) 规定“通用篇只写‘设阈值，并说明怎么定’；项目的具体取值进案例篇”；但 [geometry-math.md:65-66](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/geometry-math.md#L65-L66>)（销身 2.4 / 帽 2.8 / 0.25 倒角 → 96 退化面）、[fitting.md:30](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/fitting.md#L30>)（0.57 倍臂径）、[fitting.md:65](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/fitting.md#L65>)（残差 14→40 px）、[fitting.md:79](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/fitting.md#L79>)（28% 肌腹）都把具体项目的读数写进了通用篇。规则和正文自相矛盾，读者也分不清哪些数是“通用参考值”。

### 4.3 指向不存在的文件、节号或脚本（4 条）

**L1 [中] `kit_tiles.make_wadang` 不存在。**
[levels.md:158](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/levels.md#L158>) 以 `kit_tiles.make_wadang` 作为浮雕原语的实测出处；`scripts/` 下没有 `kit_tiles.py`，`code-index.md` 也没有这个模块（全目录只有这一处命中）。想复现这段原语的人无路可走。

**L2 [中] “特征长度 ≈ 0.7 / scale”指向的 §6 里没有这条。**
[materials.md:56](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/materials.md#L56>) 写“两层都用「特征长度 ≈ 0.7 / scale」换算成物体尺寸再定值（见 `blender-api.md` §6）”；但 [blender-api.md:53-60](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/blender-api.md#L53-L60>) 的 §6 只有 numpy 溢出、uint32 哈希、镜像法线四条，没有这条公式。[SKILL.md:186](<C:/Users/13179/.dsh/skills/blender-reference-modeling/SKILL.md#L186>) 也用了同一句，但只指回 `materials.md`。公式没有一手出处。

**L3 [高] `audit_objects` 没有对应的脚本或说明。**
[gate.py:46](<C:/Users/13179/.dsh/skills/blender-reference-modeling/scripts/gate.py#L46>) 的 `AUDITS` 是 `("eval_audit", "audit_objects", "audit_instances")`，[gate.py:389-392](<C:/Users/13179/.dsh/skills/blender-reference-modeling/scripts/gate.py#L389-L392>) 要求三项都为 `pass`；但 [SKILL.md:202-203](<C:/Users/13179/.dsh/skills/blender-reference-modeling/SKILL.md#L202-L203>) 只列了 `eval_audit.py` 与 `audit_instances.py`，[code-index.md:21-22](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/code-index.md#L21-L22>) 也只有这两个脚本。`audit_objects` 到底是哪条命令、什么输出，全篇没有说。到检查点 B 会直接卡死。

**L4 [低] `cold_check.py` + `--factory-startup` 这个组合不成立。**
[SKILL.md:204](<C:/Users/13179/.dsh/skills/blender-reference-modeling/SKILL.md#L204>) 写“全新进程从头构建一次（`cold_check.py` + `--factory-startup`）”；[cold_check.py:1-12](<C:/Users/13179/.dsh/skills/blender-reference-modeling/scripts/cold_check.py#L1-L12>) 是纯 Python 静态检查，参数只当路径（[71-76 行](<C:/Users/13179/.dsh/skills/blender-reference-modeling/scripts/cold_check.py#L71-L76>)），不认 Blender 参数。真正的冷启动命令在 [toolchain.md:139](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/toolchain.md#L139>)。

---

## 5. 项目残留（`case-*.md` 之外的通用篇）

有，而且不少。通用篇自己规定“项目具体取值进案例篇”（[SKILL.md:226](<C:/Users/13179/.dsh/skills/blender-reference-modeling/SKILL.md#L226>)），但正文里仍散着具体项目的名字和读数：

| # | 残留物 | 位置 |
|---|---|---|
| 1 | `xiuxian-gateway` / 修仙牌楼（项目名） | [toolchain.md:5](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/toolchain.md#L5>)、[toolchain.md:15](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/toolchain.md#L15>)、[levels.md:7](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/levels.md#L7>)、[levels.md:158](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/levels.md#L158>)、[layered_material.py:3](<C:/Users/13179/.dsh/skills/blender-reference-modeling/scripts/layered_material.py#L3>) |
| 2 | 牌楼工程规模：68 个网格 / 408 片瓦实例 / 22 个材质 | [toolchain.md:5](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/toolchain.md#L5>) |
| 3 | 224 件椽、63 对 → 0 | [toolchain.md:75](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/toolchain.md#L75>)、[audit_instances.py:14](<C:/Users/13179/.dsh/skills/blender-reference-modeling/scripts/audit_instances.py#L14>) |
| 4 | 瓦当 `kit_tiles.make_wadang`（项目模块名） | [levels.md:158](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/levels.md#L158>) |
| 5 | 科幻叠板护臂 / 金色护臂（案例名与识别事故） | [levels.md:69-77](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/levels.md#L69-L77>)、[gate.py:26-28](<C:/Users/13179/.dsh/skills/blender-reference-modeling/scripts/gate.py#L26-L28>)、[SKILL.md:88](<C:/Users/13179/.dsh/skills/blender-reference-modeling/SKILL.md#L88>) |
| 6 | 护臂臂径被压到 0.57 倍 | [fitting.md:30](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/fitting.md#L30>) |
| 7 | 护臂铰座残差 14→40 px、IoU 0.67 | [fitting.md:65](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/fitting.md#L65>) |
| 8 | 护臂前臂“28% 处肌腹最粗”、IoU 0.67→0.59 | [fitting.md:79](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/fitting.md#L79>) |
| 9 | 护臂腕甲外翻起点没设站 → 18 面相交 | [geometry-math.md:52](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/geometry-math.md#L52>) |
| 10 | 护臂销身 2.4 / 销帽 2.8 / 0.25 倒角 → 96 退化面 | [geometry-math.md:66](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/geometry-math.md#L66>) |
| 11 | 护臂铰座折面 18°–62°、净距 2.5 mm | [geometry-math.md:91-94](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/geometry-math.md#L91-L94>) |
| 12 | 牌楼回归 md5 `6b5f2e8c…`、133 片实例 0 对 | [code-index.md:42](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/code-index.md#L42>) |
| 13 | “护臂案例只做到几何，材质没做” | [materials.md:52](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/materials.md#L52>) |
| 14 | `default-workspace/case-gauntlet/...` 等本机项目路径（已声明不随 skill 发布） | [code-index.md:69-77](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/code-index.md#L69-L77>)、[fitting.md:26](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/fitting.md#L26>)、[geometry-math.md:96](<C:/Users/13179/.dsh/skills/blender-reference-modeling/references/geometry-math.md#L96>) |

第 14 条算“已声明的外部路径”，但冷读者仍然打不开。其余 13 条是真残留：它们不是“设阈值并说明怎么定”，而是某个具体项目的实测读数，按 skill 自己的 §8 应该待在 `case-*.md` 里。