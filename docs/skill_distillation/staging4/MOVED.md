# MOVED：SK1-fix 项目残留的去向（含 rework1 的撤回）

> 口径（rework1 修正版）：通用篇 = `references/*.md`（`case-*.md` 除外）。搬走的是**项目名 / 项目读数 / 本机路径与项目模块名**；
> **领域名词作举例保留**（椽、飞椽、瓦当、斗拱、翼角、铰座、护甲、机械臂……），结构举例（如一座牌楼的构件树）也留在通用篇，只要不写项目名、不带项目读数。

## 一、整块的搬动

| # | 搬走的东西 | 通用篇原位（锚点） | 案例篇落点 |
|---|---|---|---|
| 1 | `code-index.md` 的「项目里的参考写法」整节（5 行路径表 + 前提） | `code-index.md`「## 项目里的参考写法（不在 skill 里…）」 | `case-gauntlet.md` 附 B、`case-bracer.md` 附「项目里的参考写法」、`case-xiuxian.md` 附 C |
| 2 | `fitting.md` §1 的相机参考写法路径 | `fitting.md` §1「- 代码：`scripts/camkit.py`…」 | `case-gauntlet.md` 附 B 第 2–3 行 |
| 3 | `geometry-math.md` §7 的 `gen2.py` `band()` 用法 | `geometry-math.md` §7「- 代码：`scripts/parts.py`…」 | `case-gauntlet.md` 附 B 第 1 行 |
| 4 | 浮雕原语的项目出处 `kit_tiles.make_wadang` | `levels.md` §5「**浮雕原语** [实测：…]」 | `case-xiuxian.md` 附 B |

## 二、逐条读数的搬动（原位只留「见 case-xxx.md」或去数字）

| # | 读数 | 通用篇原位 | 案例篇落点 |
|---|---|---|---|
| 5 | 工程规模 68 网格 / 408 片瓦实例 / 22 材质 | `toolchain.md` 通道节首 | `case-xiuxian.md` 附 A 第 1 行 |
| 6 | 转角阵列 224 件、63 对 → 0 | `toolchain.md` 阶段表「实例 / 件间干涉」行；`scripts/audit_instances.py` 头部 | `case-xiuxian.md` 附 A 第 2 行 |
| 7 | 转角五方案对比（五档读数） | `toolchain.md` 阶段表「结构歧义 / 方案族」行 | `case-xiuxian.md` 附 A 第 3 行 |
| 8 | 山面檐抬平后仍差约 9 px | `math-form.md` 3.7 | `case-xiuxian.md` 附 A 第 4 行 |
| 9 | 原语回归逐字节相同（md5） | `code-index.md`「回归：…」 | `case-xiuxian.md` 附 A 第 5 行 |
| 10 | σ 下限 160 / 350、取整后 −38 mm 交叉 | `pitfalls.md` 顺滑后 3D 审计行、取整复查行 | `case-xiuxian.md` 附 A 第 6 行 |
| 11 | 檐口首片用公式外推接不上、改射线后接上 | `pitfalls.md` 檐口首片修法行 | `case-xiuxian.md` 附 A 第 7 行 |
| 12 | E1 翼角收拢段檐椽 264 对穿插 | `pitfalls.md` 实例化构件修法行 | `case-xiuxian.md` 附 A 第 9 行 |
| 13 | 臂径压到 0.57 倍、视线顺着臂轴 | `fitting.md` §2；`pitfalls.md` 用眼调参行 | `case-gauntlet.md` 附 A 第 1 行 |
| 14 | 铰座残差 14 → 40 px、IoU 0.67 | `fitting.md` §4；`pitfalls.md` 剪影 / 特征点打架行 | `case-gauntlet.md` 附 A 第 2 行 |
| 15 | 28% 肌腹固定先验 → IoU 0.67 → 0.59 | `fitting.md` §5 | `case-gauntlet.md` 附 A 第 3 行 |
| 16 | 腕甲外翻缺站 → 18 面相交 | `geometry-math.md` §3；`pitfalls.md` 相似放大外翻行 | `case-gauntlet.md` 附 A 第 4 行 |
| 17 | 肋纹壳加密站 0.6 mm → 倒角自交 | `geometry-math.md` §4 | `case-gauntlet.md` 附 A 第 5 行 |
| 18 | 夹紧法 19.8° / 21.4° → 自交 | `geometry-math.md` §5 | `case-gauntlet.md` 附 A 第 6 行 |
| 19 | 销身 2.4 / 帽 2.8 / 0.25 倒角 → 96 退化面 | `geometry-math.md` §5；`pitfalls.md` 回转小件行 | `case-gauntlet.md` 附 A 第 7 行 |
| 20 | 尾板没进净距 → 29 面相交 | `geometry-math.md` §6；`pitfalls.md` 上层新子块行 | `case-gauntlet.md` 附 A 第 8 行 |
| 21 | 铰座折面 18°–62° | `geometry-math.md` §7 第 1 步 | `case-gauntlet.md` 附 A 第 9 行 |
| 22 | 离上一层前缘净距 2.5 mm | `geometry-math.md` §7 第 4 步 | `case-gauntlet.md` 附 A 第 10 行 |
| 23 | 叠板层间 −5 到 −11 mm、椭圆比 0.998 | `pitfalls.md` 多层折面件行 | `case-gauntlet.md` 附 A 第 11 行 |
| 24 | 站间穿进支承 54 / 15 面、唇段 6 站 | `pitfalls.md` 站间穿进支承行 | `case-gauntlet.md` 附 A 第 12 行 |
| 25 | 肋纹壳加密站后倒角自交 4 处 | `pitfalls.md` 加密放样站行 | `case-gauntlet.md` 附 A 第 13 行 |
| 26 | 项目生成脚本近 600 行 | `pitfalls.md` 脚本越写越长行 | `case-gauntlet.md` 附 A 第 14 行 |
| 27 | 叠放件 72 对互穿、kit 横弯 R46、臂面半径 29–53 | `pitfalls.md` 叠放件行 | `case-bracer.md` 附 第 1–2 行 |
| 28 | 包边四角 57 处自交（剔站 0.45 × 截面宽） | `pitfalls.md` 沿路径放样行 | `case-bracer.md` 附 第 3 行 |

