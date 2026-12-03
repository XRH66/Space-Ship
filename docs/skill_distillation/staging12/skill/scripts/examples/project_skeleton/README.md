# 项目骨架（示例骨架，随 skill 发布；不是案例，所有值都是示例值）

spec 模块 + 生成器 + 枢轴证据的最小骨架。`scale-up.md` §0 要求「单一数值源 + 公共原语库 + 构件树」，
但没给字段模板——这一份就是那个模板。**所有数值都是示例值**，换项目必须全部重量。

骨架做出来的东西：一个根空物体、两个串起来的枢轴（`PIV_LID` → `PIV_HANDLE`）、每个枢轴下挂一个件，
最后跑 `rigcheck.pivot_report` 出枢轴证据，`BUILD_OK` 那行带 `rig=pass|fail`。

## 目录怎么放

```
<项目目录>/
├─ spec.py                # 数值源（本目录模板）
├─ build.py               # 生成器：读 spec → 建模 → 枢轴证据（本目录模板）
├─ ref/                   # 参考图（spec.REFS 里指过来）
├─ gate/                  # 闸门证据：ident / selfcheck / measure / accept / material（gate.py init 生成，进版本控制）
└─ build/                 # 产物：.blend、出图、回代图（不进版本控制）
```

`spec.py` 与 `build.py` 放在项目根，`build.py` 用「自己所在目录」import `spec`，与 cwd 无关。

## 单位

`spec.py` 里**全部按 mm 写**（几何、枢轴、锚点、形参），`build.py` 只在 `mm()` 一个函数里换算成米。
件、枢轴、根都走它——漏一处就会得到「枢轴落在 1200 米外」这种错。

## 冷启动

```powershell
python -B "<skill>/scripts/cold_check.py" "<项目目录>"
& "<blender>" --background --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python "<项目目录>/build.py" -- --skill-scripts "<skill>/scripts"
```

上面的 Blender 命令是一整行（PowerShell 里不要用 `\` 续行；要拆行用反引号）。

判据：`cold_check` 打出 `COLD_CHECK pass`；`build.py` 打出 `BUILD_OK objects=N pivots=M rig=pass` 且退出码 0。

## 骨架里的几处约定

- **锚点**：`spec.ANCHORS` 的键与 `gate/ident.json` 的 `anchor` 一致（`what / value / unit / how / basis / error_budget`，可选 `checks`），用 `spec.ident_anchor()` 转换后直接写进 JSON；`spec.ident_refs()` / `spec.ident_views()` 同理——`REFS` 是 dict 列表，**不能**原样填进 `refs`（那边只收字符串路径）。
- **材质**：`spec.MATERIALS` 的值是 `layered_material` 的预设名，`build.py` 直接 `layered_material.build(预设, "M_"+槽)`；名字写错会停下并打印是哪个槽、哪个名字。要逐件色差就传 `inst_var`（见 `materials.md` 叠层第 1 条）。

- `sys.dont_write_bytecode = True` 必须写在 `sys.path.insert` **之前**，否则 skill 的 `scripts/` 会被写 `.pyc`。
- 枢轴的父级按**名字**查（`spec.PIVOTS[*]["parent"]`），名字不存在直接报错退出，不静默挂根。
- `expect` 由 `spec.expect()` 生成：**每个枢轴列它整棵子树里的网格**（上级枢轴要包含下级枢轴挂的件）——`rigcheck` 就是这么比的，只写自己那级会被判 `unexpected`。
- 构建脚本**不吞异常**：失败就让异常冒出去，CI 靠 `--python-exit-code 1` 判。
- `spec.check()` 只查比例、区间、越界、父子名这类自洽问题；「判得对不对」仍靠闸门与检查点。