# 派活单：SK2-fix · 第二次冷读问题修复

> 主控：Claude（2026-12-01）。执行：DeepSeek（沿用 SK1-fix 会话，diff 体例照旧）。
> 冷读报告存档在 `docs/skill_distillation/work/21_SK2_cold_read.md`，请先通读。行号以正式目录当前版本为准；**修改一律按锚点原文定位**。
> 正式 skill 只读：`X:\Document\deepseek-harness\skills\blender-reference-modeling\`。只写 `docs/skill_distillation/staging5/`（新建）。`SKILL.md` 不归你改，要改的写进 `for_lead_SKILL_md`。
> 新规则都要写适用范围，再给一个反例；不许写成绝对。

## 1. 工具上手（报告卡点 1–3、8、10、11）

1. **在 Blender 里导入 skill 脚本**：在 `toolchain.md` 的无头 / GUI 通道附近加一小节，给出可直接复制的写法：
   - `sys.path.insert(0, <skill>/scripts)`；
   - 说明为什么要加：`--python` 只把被执行脚本自己的目录放进 `sys.path`，从项目自己的 `build.py` 里 import skill 脚本时就找不到；
   - 写明 skill 目录在本机怎么找（作为参数传入或用环境变量，**不写死本机路径**）。
2. **Blender 退出码**：先实测，再写结论。
   - 测法：无头空场景跑一个会抛异常的脚本，分别看不加 `--python-exit-code 1` 和加上它时的退出码。
   - 测完写一条 `blender-api.md` #29，格式同前（结论 / 版本 / 测法 / 失效条件）。
   - `toolchain.md` 里所有无头命令模板都补上 `--python-exit-code 1`。
   - `SKILL.md` 里同样的命令列进建议。
3. **统一自检调用**：在 `code-index.md` 开头加一张「怎么跑自检」小表，包括：
   - 纯 Python 脚本怎么跑；bpy 脚本怎么跑（参数放在 `--` 之后，带 `--python-exit-code 1`）；
   - 哪几个脚本是例外：`ref_trace.py` 用子命令 `selftest`；`primitives_selftest.py` 直接运行；
   - 哪几个脚本没有自检，以及为什么（`cold_check`、`polys_bpy`、`shot_rig`、`audit_instances`）；
   - 跑自检时用 `python -B` 或环境变量 `PYTHONDONTWRITEBYTECODE=1`，避免在 skill 目录里留下 `__pycache__`。
4. **`ref_trace.py` 加 `--selftest` 别名**：原子命令 `selftest` 保留，行为不变。
5. **`rigcheck_selftest.py` 要能直接跑**：文件开头把自身所在目录插进 `sys.path`，并加上 `if __name__ == "__main__"` 入口。直接运行和经 `rigcheck.py --selftest` 运行，结果必须一致（21/21）。
6. **`cold_check.py` 补用法**：在 `code-index.md` 该行写明调用方式（`python cold_check.py <构建目录或文件>`）和它查什么。

## 2. 层级与坐标空间（卡点 4、7）

主控裁定：**层级按「谁带着它动」来定，不按「它自己动不动」来定。**
- 独立活动件，挂在它所在总成的枢轴下；总成本身不动，才挂根。
- 例：会回转的上车上的驾驶室门，挂在回转枢轴下；整车不动的舱门，挂在根下。

落实：
- 改 `animated-assets.md` §1 关于「独立活动件直接挂根下」的说法，并补上上面这个例子。
- 「可动件用物体空间材质」的范围扩大到**一切会随某个枢轴运动的件**，包括自己不动、但随父总成一起转的件，例如机棚随上车回转。
- 同步修改 `materials.md` 里「静止件可以用世界坐标」那一条，以及 `animated-assets.md` §2 里「件从不离开原点」的反例：写明判据是「它的父链上有没有枢轴」。

`SKILL.md` E1 那一行的二分法，写进建议。

## 3. 材质改色的措辞（卡点 5）

在 `materials.md` 里写清两种改法的区别：
- **项目改漆色**：在调用时传覆盖参数，例如 `layered_material.build("metal_painted", name, paint=(…))`。不改预设本体，不需要改 `METAL_DECL`，也不影响自检。
- **改预设本体**（`PRESETS` 里的数值）：才需要同步修改 `METAL_DECL`。

至少给一个改成黄色涂装的调用示例。示例颜色标「示例值，按参考取色」。

## 4. 阶段 1 的读数写到哪里（卡点 6）

`SKILL.md` 里「阶段 1 量到的数字直接写进 `gate/measure.json`（阶段 3 再补全）」，和阶段表里「measure 闸门属于阶段 3」，冷读者不知道阶段 1 该不该跑 `gate.py measure`。

请给出建议句，说明阶段 1 只记读数、不过闸，到阶段 3 补全后才跑 `gate.py measure`。如果 `levels.md` 或 `fitting.md` 里有同样的说法，一并改。

## 5. 履带式闭合链（卡点 9）

**不写新原语。** 在 `code-index.md`「还没抽的原语」里登记一条：沿闭合路径等弧长排件，并且转弯处两端姿态要匹配（履带、链条、传送带）。写明现有原语可以怎么拼（例如 `sweep` 的闭合路径加上 `arrange` 的弧长采样），以及拼的时候要注意什么。状态标 [待验证]。

## 6. 残留（报告 §6）

- `toolchain.md` 开头那句工程规模读数，移进 `case-xiuxian.md`，通用篇只留规则。
- `math-form.md` 里「某牌楼案例的 ref02 仰拍 … 约 9 px」，读数移进 `case-xiuxian.md`。
- `scripts/examples/ref02_refit.py`：在文件头写明「案例脚本：常数是 `case-xiuxian` 的读数，只作写法参考，换项目必须全部重量」。`code-index.md` 对应行同样标「案例脚本」。不删、不挪。
- `toolchain.md` 里的插件端口和接口示例（`:9876` 等）：报告已经认定它们自带「作者本机示例」声明，保持不动。

## 7. 交付

在 `staging5/` 下交：
- `diffs/`：体例同 SK1-fix，锚点原文加替换后全文；
- `scripts/`：改过的脚本完整副本，以及各自的 `.diff`；
- `probes/`：退出码探针；
- `_out/`：探针读数、自检日志、名词自查结果。

汇报格式：

```json
{"brief":"SK2-fix","fixed":["1.1","1.2","1.3","1.4","1.5","1.6","2","3","4","5","6"],
 "exit_code":{"without_flag":N,"with_flag":N},
 "ref_diffs":["..."],"scripts_changed":["..."],
 "selftest":{"ref_trace.py --selftest":"pass","rigcheck_selftest.py direct":"21/21","rigcheck.py --selftest":"21/21"},
 "noun_grep_hits":0,"for_lead_SKILL_md":[{"anchor":"...","suggest":"..."}]}
```

名词自查表同 SK1-fix-rework1。交付后停下，等主控验收。
