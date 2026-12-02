# 派活单：S2-C · 贴图、装配、镜像文字、剪影掩膜——剩下 7 个脚本

> 主控：Claude（2026-11-30）。执行：DeepSeek。
> 前情：S2-A 清点、S2-B 实现（11 个脚本）已经验收，并合并进正式 skill。本单做 `staging2/REMOVED.md` §1 里延后的 7 个脚本。
> 清点表沿用 `docs/skill_distillation/staging2/00_inventory.md` 的 A.10–A.14（MK-02、AN-01/02、TX-01..07、RG-01..05、DC-01..05），不用重新清点。**但行号以当前文件为准，动手前先核对一遍**，有偏移就在汇报里列出。
> 本单一段做完，不设中途停点；交付后停下，等主控验收。

## 0. 硬约束

S2 原单（`briefs/S2_algorithm_distillation.md`）§0 的 7 条全部继续有效。另外：

1. **写作用域**：只写 `docs/skill_distillation/staging3/`（新建）。可以把 `staging2/parity/_harness.py`、`_aggregate.py`、`run_all.ps1` 复制过去改用，但不许改 `staging2/` 下的任何文件。
2. **原版脚本有导入副作用，禁止直接 import**：
   - `tools/gen_tex_side_cargo.py`、`tools/gen_tex_side_eng.py` 没有 `if __name__` 保护，模块顶层就会把贴图写回项目目录。一旦 import，就会覆盖封版贴图。
   - 对拍取原版函数时，必须用 `ast` 只摘出所需的 `def`，以及它们依赖的模块级常量赋值，然后在隔离的字典里 `exec`。**不许执行任何顶层语句。**
   - 每个对拍测试开头都要装硬护栏：把 `PIL.Image.Image.save` 包一层，目标路径不在 `staging3/` 下就抛异常；bpy 类测试再加上 `bpy.ops.wm.save_as_mainfile = None`。
   - 其余带 `__name__` 保护的原版（`export_detail_anchors`、`rig_ship`、`measure_assemblies`、`gen_tex_top_*`、`gen_tex_side_fwd_pod`、`gen_tex_hull_emissive`）可以 import，护栏照装。
3. **出图**：只允许 Workbench，只写到 `staging3/parity/_out/`；不保存 `.blend`；不碰活 GUI。
4. **单文件约 400 行就拆**（`detail_tex` 预计要拆成两个，清点时已经说过）。
5. **`purpose` 口径统一**：贴图侧的浮雕算子（开槽、百叶、铆钉、垫高）同样要求仅限关键字的必填 `*, purpose`。直接复用 `detailgen.PURPOSES` / `detailgen.check_purpose`（从 `staging2/scripts/detailgen.py` 复制过来同级引用），不许另写一套枚举。

## 1. 七个脚本

| 脚本 | 依赖 | 清点行 | 要点 |
|---|---|---|---|
| `detail_tex.py` | numpy + PIL | AN-02、TX-01..04 | `Projector`：世界两轴 → 像素 u/v，翻转方向、哪个轴朝上全部参数化，**无默认值**。SDF（多边形 / 线段 / 旋转盒）、浮雕三场（height / AO / curvature）、两尺度模糊差出棱线、RGB 通道合成（含中性值与 `clip`） |
| `detail_decal.py` | PIL | TX-05..07 | 描边文字（字距）、chevron、45° 警示条、barcode 块、单侧 Logo 层、半分辨率预览合成、core + halo 自发光打包。字体路径作为参数传入，缺字体时走 `load_default`。**项目的贴花审美规则（禁网格、禁中轴长线等）不写进脚本**，进案例篇 |
| `anchor_export.py` | bpy + PIL | AN-01 | 求值网格 → 逐对象 bbox；按世界法向阈值过滤面；输出归一化 2D 多边形和 1:1 网格底图。法向阈值、投影轴、配色全部参数化 |
| `rigkit.py` | bpy | RG-01..05 | 连通岛拆分、换父保持世界矩阵、镜像零点体系、对称误差实测、材质坐标改写为物体空间。`route_by(predicate)` 只留接口，项目的 `PIVOT_SPECS` 进案例篇。**另有 §2 的三项新增** |
| `decalsafe.py` | numpy | DC-01..04 | 8 连通标记、文字框门禁、跨图共享翻转中心（并查集）、框内翻转与逐字节复核。命名一律用「镜像侧 / 源侧」，不用船舷词 |
| `decalbake.py` | bpy | DC-05 | 把 MIRROR 修改器烘成绕指定轴的真拷贝，并校验岛数、每岛顶点数、外表面法线。项目里的断言改成参数 |
| `maskrender.py` | bpy | MK-02 | Workbench 平涂、透明底、正交相机渲三视 RGBA 掩膜；从求值网格取特征点。输出能直接喂给 `silhouette_iou.compare` |

