# 派活单：S1 · skill 整合——按框架复盘本项目，再起草增量稿

> 主控：Claude（2026-11-30）。执行：Codex 中的 DeepSeek。
> **先读框架**：[`docs/skill_distillation/00_FRAMEWORK_v1.md`](../docs/skill_distillation/00_FRAMEWORK_v1.md)。它定方向、边界和文件布局，本单只规定怎么整理。
> 老大已定三条：skill 保持**通用的照参考图建模方法论**，这艘船只作为一个案例；灯光和环境是**主线完成后可选的附加环节**，不进主线；框架由主控定，执行方按框架整理。
> 本单分两段。**第一段做完必须停下汇报**，等主控回复「继续 S1-B」后，才能开始第二段。

## 0. 硬约束

1. **不碰正式 skill**：禁止写 `C:\Users\13179\.claude\skills\` 和 `C:\Users\13179\.dsh\skills\` 下的任何文件，只许读。合并进正式 skill 由主控来做。
2. 写作用域只有 `docs/skill_distillation/work/`（第一段）和 `docs/skill_distillation/staging/`（第二段），两个目录都由你新建。其它文件一律只读。
3. 不碰活 GUI（不准运行 `gui_open.py`、`gui_restart.py`，不准连 9876/9877）；不打开任何封版 `.blend` 写入；本单不需要渲染。
4. API 复测用无头 Blender：`X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup --python <脚本>`。脚本只能在空场景或内存里建东西，**不准保存**。脚本放 `docs/skill_distillation/work/probes/`。
5. 不准改框架。认为框架有错，写进交付物的「框架异议」一节，并附上证据。
6. 每条结论都要带来源，格式是「文件:行号」或「D 编号」。找不到来源的，标「待核」，不准凭印象补。

## 1. 第一段（S1-A）：复盘取证

读这些材料：
- `DECISIONS.md`（D001–D052，全部）
- `WorkLogs/` 下全部工作记录，以及 `WorkLogs/Index.md`
- `Handoffs/` 下 4 份交接
- `ProjectStatus.md`
- `AGENTS.md`
- `briefs/README.md`，再按需抽读派活单
- `docs/` 下的规范文档
- 审计 `WorkLogs/WorkLog202611300710收官复核与文档同步审计.md`
- 反重力文档 `docs/skill_distillation/01..03`
- 现有 skill 的 `SKILL.md` 与 `references/`（只读，用来判断「已覆盖 / 未覆盖」）

产出 4 份文件，都放在 `docs/skill_distillation/work/`。

### A1 `10_timeline.md`：实际流程时间线

- 按时间顺序，一行一个阶段或里程碑。
- 列：时间 / 实际在做什么 / 对应框架哪一步（0–8、4a、4c、5b、E1–E3、X1–X6）/ 产物路径 / 来源。
- 结尾写一段：实际流程和框架顺序哪里不一致（例如 E1 装配实际发生在材质之后），这种不一致造成了什么后果。

### A2 `11_rework_ledger.md`：返工与纠偏台账（本单最重要的产物）

- **收录范围**：一切返工、纠偏、自我更正、方案作废、审计发现。
- **线索**：
  - D 条目标题或正文里出现「纠偏 / 更正 / 修订 / 取代 / 作废 / 废除 / 红线」的；
  - WorkLog 里打回、重做的；
  - 一版接一版重出的派活单，例如 `B0_mid08_v9 → v13f`、`rework1–3f`；
  - 审计的 H、P、C、M 各项。
- **每条一行，列如下**：

  | 列 | 内容 |
  |---|---|
  | ID | 自编 |
  | 现象 | 当时看到了什么 |
  | 根因 | 一句话 |
  | 发现者 | 老大 / 主控 / 执行代理 / 审计 |
  | 代价 | 返工了几版、几小时，或污染了什么 |
  | 本该在哪一步拦住 | 框架步号 |
  | 能拦住它的规则 | 写成通用句式，不带项目名词 |
  | 现有 skill 是否已有 | 有：写出 文件:行号；没有：写「无」 |
  | 来源 | 文件:行号 或 D 编号 |

- **成功经验也要收**：做法有效、值得固化的，在「现象」列以「【成功】」开头。例如派活单范式、评审叠图让人逐条否决、手绘白线定稿。

### A3 `12_lesson_map.md`：教训到 skill 的落点映射

- 把 A2 的「能拦住它的规则」去重合并，每条写清 5 件事：
  1. 落到框架 §3 文件布局里的哪个文件、哪一节；
  2. 通用规则，还是只放进案例篇（给出建议，最后由主控裁定）；
  3. 可信度标记：[已验证] / [实测] / [自检] / [待验证]；
  4. 与现有 skill 冲突还是互补；冲突的话，写出冲突的 文件:行号；
  5. 来源，指向 A2 的 ID。
- 反重力文档 01–03 里每个可以收的点也要逐条映射。收不了的（项目专有、事实错误、重复），写明理由。

### A4 `13_api_factcheck.md`：Blender API 结论复测

- **对象**：反重力 doc03 第一节的 20 条，加上 D047、D049、D050、D051 里的 API 结论。
- **方法**：每条写一个最小无头复测脚本，放 `work/probes/`。
- **每条记录**：原说法 / 复测脚本 / 输出原文 / 结论（成立 / 部分成立 / 不成立 / 无法无头复测）/ 正确写法。
- **主控已测出 5 条有误**，你要复测确认，**不能直接照抄**：
  - doc03 #1：「4.2 不含 sm_120」与安装包实物不符，4.2.9 里有 `kernel_sm_120.cubin.zst`；
  - #9：贴图热更配方里，`images.remove` 会清空节点的 image，必须回绑；`[0,0]` 的真实成因是源路径失效；
  - #13：Glare 的 threshold/mix 是静默失效，size 仍然生效；mix 对应的是 Strength 端口；默认类型是 STREAKS；
  - #16 / D049：镜像符号公式只在部件不绕 Y/Z 旋转时成立；「Normal.X>0.65 锁右舷」也会选中左舷朝 +X 的内侧面；
  - #20：NumPy 溢出真正起作用的是显式转 uint32，不是 errstate；Blender 自带的 numpy 是 1.26。
- **次要条目**：Material Preview 下要看 `use_scene_lights`；`volume_bounces` 默认就是 0；Light Linking 没有「排除集合」这种对象；启动场景相机的 clip_end 是 100 m。
- 只有「成立」的条目才能进第二段的 `blender-api.md`，并写明 Blender 版本和测法。

### S1-A 交付汇报（停在这里）

```json
{"brief":"S1-A","timeline_rows":N,"rework_rows":N,"success_rows":N,"lessons":N,"lessons_generic":N,"lessons_case_only":N,
 "api_checked":N,"api_hold":N,"api_wrong":N,"framework_objections":["..."],"gaps":["没读到或无法溯源的"]}
