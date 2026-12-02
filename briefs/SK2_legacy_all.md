# 派活单：SK2-legacy · 原语拆分遗留的断引用

> 主控：Claude（2026-12-01）。执行：DeepSeek（沿用 SK2-fix 会话，体例照旧）。
> 正式 skill 只读：`X:\Document\deepseek-harness\skills\blender-reference-modeling\`。只写 `docs/skill_distillation/staging6/`（新建）。

## 背景（主控已查清，全部有实测）

原语拆分时，一批函数从 `meshbuild.py` 搬进了 `prims.py`，`offset_path` 从 `poly2d.py` 搬进了 `polyline.py`，但入口清单和文档指针没跟着改。主控用 AST 扫描了 `scripts/` 下所有同目录 import、`__all__` 和文档里的 `模块.函数` 指针，**断引用只有下面这些**：

| # | 位置 | 问题 | 后果 |
|---|---|---|---|
| 1 | `meshbuild.py:32` `__all__` | 列了 `prism`、`prism_x/y/z`、`plate_holes`、`lathe_open`、`revolve_closed`、`ring_plate`，这 8 个实际在 `prims.py` | `from meshbuild import *` 抛 AttributeError；`cold_check.py scripts/` 判 fail |
| 2 | `poly2d.py:29` `__all__` | 列了 `offset_path`，实际在 `polyline.py` | 同上 |
| 3 | `build_bpy.py:149`（`surface_patch` 函数内） | `from poly2d import dedupe_poly, offset_path` | **`surface_patch` 一调用就 ImportError**；自检没覆盖这个函数，所以一直没暴露 |
| 4 | `meshbuild.py` 文件头 docstring | 「Primitives: … `prism_x/y/z` … `ring_plate`」以及 `plate_holes` 那一段，说的都是已经搬走的函数 | 读者以为这些函数还在 `meshbuild` |
| 5 | `poly2d.py:7`、`poly2d.py:23`、`build_bpy.py:18` | docstring 指向 `poly2d` 的 `offset_path`、`meshbuild.plate_holes` | 同上 |

## 1. 修法（主控裁定）

1. **不做转出口**（不在 `meshbuild` 里 `from prims import …`）：`prims.py` 本身 import 了 `meshbuild`，转出口会形成循环 import。做法是把 `__all__` 改成只列本模块真正定义的名字。
2. `build_bpy.surface_patch` 改成从 `polyline` 取 `offset_path`，`dedupe_poly` 仍从 `poly2d` 取。
3. 第 4、5 项 docstring 改成指向真实所在的模块（`prims.plate_holes`、`polyline.offset_path` 等）。`meshbuild.py` 文件头只讲 `Collector` / `box` / `box_local` / `m4_apply`，再加一句「挤出 / 回转 / 带孔板等原语在 `prims.py`」。
4. 只改上面这些，生产函数的行为一行都不动。

## 2. 补自检（`surface_patch` 这个洞要堵上）

在 `build_bpy.py` 的 `_selftest()` 里加用例，真正调用一次 `surface_patch`：
- 用 `sectionkit` 或项目里现成的截面对象构造一个最小截面（`path_of` 和 `axis` 齐全）；
- 断言它能建出对象、对象封闭、厚度方向等于 `d1 - d0`（容差自定，写明理由）。

**反向场景**：在一份临时副本里把 import 改回 `poly2d`，确认新用例会失败（自检计数下降、退出码 1）。这个读数要交，然后把副本删掉。

## 3. `cold_check.py` 补一项检查

这次的第 3 项，`cold_check` 抓不到：pyflakes 不跨模块核对 import 的名字。请加一项**同目录模块 import 核对**：
- 被检查目录里，凡是 `from <同目录模块> import 名字`（包括写在函数体内的），都核对这个名字在那个模块的顶层确实有定义；
- `__all__` 里的名字也核对；没装 pyflakes、走 AST 后备路径时同样要查。
- **适用范围**：同目录的兄弟模块。**反例**：标准库、第三方包和 `bpy` 不查，它们不在目录里，强查只会误报。

`cold_check.py` 目前没有自检（code-index 写的理由是「本身就是检查器」）。这次加了新判据，请给它补一个 `--selftest`：
- 在临时目录里造三个小模块：一个干净，一个 `__all__` 列了不存在的名字，一个在函数体内 import 了兄弟模块里不存在的名字；
- 断言后两个被拦下、第一个通过，跑完删掉临时目录。

自检表要跟着改：`cold_check` 从「没有自检」里拿掉，归到纯 Python 那一行；它在 code-index 里的用法行也补上这项新检查。

## 4. 验收读数（全部交进 `_out/`）

- `python -B cold_check.py <正式 scripts 的完整副本 + 本单改动>`：**pass**。
- `meshbuild`、`poly2d` 两个模块的 `__all__` 逐个 `hasattr` 核对：0 缺。
- 受影响的脚本自检全过：`meshbuild`、`poly2d`、`polyline`、`prims`（纯 Python），`build_bpy`、`boolops`、`meshquery`（bpy，带 `--python-exit-code 1` 和 `--python-expr "import sys; sys.dont_write_bytecode=True"`），`primitives_selftest.py`（不加 `--quick`）。
- `surface_patch` 反向场景的读数。
- `cold_check --selftest` 的输出。
- 名词自查表照旧。

## 5. 交付

`staging6/` 下放：
- `scripts/`：改过的脚本完整副本，各自附一份 `.diff`；
- `diffs/`：`code-index.md` 的修改，体例同前，锚点原文加替换后全文；
- `_out/`：上面第 4 节的全部读数。

汇报：

```json
{"brief":"SK2-legacy","fixed":["1","2","3","4","5","cold_check","selftest"],
 "scripts_changed":["..."],"ref_diffs":["..."],
 "cold_check_scripts":"pass","all_missing":0,
 "surface_patch":{"normal":"pass","negative":"fail as expected (N/M)"},
 "cold_check_selftest":"pass","selftests":{"...":"..."},"noun_grep_hits":0}
```

交付后停下，等主控验收。
