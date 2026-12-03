# diff：`references/fitting.md`（SK5-fix，1 处）

> 定位一律按锚点原文，不按行号；替换块是该位置**改完之后**的完整文本。

---

## Hunk 1：1 §0b：四项对应 anchor 的哪几个键

**锚点**：

```text
- **锚写成四项**：`(量, 值, 测量方法, 换算基准)`。缺一项不算声明。
```

```markdown
- **锚写成四项**：`(量, 值, 测量方法, 换算基准)`。缺一项不算声明。落进 `gate/ident.json` 的 `anchor` 时对应 `what`（量）/ `value` + `unit`（值）/ `how`（测量方法）/ `basis`（换算基准，写清比是从哪来的），另加 `error_budget`（误差预算，非负数）；可选的 `checks` 列校核用的其它已知量 `{what, value, source}`，**只校核主锚、不参与定尺寸**。
```

---

## 影响

- 1 §0b：四项对应 anchor 的哪几个键