```

再附一段：**你认为框架最可能漏掉的一类教训**是什么，并给出证据。

## 2. 第二段（S1-B）：起草增量稿（等主控回复「继续 S1-B」后才开始）

在 `docs/skill_distillation/staging/` 下，按正式 skill 的目录结构起草（`SKILL.md`、`references/`、`scripts/`）。

1. **`SKILL.md`**：
   - 以现有正式版为底稿，复制一份，在副本上做增量修改；
   - 按框架 §2.1 逐项改，并新增 §11 贯穿纪律；
   - **总行数不超过 260**；
   - 另交 `SKILL.diff.md`，逐节列出改了什么、依据是 A3 的哪几条。
2. **新篇**：按框架 §3 写 `scale-up.md`、`detail-maps.md`、`animated-assets.md`、`lighting-env.md`、`animation-delivery.md`、`collab.md`、`blender-api.md`、`case-spaceship.md`。
   - `lighting-env.md` 和 `animation-delivery.md` 的 E3 部分，文件头要写明：**这是主线交付后、由用户选择是否进行的附加环节**。
3. **改篇**：`toolchain.md`、`pitfalls.md`、`materials.md`、`geometry-math.md` 交 diff 形式，写明原文位置和新增内容，**不要整篇重写**。
4. **脚本**：起草 `texture_gate.py`、`verify_packed.py`，自带合成数据 selftest，标 [自检]。修改 `layered_material.py:606`、`polys_bpy.py:37`，把按显示名查节点改成按类型查，交 diff 形式。
5. **写作规则**：严格按框架 §4。重点有三条：
   - 除 `case-spaceship.md` 外，零项目名词。交付前用 grep 自查以下词，命中数必须为 0：`老大`、`D0`、`MID08`、`SPD_`、`FWD_`、`ENG_`、`A1.A`、`土星`、`Saturn`、`反重力`、`Antigravity`、`DeepSeek`、`X:\`、`PID`；
   - 每条规则都能在 A3 里找到出处；
   - 写判断，不写流水账。

### S1-B 交付汇报

```json
{"brief":"S1-B","skill_md_lines":N,"new_refs":["..."],"diffs":["..."],"scripts_selftest":{"texture_gate":"pass|fail","verify_packed":"pass|fail"},
 "project_noun_grep_hits":0,"unsourced_rules":0,"open":["..."]}
```

再附一句：**哪一篇最可能写偏了**，原因是什么。
