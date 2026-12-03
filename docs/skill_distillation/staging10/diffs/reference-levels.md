# diff：`references/levels.md`（SK5-fix，2 处）

> 定位一律按锚点原文，不按行号；替换块是该位置**改完之后**的完整文本。

---

## Hunk 1：1 §1c 顶层字段表：加 anchor 一行

**锚点**：

```text
| `object`、`refs` | 物体名；参考图路径 | 非空、文件存在 |
```

```markdown
| `object`、`refs` | 物体名；参考图路径 | 非空、文件存在（`refs` 只收**字符串路径**列表） |
| `anchor` | 主锚声明：`{what, value, unit, how, basis, error_budget, checks?}`，一个资产只允许一个主锚（`fitting.md` §0b） | 存在；`what` / `unit` / `how` / `basis` 非空且不是模板原文；`value` 正数；`error_budget` ≥ 0；`checks` 每项要有 `what` / `value` / `source` |
```

## Hunk 2：1 §1c 加旧项目补 anchor 的说明

**锚点**：

```text
- **反例**：把 `gate/` 设成 `.gitignore` 里的缓存目录——那样检查点的结论只活在这一台机器上，交付时等于没有证据。
```

```markdown
- **反例**：把 `gate/` 设成 `.gitignore` 里的缓存目录——那样检查点的结论只活在这一台机器上，交付时等于没有证据。

**旧项目补 `anchor`**：没有 `anchor` 的旧 `ident.json` 从此过不了闸，这是有意的（锚点声明之前一直没落进 schema）。补法：跑一次 `gate.py init <项目>`（不覆盖已有文件）拿到新模板，把 `anchor` 那一块抄进旧 `ident.json`，按 `fitting.md` §0b 填 `what / value / unit / how / basis / error_budget`，没有校核量就写 `"checks": []`。
```

---

## 影响

- 1 §1c 顶层字段表：加 anchor 一行
- 1 §1c 加旧项目补 anchor 的说明