每个脚本都要带 `--selftest`（合成数据），并配一个对拍测试（对项目原版）。对拍方案照清点表那一列做，判据不许放宽。

## 2. `rigkit` 的三项新增（来自 SK1 冷读，原版里没有）

SK1 用一台六轴机械臂冷读 skill，查出了下面三个问题。本项目的装配是 15 个枢轴平挂在根节点下，所以原版代码没有覆盖到。

1. **串联关节链**：`add_pivot(name, location, axis, parent=None)`。`parent` 可以是另一个枢轴，从而构成「肩 → 肘 → 腕」这样的链。
   - selftest 要求：转父枢轴，整条子链刚性跟随；转子枢轴，父级不动；非后代一律不动。误差 1e-9。
2. **枢轴证据报告**：`pivot_report(root, test_angle)`。逐个枢轴转动测试角，然后报告：
   - 层级路径、轴向、活动范围（读枢轴上的自定义属性 `range_deg`，没有就写 `null` 并标记）；
   - 后代是否刚性跟随，非后代是否零位移；
   - 对象空间材质的漂移量。
   - 输出 JSON，可以直接作为交付证据。
3. **行程干涉扫描**：`sweep_interference(pivot, lo_deg, hi_deg, steps)`。在行程内按步长采样，每一步用 `meshquery.overlap_pairs` 查子树与其余对象之间的干涉，报告出现干涉的角度区间和对象对。
   - selftest：两块板加一个铰链，已知在某个角度相撞，要求报出这个角度区间。

这三项没有项目原版可对拍，状态标 [自检]，不标 [对拍]。

## 3. reference 的 diff（格式同 S2-B，按锚点原文定位，不写行号）

| 文件 | 改什么 |
|---|---|
| `detail-maps.md` | A / B / C 三步各挂上对应脚本和函数；补上通道契约的代码出处 |
| `animated-assets.md` | ① §1 层级的说法：「独立活动件挂根下；串联机构逐级父化」，各给一个例子；② §4 验收加上「枢轴证据报告」与「行程干涉」两项，写明用哪个函数；③ 镜像零点与连通岛拆分挂上 `rigkit` |
| `animation-delivery.md` | 检查点 D 清单加一条：资产含可动件时，附 `pivot_report` 的输出。D 之前的阶段负责这件事，这里只核对它在不在 |
| `code-index.md` | 登记 7 个新脚本，体例同 S2-B 的「几何原语层」子表 |
| `case-spaceship.md` | 原函数 → 新脚本:函数的对照表（续 §11c 的表）；项目专有的枢轴表、调色板、画布常量、贴花审美规则 |

注意：
- 上表以外的文件不动。SK1 查出的其余问题由下一单处理，本单不碰。
- **规则不许写成绝对**：每条新规则都要写适用范围，再给一个反例。

## 4. 删减清单

在 `staging3/REMOVED.md` 中写明：原版里没抽进来的功能各自去了哪里，或者为什么不收。体例同 `staging2/REMOVED.md`。

## 5. 项目名词自查

清单同 S2 原单 §3，另加：`portflip`、`SHIP_ROOT`、`舷`、`hull`、`cargo`。

## 6. 交付

运行 `staging3/parity/run_all.ps1`，全部通过后再汇报：

```json
{"brief":"S2-C","scripts":["..."],"line_counts":{"<script>":N},
 "selftest":{"<script>":"pass|fail"},"parity":{"<script>":"pass|fail|n/a"},
 "selftest_total":N,"parity_total":N,"parity_failed":0,
 "rigkit_new":{"chain":"pass|fail","pivot_report":"pass|fail","sweep":"pass|fail"},
 "line_drift":["<原版文件:旧行号→新行号>"],
 "ref_diffs":["..."],"removed_rows":N,"noun_grep_hits":0,
 "save_guard_tripped":0,"open":["..."]}
```

再附一句：哪个脚本抽得最没把握，原因是什么。

**对拍不过不许交付；`save_guard_tripped` 不为 0 也不许交付**（不为 0 说明有原版代码试图往外写文件）。
