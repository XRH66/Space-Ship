# diff：`references/toolchain.md`（SK5-fix，2 处）

> 定位一律按锚点原文，不按行号；替换块是该位置**改完之后**的完整文本。

---

## Hunk 1：6 B1：冷启动命令补 --skill-scripts / 环境变量

**锚点**：

```text
- **改了模块要冷启动**。`importlib.reload` 不清掉被删的函数，热重载通过不算验证；重开 Blender 或跑无头冷启动构建：先 `scripts/cold_check.py` 做静态检查（纯 Python，不认 Blender 参数），再 `blender --background --factory-startup --python-exit-code 1 --python build.py` 从头构建一次。
```

```markdown
- **改了模块要冷启动**。`importlib.reload` 不清掉被删的函数，热重载通过不算验证；重开 Blender 或跑无头冷启动构建：先 `scripts/cold_check.py` 做静态检查（纯 Python，不认 Blender 参数），再 `blender --background --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python <项目>/build.py -- --skill-scripts <skill>/scripts` 从头构建一次。项目的 `build.py` 要拿到 skill 的 `scripts/` 才 import 得到原语：传 `--skill-scripts`，或设环境变量 `SKILL_SCRIPTS`；完整命令与判据见 `scripts/examples/project_skeleton/README.md`。
```

## Hunk 2：6 B1：阶段表里的冷启动命令同步

**锚点**：

```text
- 冷启动构建：`blender --background --factory-startup --python-exit-code 1 --python build.py`
```

```markdown
- 冷启动构建：`blender --background --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python <项目>/build.py -- --skill-scripts <skill>/scripts`（或设 `SKILL_SCRIPTS`；判据见 `scripts/examples/project_skeleton/README.md`）
```

---

## 影响

- 6 B1：冷启动命令补 --skill-scripts / 环境变量
- 6 B1：阶段表里的冷启动命令同步
