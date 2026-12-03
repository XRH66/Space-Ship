# diff：`references/code-index.md`（SK5-fix-rework1，1 处）

> 锚点按 **SK5-fix 改完之后**的文本写（即 `staging10/diffs/reference-code-index.md` 合入后的样子）；替换块是该位置改完之后的完整文本。

---

## 唯一一处：audit_instances 用法行改成两套白名单

**锚点**：

```text
| `audit_instances.py` (bpy) | 实例间 / 对象间干涉；**设计接触白名单** `--allow A,B`（可重复，实例模式下是实例源对象名，`A,A` 是同源实例之间；对象模式下是对象名）——命中的对进 `allowed_contacts` 带计数、不计入判定，其余照旧进违规列表；只做分流，不测穿透深度 | `-- 载体…`；`-- --objects 对象或集合…`；`-- --allow A,B` | `geometry-math.md` §9 | — | [实测] |
```

```markdown
| `audit_instances.py` (bpy) | 实例间 / 对象间干涉；**设计接触白名单**分两种：`--allow A,B` 放过**同一套内部**的接触，`--allow-cross A,B` 放过**跨套**的接触（如相邻履带板与销轴）。A / B 都是**被实例化的源对象名**（不是载体名），`A,A` 是同源件之间；对象模式下就是对象名。命中的对进 `allowed_contacts` 带计数、不计入判定，其余照旧进违规列表（跨套的键带「（跨套）」）；套号判不出时打 `SET_UNKNOWN` 且不放行。只做分流，不测穿透深度 | `-- 载体…`；`-- --objects 对象或集合…`；`-- --allow A,B`；`-- --allow-cross A,B` | `geometry-math.md` §9 | — | [实测] |
```

---

## 影响

- `--allow` 的语义从「按载体名 / 混在一起」改成「按源对象名 + 只放过套内」；新增 `--allow-cross`。
- 与 `audit_instances.py` 的 docstring、`for_lead_SKILL_md` 的建议同步。
