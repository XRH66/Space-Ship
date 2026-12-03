# diff：`references/code-index.md`（SK5-fix-rework2，1 处）

> 锚点按 **返工 1 合入之后**的文本写；替换块是该位置改完之后的完整文本。

---

## 唯一一处：audit_instances 用法行补 Pick Instance 的套号口径

**锚点**：

```text
| `audit_instances.py` (bpy) | 实例间 / 对象间干涉；**设计接触白名单**分两种：`--allow A,B` 放过**同一套内部**的接触，`--allow-cross A,B` 放过**跨套**的接触（如相邻履带板与销轴）。A / B 都是**被实例化的源对象名**（不是载体名），`A,A` 是同源件之间；对象模式下就是对象名。命中的对进 `allowed_contacts` 带计数、不计入判定，其余照旧进违规列表（跨套的键带「（跨套）」）；套号判不出时打 `SET_UNKNOWN` 且不放行。只做分流，不测穿透深度 | `-- 载体…`；`-- --objects 对象或集合…`；`-- --allow A,B`；`-- --allow-cross A,B` | `geometry-math.md` §9 | — | [实测] |
```

```markdown
| `audit_instances.py` (bpy) | 实例间 / 对象间干涉；**设计接触白名单**分两种：`--allow A,B` 放过**同一套内部**的接触，`--allow-cross A,B` 放过**跨套**的接触（如相邻履带板与销轴）。A / B 都是**被实例化的源对象名**（不是载体名），`A,A` 是同源件之间；对象模式下就是对象名。「一套」：集合实例空物体每个一套；GN 每个点一套。GN **每点只放一件**（`Pick Instance`）时 `persistent_id` 里没有点号，套号判不出 → 打 `SET_UNKNOWN`，该载体的对两样白名单都不放行、照常报违规。命中的对进 `allowed_contacts` 带计数、不计入判定，其余照旧进违规列表（跨套的键带「（跨套）」，未知的带「（套号未知）」）。只做分流，不测穿透深度 | `-- 载体…`；`-- --objects 对象或集合…`；`-- --allow A,B`；`-- --allow-cross A,B` | `geometry-math.md` §9 | — | [实测] |
```

---

## 影响

- 补「一套」的定义（集合实例 vs GN 每点），以及 Pick Instance 下 `SET_UNKNOWN` 的行为。