## 三、只改名 / 去词、不搬内容的（原位直接改）

| 通用篇位置 | 改成 |
|---|---|
| `detail-maps.md` §4 常见错「左舷文字是反的」 | 「镜像侧文字是反的」（本单点名） |
| `levels.md` §0 标题里的项目名 | 「一座牌楼按 … 拆」（保留领域说法，去项目名） |
| `levels.md` §1b 标题戳「[实测：科幻护臂]」 | 「[实测]」 |
| `materials.md` 金属段的项目叙事 | 删掉，改成三个预设 + `[待验证]` |
| `materials.md` 双尺度噪波的「0.7 / scale」 | 实测常数 0.53 / 0.45（见 `blender-api.md` #28） |
| `toolchain.md` 通道节标题与头图里的项目名 | 「牌楼与两个护臂项目」 |
| `toolchain.md` 坑表里的 `ZW_Col` 与 68 / 1672 / 455 / 408 | 通用说法（立柱集合、几十面上千面、几百个孤立点） |
| `math-form.md` 3.1 / 3.7 的 `xiuxian`、`修仙牌楼` | 「某项目」「某牌楼案例」 |
| `scripts/gate.py` 头部、NODE_T 模板、`--selftest` 假数据里的项目名 / 金色 / 护臂 | 安装件被当成板的一段 / 甲片（逻辑未动） |
| `scripts/audit_instances.py` 头部「修仙牌楼 C2 … 224 件椽」 | 「一次转角阵列回归 … 见 `case-xiuxian.md`」 |
| `scripts/layered_material.py` 头部「xiuxian-gateway R8 / R8b（古建牌楼…）」 | 两类预设的说明（建筑类 / 金属类），项目名与读数全部去掉 |

## 四、撤回的过度清扫（rework1）

上一版把**领域名词当项目标识一起清了**（椽→杆件、瓦当→饰面件、铰座→安装座），通用篇反而读不懂。下面 24 处只做领域词替换、不涉及项目名或读数的 hunk **整条撤回**，文字回到原文：

