# 返工单：SK5-fix · 返工 1

> 主控：Claude（2026-12-02）。执行：DeepSeek（沿用本会话）。
> 第 2、3、5、6、7 项已验收通过，主控在副本上合并后复测：43 个自检全过、默认节点图与改前存底逐项相同、骨架改走 `SKILL_SCRIPTS` 环境变量构建通过。
> 主控另外直接改了 3 处文字，你**不要再动**：
> - `case-xiuxian.md` 附 A 的「薄片叠甲 133 片」行删掉。它属于 `case-bracer.md`，那边本来就有；
> - 附 A 里重复的「檐底辅助线代理」行删掉一条；
> - `math-form.md:165` 的「某牌楼案例的 ref02 仰拍里」改成指向案例。你的终检说只剩 2 条，实际是 3 条，这一条漏了。以后终检请贴 grep 原始输出，不要转述。
>
> 只写 `docs/skill_distillation/staging10/rework1/`。脚本交完整副本；文档改动用 diff 体例，**锚点按 SK5-fix 改完之后的文本写**（也就是你 staging10 diff 合入后的样子）。

## 1. `audit_instances --allow` 的匹配对象不对（第 4 项，中）

docstring 写的是「实例模式下 A / B 是实例源对象名」，但代码里 `src = inst.parent.original.name`，取的是**载体**。主控的反例：
- `KIT` 集合里有两个对象，`DOU` 和 `GONG`，按设计相互压入；
- 两个集合实例空物体 `SET1`、`SET2` 实例化这个集合，`SET2` 平移到和 `SET1` 真穿插；
- 结果：`--allow DOU,GONG` 一对都没匹配上；只有写载体名 `--allow SET1,SET1` 才生效，而这样会把 `SET1` 内部的所有穿插都放过。

斗拱就是这种情况：一个载体（GN 或集合实例）实例化一整套 kit，设计接触发生在**同一套里的两种源件之间**。相邻两套之间的同名件相撞，却是真问题。

修法：
- 每个实例记三样：载体名、**源对象名**（`inst.object.original.name`）、**所属的那一套**。
- `--allow A,B` 按**源对象名**匹配，并且**只放过同一套内部**的接触。
- 另加 `--allow-cross A,B`：放过**不同套之间**的设计接触（例如相邻履带板与销轴）。
- 「同一套」怎么判，先调查再定：
  - 集合实例空物体：每个空物体是一套；
  - GN `Instance on Points` 实例化集合：所有套共用一个载体，要靠 `DepsgraphObjectInstance.persistent_id`（或同等信息）区分是哪个点。
  - 两种都要实测。判不出来的情况要明说，不许静默当成「同一套」。
- 输出：`allowed_contacts` 和 `by_pair` 的键里要能看出是哪两种源件（例如 `DOU × GONG`），`sample` 里带载体名和套号。
- docstring、`code-index.md` 用法行、`for_lead_SKILL_md` 的建议措辞，同步改。
- 原来的 `--allow D1,D2` 写法（按载体名）不再保留。如果要兼容，就给一个单独的开关，不许和源对象名混在同一个参数里。

**探针**（Blender 无头）。两种实例方式各造一个场景：集合实例空物体，和 GN `Instance on Points` 实例化集合。每个场景都要验证：

| 写法 | 期望 |
|---|---|
| 不带 `--allow` | 套内的设计接触和套间的真穿插都报 |
| `--allow DOU,GONG` | 套内的进 `allowed_contacts`，套间的仍然报，verdict fail |
| `--allow GONG,DOU`（顺序反过来） | 与上一行相同 |
| `--allow DOU,GONG --allow-cross DOU,GONG` 等能覆盖全部接触的组合 | verdict pass |
| 只有一套（不发生套间穿插）加 `--allow DOU,GONG` | verdict pass |
| `--allow DOU`、`--allow-cross` 缺值 | 退出码 2 |

对象模式（`--objects`）的 `--allow` 不变，跑一次回归即可。

## 2. 锚点数值要求有限（第 1 项，低）

主控的反例：`anchor.value` 写成 NaN 或 Infinity（Python 的 `json` 会写出这两个记号），`gate.py ident` 照样判过。
- `value`、`error_budget`、`checks[].value` 都要求是有限数（`math.isfinite`）。
- `--selftest` 把 NaN、inf 两个反例加进去。

## 3. 交付

- `rework1/scripts/`：`audit_instances.py`、`gate.py` 两个文件的完整副本；
- `rework1/diffs/`：文档改动；
- `rework1/probes/`、`rework1/_out/`：探针原始输出，以及 `gate --selftest` 的读数。

汇报：

```json
{"brief":"SK5-fix-rework1",
 "allow":{"set_detect":{"collection_empty":"...","gn_points":"..."},
          "cases":{"no_allow":"fail","allow_same":"fail(cross still reported)","allow_reversed_same":true,"allow_plus_cross":"pass","single_set_allow":"pass","bad_value_exit":2},
          "objects_mode_regression":"pass"},
 "anchor_finite":{"nan":"fail","inf":"fail","selftest":"pass"},
 "pycache":0,"for_lead_SKILL_md":[{"anchor":"...","suggest":"..."}]}
```

交付后停下，等主控验收。
