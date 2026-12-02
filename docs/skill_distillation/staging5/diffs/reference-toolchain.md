# diff：`references/toolchain.md`（SK2-fix，7 处）

> 定位一律按锚点原文，不按行号；替换块是该位置**改完之后**的完整文本，原样替换即可。
> 表格只改行，不往表格中间插段落；新规则的「适用范围 / 反例」跟在该条同一段里。

---

## Hunk 1：1.2 无头命令模板：统一加 --python-exit-code 1（写在 --python 之前）

**锚点**：`不确定用哪种就问用户。用户 GUI 里开着的文件，不从无头进程覆盖写。`

```markdown
不确定用哪种就问用户。用户 GUI 里开着的文件，不从无头进程覆盖写。

**无头跑脚本一定要带 `--python-exit-code 1`，而且要写在 `--python` 之前**：不带它时脚本抛异常，Blender 照样以 0 退出，批量构建 / 批量自检会把失败当成功。实测五种跑法（无参数、参数在前、参数值换成 7、参数写在 `--python` 之后、干净脚本）见 `blender-api.md` #29。
- **适用范围**：任何由脚本、CI 或父进程判退出码的场合；本文下面所有无头命令模板都按这个写。
- **反例**：人坐在终端里盯着日志看时，退出码确实无所谓，加不加都能干活——但同一条命令迟早会被抄进脚本，所以模板里一律带上，别留一个不带的口子。
```

## Hunk 2：1.1 从项目脚本里 import skill 脚本（sys.path + 目录来自参数 / 环境变量）

**锚点**：

```text
**几何在哪儿生成**：几何尽量在系统 Python 里算（numpy / Pillow，原语层都是纯 Python），产出多边形汤，用 `polys_bpy.save` 写 `.npz` + `.json`，再在 Blender 里 `polys_bpy.build_from` 成件。Blender 里只成面、挂修改器和材质，无头和 GUI 都走同一条路，GUI 里每次 `/act` 的代码就很短。
```

````markdown
**几何在哪儿生成**：几何尽量在系统 Python 里算（numpy / Pillow，原语层都是纯 Python），产出多边形汤，用 `polys_bpy.save` 写 `.npz` + `.json`，再在 Blender 里 `polys_bpy.build_from` 成件。Blender 里只成面、挂修改器和材质，无头和 GUI 都走同一条路，GUI 里每次 `/act` 的代码就很短。

**从项目脚本里 import skill 脚本**：`--python` 只把**被执行脚本自己所在的目录**放进 `sys.path`，所以从项目自己的 `build.py` 里 `import rigkit` / `polys_bpy` / `eval_audit` 会报 `ModuleNotFoundError`——这不是脚本坏了，是路径没进去。把 skill 的 `scripts/` 显式插进去即可：

```python
import os, sys
SKILL_SCRIPTS = os.environ["SKILL_SCRIPTS"]      # 由调用方给：环境变量或 -- 后面的参数
sys.path.insert(0, SKILL_SCRIPTS)
import rigkit, rigcheck                          # 之后照常 import
```

- **路径从哪儿来**：命令行参数（`-- --skill-scripts <路径>`）或环境变量 `SKILL_SCRIPTS`，写进项目启动脚本或 `spec`。**不要写死在代码里**——skill 目录随安装位置变，写死之后换台机器就跑不起来。
- **插在 0 位**：项目里万一有同名模块，项目自己的会遮住 skill 的；插到 0 位才不会被遮。反过来它也会遮住项目自己的同名模块，起名时避开。
- **谁需要**：凡是从项目脚本里调 skill 函数的地方——`polys_bpy.build_from`、`rigkit.*` / `rigcheck.*`、`eval_audit.audit_objects`、`layered_material.build`。
- **适用范围**：Blender 里执行的项目构建脚本与无头构建脚本。**反例**：把 skill 的脚本拷进项目目录当自己的模块——升级 skill 时会被旧副本遮住，两边随后开始漂移；要改就直接改 skill，项目只 import。
````

## Hunk 3：1.2 无头副本模板加 flag

**锚点**：

```text
| 无头副本 | 新写的代码第一次跑；冷启动验证；批量出图、审计；不想碰用户场景 | `blender --background --factory-startup [文件副本.blend] --python 脚本.py -- 参数`；文件一律用副本，输出写草稿目录 |
```

```markdown
| 无头副本 | 新写的代码第一次跑；冷启动验证；批量出图、审计；不想碰用户场景 | `blender --background --factory-startup --python-exit-code 1 [文件副本.blend] --python 脚本.py -- 参数`；文件一律用副本，输出写草稿目录 |
```

## Hunk 4：1.2 主 GUI 规矩里的冷启动命令加 flag

**锚点**：

```text
再 `blender --background --factory-startup --python build.py` 从头构建一次。
```

```markdown
再 `blender --background --factory-startup --python-exit-code 1 --python build.py` 从头构建一次。
```

## Hunk 5：1.2 坑表 /act 行的复现命令加 flag

**锚点**：

```text
先在无头进程里复现（`blender -b file --python …`），确认不卡再进 GUI；卡住时只能结束进程，草稿文件以外的会话别这样试 |
```

```markdown
先在无头进程里复现（`blender -b file --python-exit-code 1 --python …`），确认不卡再进 GUI；卡住时只能结束进程，草稿文件以外的会话别这样试 |
```

## Hunk 6：1.2 末节冷启动构建命令加 flag

**锚点**：

```text
- 冷启动构建：`blender --background --factory-startup --python build.py`
```

```markdown
- 冷启动构建：`blender --background --factory-startup --python-exit-code 1 --python build.py`
```

## Hunk 7：6 节首工程规模读数：只留规则与指针

**锚点**：

```text
结论来自 2026-11-19 在 Blender 4.5.12 LTS 上的实测，对象是一座牌楼工程（数十个网格、四百多片阵列实例、二十来个材质；规模读数见 `case-xiuxian.md`）。测法：在工程副本上逐个调用，给已知扰动，看工具能不能抓到。
```

```markdown
结论来自 2026-11-19 在 Blender 4.5.12 LTS 上的实测，对象是一座牌楼工程（规模读数见 `case-xiuxian.md`）。测法：在工程副本上逐个调用，给已知扰动，看工具能不能抓到——工具能不能抓到，靠的是给它已知扰动后看回执对不对，与工程多大无关。
```

---

## 影响

- 1.2 无头命令模板：统一加 --python-exit-code 1（写在 --python 之前）
- 1.1 从项目脚本里 import skill 脚本（sys.path + 目录来自参数 / 环境变量）
- 1.2 无头副本模板加 flag
- 1.2 主 GUI 规矩里的冷启动命令加 flag
- 1.2 坑表 /act 行的复现命令加 flag
- 1.2 末节冷启动构建命令加 flag
- 6 节首工程规模读数：只留规则与指针