| # | 文件 | 撤回的 hunk |
|---|---|---|
| 1 | fitting.md | §0 表：细模及格线的读数指向案例篇（护臂 → case-gauntlet.md） |
| 2 | fitting.md | §3 已知形：环的读数去项目名（护臂 → 实例） |
| 3 | fitting.md | §4 特征点项举例（铰座角 → 安装件的角） |
| 4 | levels.md | §0 举例：换成通用树（牌楼树 → 基座/立板/面材树） |
| 5 | levels.md | 件上的件（铰座 → 安装座） |
| 6 | levels.md | §1 八问表例列（瓦当 / 吻兽 / 叠板 → 端头浮雕件 / 折面板） |
| 7 | levels.md | §1b 自检表（叠板 / 铰座 → 折面板 / 安装件） |
| 8 | levels.md | §2 规则构件举例（瓦、椽、斗拱 → 面材、阵列杆件、制式联接件） |
| 9 | levels.md | §3/§4 清单表（椽 → 栏柱、栏柱 → 望柱） |
| 10 | levels.md | §4 对称与台地浮雕两行（瓦当 → 团花 / 莲瓣） |
| 11 | levels.md | §5 分诊举例（瓦当花 → 八角花） |
| 12 | levels.md | §5 纹样教训（瓦当那次的教训 → 浮雕那次的教训） |
| 13 | geometry-math.md | §6 弯曲支承上的直杆（椽、龙骨 → 龙骨、成排杆件） |
| 14 | geometry-math.md | §7 标题（铰座 → 安装座） |
| 15 | code-index.md | parts 行状态列（铰座 / 销 / 铆钉 [实测，抽自护臂] → 安装座 …） |
| 16 | code-index.md | 跨领域用例表（屋面 / 瓦当 / 椽 / 护臂叠板 / 铰座 / 手臂 → 面材 / 端头件 / …） |
| 17 | math-form.md | 3.5 σ 下限第二关（椽子 → 成排杆件） |
| 18 | pitfalls.md | 檐口首片（瓦 / 瓦当 → 第一片 / 第二片） |
| 19 | pitfalls.md | 硬朗的板做成软柱行（科幻护臂叠板 → 叠板做成了等参线环） |
| 20 | pitfalls.md | 叠放件修法末尾（与两层椽是同一条规律 → 与下面"两层杆件叠压"） |
| 21 | pitfalls.md | 方案 A 漏构件行（山面椽底棱 → 侧面杆件的底棱） |
| 22 | pitfalls.md | 实例化构件行（椽、瓦 → 成排杆件、面材） |
| 23 | pitfalls.md | 辅助线代理行（翼尖有没有椽 → 有没有杆件） |
| 24 | pitfalls.md | 整体剪影 / 用户说造型不对行（科幻护臂 / 铰座 / 叠板 → 安装件 / 板面） |

另外两条是**重写而不是撤回**：`case-xiuxian.md` / `case-gauntlet.md` 的文末附录收窄了——构件树、八问表例列、1b 自检表都回到通用篇了，附录只留项目读数、模块名与本机路径。

## 五、没有搬、也没改的（超本单范围，留给主控定）

| 位置 | 内容 | 备注 |
|---|---|---|
| `SKILL.md` | §1 常见错与 §4b 的护臂举例、§5 的「0.7 / scale」 | `SKILL.md` 不归本单改，建议见汇报 `for_lead_SKILL_md`；「铰座 → 安装座」那两条建议已按 rework1 撤掉 |
| `scripts/roofkit.py` 等模块注释 | 仍带领域词 | 本单只点名清 `gate.py` / `audit_instances.py` / `layered_material.py` 的头部；`roofkit.py` 本来就被 SKILL §8 登记为「领域包」 |

## 六、名词复核的实际口径

```text
范围      references/*.md（排除 case-*.md）
预处理    先剔除形如 case-xxx.md 的交叉引用文件名，再按子串计数
词表      xiuxian 修仙 叠板护臂 鳞甲护臂 金色护臂 星舰 kit_tiles make_wadang default-workspace 舷
结果      全部命中 0（逐词明细见 _out/noun_grep.txt）
```

旧词表（含 牌楼 / 瓦当 / 椽 / 护臂 / 铰座 / 腕甲 等纯领域词）现在有 105 处命中，**这是 rework1 要求的**：领域词留在通用篇作举例，只清项目名、读数与路径。