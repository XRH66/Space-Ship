# 返工单：SK5-fix · 返工 2（只一项）

> 主控：Claude（2026-12-02）。执行：DeepSeek（沿用本会话）。
> 返工 1 已验收：锚点的有限数校验，主控 20 个反例全对；集合实例空物体、3 套 GN 两种场景下套内 / 套间判对；顺序反过来也对；写载体名会给警告；43 个自检全过。
> 只写 `docs/skill_distillation/staging10/rework2/`。主控的两个造场景脚本已放在那里：`mk_kit.py`、`mk_gn.py`。用法：`blender -b --factory-startup --python mk_gn.py -- pick|three <out.blend>`。

## 问题：GN `Pick Instance` 时，套号判错且不报 `SET_UNKNOWN`

`gn-patterns.md` 推荐的写法正是「构件库 + `Instance on Points` 按索引取件」：每个点只放 kit 里的**一个**件。主控用 `mk_gn.py pick` 造了这样一个场景：
- 两个点，点 0 取 `DOU`，点 1 取 `GONG`，两件斜向穿插；
- 两件属于不同的点，是两套。

实测结果：
- 不带白名单：`by_pair={"DOU × GONG":1}`，键上**没有**「（跨套）」；
- `--allow DOU,GONG`：**verdict=pass**，这一对被当成套内放行了；
- `--allow-cross DOU,GONG`：fail。

原因：`_set_dims` 只从「同一源件出现两次以上」的实例里找会变的位。这个场景里没有源件重复，`var` 为 `None`，`dims` 就是 `[]`，整个载体被当成一套。这和 docstring 写的「分不出来时打印 `SET_UNKNOWN` 并不放行」矛盾。

修法由你定，但必须满足以下几条：
- 一个载体下有 2 个以上实例、而且它们的 `persistent_id` 互不相同时，**不许静默判成同一套**。二选一：
  - 能可靠判出套号（例如每个点是一套），就照判；
  - 判不出来，就对这个载体打 `SET_UNKNOWN`，这个载体的对不参与 `--allow` 放行。
- 写清楚 pick 场景下「一套」指什么，写进 docstring。

探针，交原始输出：
- **pick 场景**：不带白名单；`--allow DOU,GONG`；`--allow-cross DOU,GONG`。三种都不许出现「套内放行跨点穿插」。
- **回归**：`kit.blend`（`mk_kit.py`）、`mk_gn.py three`、对象模式，读数和返工 1 一致。
- `pycache` 为 0。

交 `rework2/scripts/audit_instances.py` 完整副本；docstring 改动直接写在副本里，不另交 diff。`code-index.md` 的用法行如果要跟着改，交一个 diff，锚点按返工 1 合入后的文本写。

汇报：

```json
{"brief":"SK5-fix-rework2","pick":{"no_allow":"...","allow_same":"fail 或 SET_UNKNOWN 不放行","allow_cross":"..."},"regression":{"kit":"same","gn_three":"same","objects":"same"},"pycache":0}
```

交付后停下，等主控验收。
