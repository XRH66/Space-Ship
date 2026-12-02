# 派活单：SK1-fix · 冷读问题修复

> 主控：Claude（2026-12-01）。执行：DeepSeek。
> 背景：SK1 让一个零背景 agent 冷读 skill，假设任务是一台六轴机械臂。冷读报告存档在 `docs/skill_distillation/work/20_SK1_cold_read.md`，请先通读。
> 那份报告里的行号对应的是 S2 之前的旧版本。本单的每处修改**一律按锚点原文定位**，不按行号。
> 已经修掉的不用再管：
> - B1 串联关节、B4 交付验枢轴（S2-C 的 `rigkit` / `rigcheck`）；
> - L3 `audit_objects` 断链（S2-B）；
> - 26 个 `__pycache__`（已清理）。

## 0. 硬约束

1. **不碰正式 skill**：`X:\Document\deepseek-harness\skills\`、`C:\Users\13179\.dsh\skills\` 只读。合并由主控做。
2. **写作用域**：只写 `docs/skill_distillation/staging4/`（新建）。
3. **`SKILL.md` 不归你改**。凡是要改 `SKILL.md` 的地方，在汇报里列成「建议给主控」，写出锚点原文和建议句子。
4. 改脚本的方式：在 `staging4/scripts/` 放完整副本，再附一份相对正式版的 `.diff`。原有 selftest 必须仍然通过。
5. 允许跑无头 Blender 空场景（`-b --factory-startup`），只用于第 4 节的测量。不保存 `.blend`，出图只写到 `staging4/_out/`，只用 Workbench 或 Cycles CPU 小图。
6. **规则不许写成绝对**：每条新规则都要写适用范围，再给一个反例。

## 1. 主控裁定的两处矛盾

### C1 粗模 IoU 到底停在哪

`fitting.md` §0 的表已经按场景分了档：照片 / 手绘 ≈ 0.8；正交渲染图或工程图，同机位 ≈ 0.9。问题出在正文另一处（锚点：「粗模阶段：位置比例看着对、面型对（IoU ≈ 0.8）即停」），它没有分场景。

修法：改这一句，让它引用 §0 的表，写成「按 §0 表的场景口径：照片 / 手绘 ≈ 0.8，正交渲染 / 工程图 ≈ 0.9」。

### C2 停点口径

SKILL 原文是「只在 A / B / C / D 停」，`collab.md` 的节奏表却写开工和收官都「要」。

主控裁定：**开工对齐一次，再加 A / B / C / D 四个检查点；收官就是检查点 D，不另算一次停点。**

修法：改 `collab.md` 节奏表的「收官」行，写明「＝检查点 D」。`SKILL.md` 那一句由主控改。

## 2. 识别口径（B2、B5）

### B2 刚性臂杆算 part 还是 support

主控裁定：
- **support（支承体）** 指被外壳包裹、壳的形状跟着它走的东西，例如护甲里的人体肢体、外包的柱芯；
- **刚性的臂杆、箱体、框架本身就是 part**；
- 凡是拿「手臂」举 support 例子的地方，都改成「（护甲内的）人体肢体」，并补一个反例：工业机械臂的臂杆是 part。

需要逐处核对，至少包括：`levels.md` 的 support 定义与举例、`fitting.md` 的 support 拟合段。

### B5 紧固件算 mount 还是 detail

主控裁定：
- 紧固件**按组**建节点。一圈法兰螺栓、一排铆钉各算一个 mount 节点，组内规格一致；逐件对照也按组做。
- 单颗紧固件只在两种情况下单列：规格与组内其它件不同；或者用户单独指出过。
- 适用范围：工业件、载具、机械。反例：只有一两颗、尺寸显眼的装饰钉（例如家具上的一颗装饰铜钉），按单件处理。

修法：写进 `levels.md`「用户会不会单独指出它」那条判据的附近。再核对 `gate.py` 要求「每个 mount 节点出逐件对照」这条：按组建节点之后它是否成立。如果不成立，修改 `gate.py` 的提示文字（逻辑不动）。

## 3. 断链（L1、L2）

- **L1**：`levels.md` 里以 `kit_tiles.make_wadang` 作为浮雕原语的出处，但这个模块不在 skill 里。
  - 先查 `scripts/bodies.py` 的浮雕板能不能覆盖这个用途；能覆盖就改指向它；
  - 原来那条出处移进 `case-xiuxian.md`。
- **L2**：`materials.md` 里「特征长度 ≈ 0.7 / scale」指向的 `blender-api.md` §6 里并没有这条。改法见第 4 节：先实测，再用测出来的值改。

## 4. 实测：程序化噪声的特征长度（补 L2 的出处）

在无头 Blender 4.5.12 的空场景里测 Noise Texture 的特征长度与 `Scale` 的关系：

- **采样**：在物体空间取一条长直线，每 5 个 `Scale` 取值（例如 1、2、5、10、20）各采 4096 点的 `Fac`。可以用 Emission 把节点输出烘到平面图上再读像素，具体办法自定，但要可复跑。
- **特征长度怎么定**：用自相关第一次降到 1/e 的距离；也可以用第一个过零点，二选一，写明选的是哪个。
- **Detail**：至少测 `Detail=0`，以及默认值 `Detail=2`。
- **交付**：
  - 探针脚本 `staging4/probes/noise_feature_length.py`；
  - 读数表（Scale、特征长度、乘积 `长度 × Scale`）；
  - 一条按 `blender-api.md` 格式写的新条目（结论 / 版本 / 测法 / 失效条件），编号接在 #27 之后；
  - `materials.md` 改成引用这条新条目。如果实测常数不是 0.7，就用实测值替换，并在汇报里告诉主控（`SKILL.md` 里也有同一句）。

## 5. 金属材质起点（B3）

`layered_material.py` 的 `KINDS` 现在只有建筑类材质，没有金属。

- 在 `layered_material.py` 里加 3 个预设：`metal_bare`（裸钢）、`metal_painted`（涂装钢、带漆面磨损）、`metal_anodized`（阳极氧化铝）。
- 写法沿用现有预设的叠层结构（底色 → 风化 → 棱损……），金属度、粗糙度按层设置。
- 反照率、粗糙度要引用一手的 PBR 参考值来源。查不到一手来源的数值，标「待核」。
- 新增 selftest：三个预设都能建出节点树，金属度、粗糙度的取值落在声明的区间内。
- 这三个预设的状态一律标 **[待验证]**：没有经过真实项目的渲染验收。
- `materials.md` 的金属段落改成指向这三个预设，并删掉「某案例材质没做」这类项目叙事。

## 6. 项目残留清扫（C3 + SK1 报告 §5 的 14 条）

原则：通用篇只写规则、阈值以及阈值怎么定；某个具体项目的读数、项目名、本机路径，一律移进对应的 `case-*.md`。通用篇原位只留一句「例：见 `case-xxx.md` §n」。

- 先在 `case-bracer.md`（鳞甲护臂）、`case-gauntlet.md`（科幻叠板护臂）、`case-xiuxian.md`（修仙牌楼）里找证据，确定每条读数属于哪个案例。确定不了的标「待核」，并在汇报里列出。
- 来源标签可以保留，但统一成「[实测：见 `case-xxx.md`]」的形式。
- 本机项目路径（`default-workspace/...`）从通用篇删掉；需要保留的，挪进对应案例篇的「项目里的参考写法（不随 skill 发布）」小节。
- 另外一条：`detail-maps.md` 常见错表里的「左舷文字是反的」，改成「镜像侧文字是反的」。
- 脚本注释里的残留同样要清：`gate.py`、`audit_instances.py`、`layered_material.py` 头部注释里的项目名和读数。

清完后，下面这些名词在通用篇里的命中数必须为 0（`case-*.md` 除外；交叉引用的文件名 `case-*.md` 本身不算命中）：

`xiuxian`、`牌楼`、`瓦当`、`wadang`、`kit_tiles`、`椽`、`护臂`、`金色`、`臂径`、`肌腹`、`铰座`、`腕甲`、`default-workspace`、`舷`、`星舰`

## 7. 交付

在 `staging4/` 下交：
- `diffs/reference-*.md`：格式同 S2-B / S2-C，按锚点原文定位，表格中间不许插段落；
- `scripts/`：改过的脚本完整副本，以及各自的 `.diff`；
- `probes/noise_feature_length.py` 和 `_out/` 下的读数；
- `MOVED.md`：每条残留从哪里挪到了哪里（通用篇锚点 → 案例篇小节）。

汇报格式：

```json
{"brief":"SK1-fix","fixed":["C1","C2","B2","B3","B5","L1","L2","C3","leaks"],
 "ref_diffs":["..."],"scripts_changed":["..."],"selftest":{"<script>":"pass|fail"},
 "noise_feature":{"definition":"1/e|zero","detail0_const":N,"detail2_const":N},
 "moved_rows":N,"noun_grep_hits":0,"unresolved":["..."],
 "for_lead_SKILL_md":[{"anchor":"...","suggest":"..."}]}
```

交付后停下，等主控验收。
