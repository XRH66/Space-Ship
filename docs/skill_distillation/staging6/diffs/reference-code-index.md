# diff：`references/code-index.md`（SK2-legacy + rework1，3 处）

> 定位一律按锚点原文，不按行号；替换块是该位置**改完之后**的完整文本。
> rework1 只改了第 3 个 hunk 的措辞：把「放行哪几种写法」写进用法行，免得读者以为星号转出口也会被报。

---

## Hunk 1：1.3 自检表：cold_check 归到「纯 Python，收 --selftest」那一行

**锚点**：

```text
| 纯 Python，收 `--selftest` | `python -B scripts/<脚本> --selftest` | `formkit.py`、`refcalib.py`、`scanstruct.py`、`silhouette_iou.py`、`texture_gate.py`、`detail_tex.py`、`detail_decal.py`、`detailgen.py`、`decalsafe.py`、`poly2d.py`、`polyline.py`、`meshbuild.py`、`prims.py`、`sectionkit.py` |
```

```markdown
| 纯 Python，收 `--selftest` | `python -B scripts/<脚本> --selftest` | `formkit.py`、`refcalib.py`、`scanstruct.py`、`silhouette_iou.py`、`texture_gate.py`、`detail_tex.py`、`detail_decal.py`、`detailgen.py`、`decalsafe.py`、`poly2d.py`、`polyline.py`、`meshbuild.py`、`prims.py`、`sectionkit.py`、`cold_check.py` |
```

## Hunk 2：3+1.3 没有自检的脚本从 4 个改成 3 个（cold_check 有自检了）

**锚点**：

```text
**没有自检的 4 个**（`SKILL.md` §0 的「用前先跑 selftest」对它们不适用，别以为漏跑了）：

| 脚本 | 为什么没有 |
|---|---|
| `cold_check.py` | 它本身就是检查器（静态检查别人的构建脚本），自己不需要自检；用法见它那一行 |
| `polys_bpy.py` | 要有真实 bpy 场景 + 项目的多边形汤才有意义，合成用例覆盖不到它对接口的假设 |
```

```markdown
**没有自检的 3 个**（`SKILL.md` §0 的「用前先跑 selftest」对它们不适用，别以为漏跑了）：

| 脚本 | 为什么没有 |
|---|---|
| `polys_bpy.py` | 要有真实 bpy 场景 + 项目的多边形汤才有意义，合成用例覆盖不到它对接口的假设 |
```

## Hunk 3：3+1.6 cold_check 用法行：补第 4 项检查、放行规则与 --selftest

**锚点**：

```text
| `cold_check.py` | 冷启动前静态检查：语法（compile）、未定义名字（有 pyflakes 用 pyflakes，没有则 AST 粗查）、同模块重复定义的顶层函数；**不能替代冷启动构建** | `python cold_check.py <构建目录或文件> [...]`（普通 Python，不进 Blender） | SKILL §6 | —（本身就是检查器，见「怎么跑自检」） | [已验证] |
```

```markdown
| `cold_check.py` | 冷启动前静态检查：① 语法（compile）② 未定义名字（有 pyflakes 用 pyflakes，没有则 AST 粗查）③ 同模块重复定义的顶层函数 ④ **同目录兄弟模块的 import 与 `__all__` 核对**——`from <同目录模块> import 名字`（函数体内的也算）里那个名字必须在对方模块顶层真的定义过，本模块 `__all__` 列的名字也必须真存在；**星号转出口、PEP 562 的 `__getattr__`、外层 `try` 捕 ImportError 的可选导入按「不可判定」放行**，`try … except ValueError` 包着的照样查；标准库 / 第三方 / bpy 不查。pyflakes 的 star 提示只作「注意」、不判 fail。**不能替代冷启动构建** | `python -B cold_check.py <构建目录或文件> [...]`（普通 Python，不进 Blender）；自检 `python -B cold_check.py --selftest` | SKILL §6 | `--selftest` | [已验证] |
```

---

## 影响

- 1.3 自检表：cold_check 归到「纯 Python，收 --selftest」那一行
- 3+1.3 没有自检的脚本从 4 个改成 3 个（cold_check 有自检了）
- 3+1.6 cold_check 用法行：补第 4 项检查、放行规则与 --selftest
