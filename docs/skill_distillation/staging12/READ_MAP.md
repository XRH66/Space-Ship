# MF2 读后对表：每块内容去了哪

> 2026-12-02，Claude 执行（用户改派：「我觉得这次由你来做吧」）。
> 去向写 skill 里的文件和节；「已有」写现有位置，不重复收；「进 case」= `case-spaceship.md` §11d；「不收」写理由。
> 行号指 `docs/skill_distillation/work/31_*`、`32_*`、`33_*` 和 `staging11/`。

## 1. 反重力 31（材质方法）

| 内容块 | 出处 | 去向 | 理由 |
|---|---|---|---|
| 六个必问分岔 | 31 §2.1 | `materials.md` §1 ⓪ 表 | 每题配推荐答案和理由；色彩管理一题按 C6 改成「问用户用哪套视图变换」，不静默默认 AgX |
| 可直接默认的项 | 31 §2.2 | `materials.md` §1 ⓪ 末尾 | 只留跨项目成立的三条（标杆先行、70/20/10、自创须标明） |
| 五属性读取法 | 31 §3.1 | `materials.md` §1 ① | 粗糙度高光带宽三档标「目测初值」，实测值指向 `_pbr_table.md` |
| 本体与光照分离四招 | 31 §3.2 | `materials.md` §1 ① | 原样收，去掉项目名词 |
| AI 参考五类坑 | 31 §3.3 | `materials.md` §1 ① | 原样收；铁律部分已有：`SKILL.md` §1 证据三分、AGENTS 证据纪律 |
| 语义四维判据、置信三档 | 31 §4 | `semantics-details.md` §1 | 标「仅飞船案例验证」；中低置信必须附核对图，`gate.py material` 查 |
| 五步决策流 | 31 §5.1 | 并入 `materials.md` §1 推理链 | 与大纲 30 的 ⓪–⑨ 同构，不另立一节 |
| 线性 PBR 起手表 | 31 §5.2 | 进 case | C1/C2/C3：中间金属度、过暗金属底色、橡胶 Specular 0.08 都是 AgX 外观校准值；case 里每行加「通用层怎么写」 |
| 七条技术路线选型 | 31 §5.3 | `material-recipes.md` §7；`materials.md` §1 ⑦ 摘三条 | 含禁区 |
| 痕迹构思五步 | 31 §6.1 | `material-recipes.md` §1–§3 | 形态包络、五通道联动、一源三层 |
| 配方 1 拉丝 + 双尺度 | 31 §6.2 | `material-recipes.md` §4.1 | 双尺度噪波常数已有：`blender-api.md` #28 |
| 配方 2 朝向与高度 | 31 §6.2 | `material-recipes.md` §4.2 | C4：方向改用 `flow-fields.md` 的静止姿态场，物体 z 只在静止姿态与资产「上」一致时成立 |
| 配方 3 方向微划痕 | 31 §6.2 | `material-recipes.md` §4.3 | C5：标为「单一平面、方向已知」的常量场特例；固定角原值进 case |
| 配方 4 迎流三层剥漆 | 31 §6.2 | `material-recipes.md` §4.4 | 噪波阈值只打散留白、不选址（C5） |
| 配方 5 缝脏、棱磨、薄板防穿透 | 31 §6.2 | `material-recipes.md` §4.5（方法）；Pointiness 0.535–0.585 进 case | C9 |
| 配方 6 热源、透明、宏观混合 | 31 §6.2 | `material-recipes.md` §4.6；热色序以 `mechanisms/heat-tint.md` 为准 | 宏观混合着色器（行星）不收，见 33 §3.1 |
| 配方 7 多级 Bump 串联 | 31 §6.2 | `material-recipes.md` §4.7 | — |
| 解析 SDF 2.5D 体系 | 31 §6.3 | `material-recipes.md` §5（45° 倒角 SDF、半管剖面、三通道数据图）；镜像文字（难题 B）进 case + `detail-maps.md` §3 备选一条 | C7 |
| 随机化分级表 | 31 §7.1 | 通用规则进 `semantics-details.md` §4；幅度原值进 case | C12：幅度跨资产未验证；「导体金属度 ≥ 0.85」按 C1 改为 1 |
| 随机可复现 | 31 §7.2 | `semantics-details.md` §4 落地规则 1 | — |
| 知识来源、联网场景、可信度 | 31 §8 | `research.md` §5 | 可信度排成四级 |
| 双光照 + 四类机位 + 十项门禁 | 31 §9.1 | `materials.md` §1 ⑨；通道中位数门禁进 case | C6：双光照只在验收副本里做；C10 |
| 五步失配排查树 | 31 §9.2 | `materials.md` §1 ⑨ | 原序收 |
| 三个端到端实例 | 31 §10 | 不收（已有：`case-spaceship.md` §3、§6–§8） | 项目史；核心结论已在 case |
| 反模式 1 Fac 接 0..1 | 31 §11 | `material-recipes.md` §6 | C8：改为按分位定区间 |
| 反模式 2 世界坐标 Brick | 31 §11 | 已有：`materials.md` §2、`animated-assets.md` §2 | — |
| 反模式 3 大物体单层高频 | 31 §11 | 已有：`materials.md` §3 双尺度噪波 | — |
| 反模式 4 薄板 AO 穿背 | 31 §11 | `material-recipes.md` §4.5 | — |
| 反模式 5 对称战损 | 31 §11 | `material-recipes.md` §2 形态包络 | — |
| 反模式 6 直角网格、中轴线 | 31 §11 | 已有：`case-spaceship.md` 贴花审美规则 | 项目审美规则 |
| 反模式 7 Wave 冒充冲压 | 31 §11 | `material-recipes.md` §7 禁区 | — |
| 反模式 8 通道不审计 | 31 §11 | 已有：`detail-maps.md` §2、`texture_gate.py` | — |
| 反模式 9 可动件世界坐标 | 31 §11 | 已有：`materials.md` §2、`animated-assets.md` §2 | — |
| 反模式 10 只验单侧 | 31 §11 | 已有：`detail-maps.md` §3；新增 `flow-fields.md` §4 镜像侧向量属性 | — |
| 反模式 11 热更与 undo_push | 31 §11 | 已有：`pitfalls.md` 热更行、`blender-api.md` #3 | — |
| 反模式 12 迟到覆写 | 31 §11 | 已有：`collab.md` §4 | — |
| 反模式 13 假壳、全局雾 | 31 §11 | 已有：`lighting-env.md` §2–§4 | — |
| 反模式 14 光向冲突、插件残留库 | 31 §11 | 已有：`lighting-env.md` §4；新增插件一行到 §4 | 去掉插件名 |
| 最难三处 | 31 §12.1 | 已有：`collab.md`（两轮不收敛改画图）、`texture_gate.py`、`toolchain.md`（副本与租约） | — |
| 漏掉的五个维度 | 31 §12.2 | ① 镜像与枢轴约束：`materials.md` §2 + `flow-fields.md` §4；② 色彩管理：`materials.md` §1 ⓪ 问询；③ GUI 护栏与 `node.type`：已有 `blender-api.md` #5、`toolchain.md`；④ Lookdev 连续体：已有 `lighting-env.md`；⑤ 打包验真：已有 `verify_packed.py` | — |

