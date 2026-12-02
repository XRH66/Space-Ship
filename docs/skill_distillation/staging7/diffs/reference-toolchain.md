# diff：`references/toolchain.md`（SK3-fix + rework1，5 处）

> 定位一律按锚点原文，不按行号；替换块是该位置**改完之后**的完整文本，原样替换即可。
> 表格只改行，不往表格中间插段落；新规则的「适用范围 / 反例」跟在该条同一段或紧邻的列表项。

---

## Hunk 1：6 节首：对象名改成指针

**锚点**：

```text
结论来自 2026-11-19 在 Blender 4.5.12 LTS 上的实测，对象是一座牌楼工程（规模读数见 `case-xiuxian.md`）。测法：在工程副本上逐个调用，给已知扰动，看工具能不能抓到——工具能不能抓到，靠的是给它已知扰动后看回执对不对，与工程多大无关。
```

```markdown
结论来自 2026-11-19 在 Blender 4.5.12 LTS 上的实测（对象与规模读数见 `case-xiuxian.md`）。测法：在工程副本上逐个调用，给已知扰动，看工具能不能抓到——工具能不能抓到，靠的是给它已知扰动后看回执对不对，与工程多大无关。
```

## Hunk 2：6 通道节标题：去掉案例名

**锚点**：`## 连接与执行通道 [实测：2026-11-17 → 11-21，牌楼与两个护臂项目]`

```markdown
## 连接与执行通道 [实测：2026-11-17 → 11-21，三个工程，读数见 `case-xiuxian.md`、`case-gauntlet.md`]
```

## Hunk 3：6 阶段表：删 IoU 0.915 / 0.9147 读数

**锚点**：

```text
| 1b / 4b 大形对比 | `img_diff`（同机位两张图；IoU + 最差列）[已验证：桥墩加宽 10% 时 IoU 降到 0.915，最差列落在墩边] | 无插件：`scripts/silhouette_iou.py`（同一组图得出同样的 0.9147）；`qc_render_views` 带 `ref_path` 直接给 IoU | `visualreport_report` 用于有开口的建筑（见下文，会假通过） |
```

```markdown
| 1b / 4b 大形对比 | `img_diff`（同机位两张图；IoU + 最差列）[已验证：给已知扰动（加宽 10%）能抓到，最差列落在扰动的那条边上；读数见 `case-xiuxian.md` 附 A] | 无插件：`scripts/silhouette_iou.py`（同一组图给出同一个值，两条通路互为对拍）；`qc_render_views` 带 `ref_path` 直接给 IoU | `visualreport_report` 用于有开口的建筑（见下文，会假通过） |
```

## Hunk 4：1 项目脚本 import skill 脚本：先关字节码缓存

**锚点**：

````text
```python
import os, sys
SKILL_SCRIPTS = os.environ["SKILL_SCRIPTS"]      # 由调用方给：环境变量或 -- 后面的参数
sys.path.insert(0, SKILL_SCRIPTS)
import rigkit, rigcheck                          # 之后照常 import
```
````

````markdown
```python
import os, sys
sys.dont_write_bytecode = True                   # 这一行之后 import 的东西都不写 .pyc
SKILL_SCRIPTS = os.environ["SKILL_SCRIPTS"]      # 由调用方给：环境变量或 -- 后面的参数
sys.path.insert(0, SKILL_SCRIPTS)
import rigkit, rigcheck                          # 之后照常 import
```
````

## Hunk 5：1 为什么要 sys.dont_write_bytecode（适用范围与反例）

**锚点**：

```text
- **路径从哪儿来**：命令行参数（`-- --skill-scripts <路径>`）或环境变量 `SKILL_SCRIPTS`，写进项目启动脚本或 `spec`。**不要写死在代码里**——skill 目录随安装位置变，写死之后换台机器就跑不起来。
```

```markdown
- **为什么第一行是 `sys.dont_write_bytecode = True`**：`.pyc` 写在**被 import 的模块文件旁边**——`import rigkit` 会往 skill 的 `scripts/` 写缓存，跟当前目录在哪无关。项目自己的 `build.py` 又是最常跑 skill 脚本的入口，在它开头关掉，比每条命令行都去拼 `-B` / `--python-expr` 可靠（见 `blender-api.md` #30、`code-index.md` 节末）。
  - **适用范围**：skill 目录会被发布或共享的场合（本 skill 就是）。
  - **反例**：项目自己目录下的模块写缓存无害——项目不进版本控制、也不给别人拿走，那几个 `.pyc` 不用管。
- **路径从哪儿来**：命令行参数（`-- --skill-scripts <路径>`）或环境变量 `SKILL_SCRIPTS`，写进项目启动脚本或 `spec`。**不要写死在代码里**——skill 目录随安装位置变，写死之后换台机器就跑不起来。
```

---

## 影响

- 6 节首：对象名改成指针
- 6 通道节标题：去掉案例名
- 6 阶段表：删 IoU 0.915 / 0.9147 读数
- 1 项目脚本 import skill 脚本：先关字节码缓存
- 1 为什么要 sys.dont_write_bytecode（适用范围与反例）
