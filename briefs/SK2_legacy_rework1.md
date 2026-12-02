# 返工单：SK2-legacy-rework1 · cold_check 第 4 项的误报

> 主控：Claude（2026-12-01）。沿用本会话。只改 `staging6/scripts/cold_check.py`（以及 code-index 用法行里需要跟着改的措辞）。

## 验收结论

以下几项通过，不用再动：
- `meshbuild` / `poly2d` 的 `__all__` 修正；
- `build_bpy.surface_patch` 的 import 修正，以及新加的 4 条自检用例和反向场景；
- docstring 指针修正；
- code-index 的 3 处修改。

主控独立复测过：`__all__` 逐个 `hasattr` 核对 0 缺，`from meshbuild import *` 能跑通，反向读数 16/17、退出码 1。

## 要修：第 4 项（同目录 import 核对）的误报

主控在临时目录造了 6 个隐藏场景，全部可以正常 import 并运行（`python -c "import user_star, user_lazy, user_optional"` 实测输出 `1 42 None`）。新版 `cold_check` 却判了 3 个 fail：

| 场景 | 写法 | 新版判定 | 应判 |
|---|---|---|---|
| A 星号转出口 | `star.py`：`from base import *`；`user_star.py`：在函数里 `from star import real` | fail | pass |
| B 模块级 `__getattr__` | `lazy.py` 定义了 `def __getattr__(name)`（PEP 562）；`user_lazy.py`：`from lazy import dyn` | fail | pass |
| C 可选导入 | `try: from base import newer` / `except ImportError: newer = None` | fail | pass |
| D 别名里有断的 | `from base import real as r, missing as m` | 抓到 `missing` | 保持 |
| E 普通转出口 | `reexp.py`：`from base import real`；`user_reexp.py`：`from reexp import real` | 第 4 项判 pass | 保持 |
| F 相对 import | `from .base import missing` | 不查 | 保持 |

修法要求：
1. **A**：被导入的兄弟模块里有 `from X import *` 时，如果 X 也是同目录模块，就递归展开 X 的名字（展开 X 时，X 有 `__all__` 就按 `__all__`，没有就取不以下划线开头的顶层名；要防循环）；如果 X 不在同目录，这个兄弟模块的名字集合就当作「不可判定」，跳过、不报。
2. **B**：兄弟模块顶层定义了 `__getattr__`，它的名字集合当作「不可判定」，跳过。
3. **C**：import 语句位于某个 `try` 的 `body` 里，且这个 `try` 有捕获 `ImportError`、`ModuleNotFoundError`、`Exception`，或者是裸 `except` 的分支时，不报。
   - **适用范围**：只有这种「我知道它可能不在」的写法才放行。
   - **反例**：`try … except ValueError` 包着的 import 照样要查。
4. **pyflakes 过滤条件的老毛病**（正式版就有）：现在用 `"undefined name" in ln` 过滤，会把 pyflakes 的 `'from base import *' used; unable to detect undefined names` 也当成未定义名字，导致误判 fail。主控对场景 E 跑一次就踩到了。改成只收 `undefined name '` 开头的那种消息；star 那条提示可以留作一行「注意」，不计入 fail。

## 自检

`--selftest` 要补上 A、B、C 和「带 `except ValueError` 的 try」这 4 个场景，并保留原来的 3 个。两种模式（pyflakes 优先 / 强制 AST）都要跑；再加一条 pyflakes 模式下 star 提示不计 fail 的断言。

## 交付

- 覆盖更新 `staging6/scripts/cold_check.py` 及其 `.diff`。
- `_out/cold_check_rework1.txt`，要包括：
  - 自检输出；
  - 主控那 6 个场景的逐个判定（自己按上表造文件复现）；
  - `cold_check` 跑正式 scripts 完整副本加本单全部改动：仍为 pass；
  - 对正式目录（未改）的对照：仍能抓出原来那 10 条。

汇报：

```json
{"brief":"SK2-legacy-rework1","scenarios":{"A":"pass","B":"pass","C":"pass","C_ValueError":"fail","D":"fail(missing)","E":"pass","F":"skip"},
 "selftest":"N/N","scripts_tree":"pass","official_baseline_hits":10}
```

交付后停下。