## 2. 反重力 32 §8（拟合与拆件的四条建议）

| 内容块 | 去向 | 理由 |
|---|---|---|
| 伪圆弧自检问句 | 已有：`fitting.md` §2c | — |
| 无布尔拼装 + 半空间切 | 已有：`geometry-math.md` §2b、`boolops.py` | — |
| 连通面岛拆件 | 已有：`animated-assets.md` §1、`rigkit.split_mesh_by_islands` | — |
| Mirror 的旋转对称边界 | **新增** `animated-assets.md` §3 一条 | 34 号已复核 `M R M` 结论；skill 原来只讲遮罩，没讲哪些动作必须拆左右件 |

## 3. 反重力 33（灯光与环境）

| 内容块 | 出处 | 去向 | 理由 |
|---|---|---|---|
| 实光不吃 Mirror，须成对生成；关相机可见 | 33 §1.2 | `lighting-env.md` §1 | 新增 |
| 动画兼容、幂等重建、undo_push | 33 §1.2 | 已有：`rigkit.parent_keep_world`、`blender-api.md` #3 | — |
| `Is Camera Ray` 解耦背景与照明 | 33 §3.1(1) | `lighting-env.md` §3 | 0.1 标「仅飞船案例」 |
| 直觉反馈 → 根因表 | 33 §5 | `lighting-env.md` §4 合并四行，「发灰」行补根因 | 其余行已有 |
| 行星、云海、深海三范式 | 33 §3.1(2)–§3.3 | 不收 | 场景专属；通用原则（真介质、单主光）已在 `lighting-env.md` §3 |

## 4. MF1（staging11）

| 文件 | 去向 | 理由 |
|---|---|---|
| `cards/` 15 张（取 rework1 的 `heat-tint`、`dust`） | `references/mechanisms/<slug>.md` | 改英文 slug；引用改到新文件名；热变色色序、磨亮措辞两处修正（见 CHANGES） |
| `rework1/pbr_table.md` | `mechanisms/_pbr_table.md` | D3 改「已落地」（阳极氧化改 Coat） |
| `rework1/sources.md` | `mechanisms/_sources.md` | — |
| `rework2/flow_fields.md` | `references/flow-fields.md` 重写 | 读数全部换成 `flowfield.py -- --selftest` 的实测；补冻结、镜像两节 |
| `rework1/semantics_details.md` + `randomization.md` | `references/semantics-details.md` | 表原样搬，编号改成「PBR 表 #n」 |
| `TRIMMED.md`、`REWORK1/2.md` | 不收 | 过程记录，留在 staging11 |
| `probes/`（downslope 等） | 不收；同类检查并入 `flowfield.py` 自检 | — |

## 5. 汇总

- 行数：56（31：40，32：4，33：5，MF1：7）。脚本按表格行计数。
- 去向整行写「已有」的 15 行，不重复收；去向含「进 case」的 5 行（其中 4 行是方法进通用层、原值进 case）；不收 4 行。
- 31 §12.2 一行里五项分别落到已有和新增位置，未计入上面三类。
