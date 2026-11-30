# 派活单：F1 · 收官后可复现性修复（H1 材质崩溃 / H2 归档断路径 / H3 里程碑覆盖 / 工具文档）

> 主控：Claude（2026-11-30）。执行：Codex 中的 DeepSeek。
> 依据：[收官复核审计](../WorkLogs/WorkLog202611300710收官复核与文档同步审计.md) §2 H1–H3、§5 M4；原始数据 `qa/report_audit_202611300710.json`。
> 本单只修「能不能从源码重跑」和「会不会误覆盖封版」，**不改任何几何、灯光、采样、动画，不碰任何 .blend 封版文件**。
> 后续单 `F2_port_text_flip.md` 依赖本单的 `tools/asset_paths.py`，**F1 验收通过前不要开始 F2**。

## 0. 硬约束（违反任何一条即整单打回）

1. **只读 `build/epochs/`、`build/export/`**：本单任何脚本、任何自测都不得写入这两个目录。
2. **不碰活 GUI**：禁止运行 `tools/gui_open.py`、`tools/gui_restart.py`、`tools/save_snapshot.py`，禁止连 9876/9877。老大的 GUI 里有未落盘的 20s 动画（D046/D047/D052）。
3. 无头一律 `X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup ...`；自测脚本里**不得调用** `save_mainfile` / `save_as_mainfile`，除非本单明确写了输出位置。
4. 不改 `spec.py`、`modules/versions/`、任何 `_archive/` 下的文件、`modules/mod_*.py` 的几何逻辑。
5. 不渲染（本单不需要出图）。
6. 每条修改都要能回答「为什么只改这一行」；不顺手重构、不改格式、不批量换行尾（保持原文件 CRLF/LF）。

## 1. 写作用域（主控本单授权，超出即打回）

| 允许写 | 用途 |
|---|---|
| `tools/asset_paths.py`（新建） | 公共路径解析与写入护栏 |
| `modules/mat_B0_mid08.py` | 仅 H1 那一行 |
| `tools/build_ship.py`、`tools/run_ship_materials.py`、`tools/run_mat_mid08.py`、`tools/run_mat_mid08_damaged.py`、`tools/rig_ship.py`、`tools/run_module.py`、`tools/make_progress_board.py`、`tools/measure_assemblies.py` | H2 路径 / H3 护栏 |
| §3.3 表内列出的历史 `tools/checks_*.py`、`tools/closeups_*.py`、`tools/diff_mid08_v11.py` | 仅机械替换路径 |
| `modules/ship_kit.py` 及 §6 列出的 5 处 | 仅 Principled BSDF 查找方式 |
| `tools/README.md` | §5 |
| `tools/checks_f1_repro.py`（新建） | 本单验收脚本 |

**不许写**：`docs/`、`ProjectStatus.md`、`DECISIONS.md`、`TASK_LEDGER.json`、`WorkLogs/`、`briefs/`（这些由主控同步）；`tools/probes/`（按 `tools/README.md:53` 约定不改）；`_probe/`。

## 2. H1 · MID08 材质源码重建崩溃（必修，1 行）

| 项 | 内容 |
|---|---|
| 根因 | 443e17b 回写 D049 时，`modules/mat_B0_mid08.py:214` 把 `ShaderNodeNewGeometry` 换成了 `ShaderNodeTexCoord`，`_side_uv_and_mask` 第 3 个返回值随之变成 TexCoord；`build_white` 在 `:450` 仍读 `geo.outputs["Pointiness"]` → `KeyError`。`mat_B0_mid08_damaged.apply_materials()`（`:84`）先调基础版，所以标准版和战损版都崩 |
| 已实测 | 空场景无头 `apply_materials()` 报 `KeyError: 'Pointiness' not found`，栈 `mat_B0_mid08.py:514 → :450`。`:249/:349/:403` 三处解包了 geo 但没用，不崩；`mat_ship_core.py` 不调用这个函数 |
| 改法 | **只改 `:450` 一行**：`pt = _mr(nt, _new(nt, "ShaderNodeNewGeometry").outputs["Pointiness"], 0.535, 0.585, 0.0, 1.0)`。Pointiness 是曲率量，不是纹理坐标，D042 允许。`_side_uv_and_mask` 的签名和返回值都不动 |
| 冻结 | `_side_uv_and_mask` 整个函数、D049 遮罩链、其它 build_* 函数 |
| 自测 | 空场景无头：`import mat_B0_mid08; apply_materials()`，然后 `import mat_B0_mid08_damaged; apply_materials()`，都不报错；并断言所有材质里 `ShaderNodeNewGeometry` 只有 `Pointiness` 这一个输出接了线（Position/Normal 没有出线）。参考值：base 版 M_White 41 节点 / 48 连线，damaged 版 M_White 63 / 81 |

## 3. H2 · 归档后硬编码路径断链（必修）

### 3.1 新建 `tools/asset_paths.py`（只用标准库，**不 import bpy**）

```python
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def resolve_asset(rel_path, *, must_exist=True) -> str:
    """相对路径一律按 ROOT 解析（不按 cwd），也接受 ROOT 下的绝对路径；'/' 与 '\\' 都接受。
    候选 1：ROOT/rel；候选 2：dirname(候选 1)/_archive/basename。返回第一个存在的。
    都不存在：must_exist=True 时抛 FileNotFoundError，信息里列出两处尝试过的路径；
    must_exist=False 时返回候选 1。"""

def guard_output(path, *, allow_milestone=False) -> str:
    """规范化（realpath + normcase）后，若落在 ROOT/build/epochs/ 或 ROOT/build/export/ 下，
    且 allow_milestone 不为 True，抛 PermissionError；否则返回规范化后的绝对路径。
    同时拒绝落在 ROOT 之外的路径（防 '../' 和绝对路径穿越）。"""
```

导入写法统一用下面三行（Blender `--python` 不会自动把脚本目录加进 sys.path，已实测；tools/ 没有 `__init__.py`，作为命名空间包导入，已实测可用）：

```python
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
if ROOT not in sys.path: sys.path.insert(0, ROOT)
from tools.asset_paths import resolve_asset, guard_output
```

已有 `ROOT` 和 `sys.path.insert` 的脚本只补最后一行。**不要**写成 `import asset_paths`（这种写法在 Blender 里会失败）。

### 3.2 现行管线（8 处，逐条改）

| 位置 | 现状 | 改法 |
|---|---|---|
| `tools/build_ship.py:149-152` | `--mid08=epoch1` 默认指向顶层 `build/epochs/mid08_epoch1_clay_done.blend`，文件已在 `_archive/` → FileNotFoundError | `fpath = resolve_asset(f"build/epochs/{fname}")`，删掉手写的 isfile 检查。默认值 `--mid08=epoch1` 保持不变。文档字符串 `:10-11` 注明快照在 `_archive/`，由 resolver 自动回落 |
| `tools/run_ship_materials.py:92` | `{tag}_epoch1_clay_done.blend`，默认 tag=ship_core6，已归档 | `resolve_asset(...)`；默认 tag 不改 |
| `tools/run_ship_materials.py:104-105` | 不管 tag 是什么都读顶层 `mid08_epoch2_{textured,damaged}.blend`，已归档 | `resolve_asset(...)` |
| `tools/run_mat_mid08.py:17` | `SRC` 已归档 | `resolve_asset("build/epochs/mid08_epoch1_clay_done.blend")` |
| `tools/run_mat_mid08_damaged.py:26` | `SRC_EPOCH2` 已归档 | `resolve_asset("build/epochs/mid08_epoch2_textured.blend")` |
| `tools/gui_restart.py:67` | 默认 `build/samples/ship_assembly_v1.blend`（已归档） | **本单不改**（GUI 脚本冻结），只在交付汇报里列出 |
| `tools/make_progress_board.py:22-24`（经 `:64` 读图） | 3 张 `renders/final/ship_core6_*.png` 已归档，缺图时静默变成空卡 | 在 `:64` 读图处统一 `resolve_asset(path, must_exist=False)` |
| `tools/measure_assemblies.py:645`（以及 `:9` 文档字符串） | 默认 `build/samples/blockout_v1.blend` 已归档 | 默认值和 argv[1] 都走 `resolve_asset` |

### 3.3 历史检查脚本（机械替换，只把路径换成 `resolve_asset(...)`，其它逻辑和输出路径一律不动）

`checks_trs_mid_v1.py:30,31`（`:7` 文档字符串顺带改）、`checks_B1_fwd_wedge_v7a.py:7`、`checks_B2_cockpit_v2_freeze.py:35,36`（该文件没有 ROOT，补 3 行导入，去掉 `X:/...` 绝对路径）、`checks_eng_housing_v7.py:16,17`、`checks_fwd_wedge_v4.py:7,8`（原来按 cwd 解析，改成按 ROOT 解析）、`checks_mid08_v13.py:93`、`checks_mid08_v13d.py:19`、`closeups_eng_housing_v7.py:16`、`closeups_fwd_wedge_v4.py:9`、`closeups_mid08_v13.py:4`、`closeups_mid08_v13c.py:4`、`closeups_mid08_v13d.py:4`、`closeups_mid08_v13e.py:4`、`closeups_mid08_v13f.py:4`、`diff_mid08_v11.py:52`。`checks_mid08_v11.py` 只改 `:4` 的文档字符串。写死 ROOT 绝对路径的脚本，改成用 `__file__` 推导。

**不改**：`tools/probes/*`、`_probe/*`、`modules/versions/*`。

## 4. H3 · 写入护栏（必修）

| 位置 | 风险 | 改法 |
|---|---|---|
| `tools/run_ship_materials.py:138-140` | 写 `build/epochs/{tag}_epoch2_{mode}.blend`；tag=ship_v11 时会覆盖两个封版里程碑。保存前 `:124-131` 会删掉全部灯光和相机，再重建展示布光 | `stamp=time.strftime("%Y%m%d%H%M")`；`out_name=f"{tag}_epoch2_{mode}_{stamp}"`；`out_blend=guard_output(os.path.join(ROOT,"build","samples",out_name+".blend"))`。删灯逻辑不改，在函数 docstring 里写明「会删除并重建灯光，只能用于白模源」 |
| `tools/run_ship_materials.py:143-156` | 成片写 `renders/final/{tag}_epoch2_{mode}_{cam}.png`；tag=ship_v11 时会覆盖现有 10 张封版成片 | 改写到 `renders/sample/{out_name}_{cam}.png`（`out_name` 已带时间戳） |
| `tools/run_ship_materials.py` 渲染段 | 不拿 `build/render.lock` | 复用 `build_ship` 现有的 render.lock 获取函数（`tools/build_ship.py:274` 附近，先读代码确认函数名）把渲染段包起来 |
| `tools/rig_ship.py:394` | 不传第二个参数时 `out_path=in_path`，原地覆盖输入文件（`build/epochs/_archive/*.blend1` 就是这么来的） | 没有 out 参数就报错退出；`out_path=guard_output(out_path)` |
| `tools/build_ship.py:556-559`、`tools/run_module.py:857-860` | `--out` / `OUT_NAME` 不做校验，传绝对路径或 `../epochs/x` 就能写进封版目录 | 保存前套一层 `guard_output(...)` |
| `tools/run_mat_mid08.py:194-202`、`tools/run_mat_mid08_damaged.py:170-175` | `name` 来自 argv，可以路径穿越 | `out_blend` 套 `guard_output(...)` |

## 5. `tools/README.md`（必修）

1. **函数名写错的（M4）**：
   - `:11` 的 `apply_hull_lights(...)` 改为 `build_hull_lights(apply_emissive_maps=True)`（`tools/build_hull_lights.py:354`，有 `__main__`），并注明它会调用 `apply_top_detail_maps(damaged=True)`。
   - `:12` 的 `apply_hull_light_beams(...)` 改为 `build_beams(density=0.0045, anisotropy=0.72, include_extra_lights=())`（`:126`，有 `__main__`，前提是已存在 `HL_S*` 灯）。
   - `:14` 删掉 `--preset=` 与 `apply_env_preset`。真实入口是 `PRESETS["deep_space"|"storm_cloud"|"deep_abyss"](cam_pos, cam_fwd, cam_right, cam_up, ship_center)`，没有 `__main__`；参数必须是 `mathutils.Vector`。不写调用示例，只写签名。
2. **示例命令**：
   - `:21` 写明输出改到了 `build/samples/` 与 `renders/sample/`，并带时间戳；
   - `:33` 的 `run_module` 示例换一个新样件名，避免在顶层新建 `mid08_v13f.blend` 盖过归档版；
   - `:34` 注明 epoch1 快照在 `_archive/`，由 resolver 自动回落；
   - `:39`、`:40` 的源文件路径加上 `_archive/`；
   - `:65` 的 `epoch_verify` 路径加上 `_archive/`；
   - `:53` 和 `:84` 补一句「旧样件已归档到 `build/samples/_archive/`，脚本经 `resolve_asset` 自动回落」。
3. **补登 17 个未登记脚本**，各写一句用途（读脚本头部 docstring；没有 docstring 的读代码概括）：`analyze_ship_structure.py`、`checks_B1_fwd_wedge_v7a.py`、`checks_B2_cockpit_v2.py`、`checks_B2_cockpit_v2_freeze.py`、`checks_b2_cockpit_v1.py`、`checks_eng_housing_v7.py`、`checks_fwd_wedge_v4.py`、`checks_fwd_wedge_v5.py`、`checks_fwd_wedge_v6.py`、`checks_trs_mid_v1.py`、`closeups_eng_housing_v7.py`、`closeups_fwd_wedge_v4.py`、`closeups_fwd_wedge_v6.py`、`compute_curvature_spec.py`、`make_progress_board.py`、`review_corner_check.py`、`review_plan_overlay.py`；新建的 `asset_paths.py`、`checks_f1_repro.py` 也一并登记。
4. 更新 `tools/README.md` 文件头的「更新」时间。

## 6. Principled BSDF 按类型查找（低优先，做完 §2–§5 再做）

在 `modules/ship_kit.py` 新增：

```python
def find_principled(nt):
    return next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
```

把按显示名 `nodes.get("Principled BSDF")` 查找的地方替换成它。中文 UI 下显示名是「原理化 BSDF」，按名查会找不到（be4d377 的同类问题）。要替换的位置：

- `modules/ship_kit.py:55`
- `modules/mod_B0_mid08.py:83`
- `modules/mod_B1_blockout.py:192`
- `modules/mod_B2_cockpit.py:280`
- `modules/mod_mid_plate.py:20`
- `tools/run_module.py:202`
- `tools/build_ship.py:210`

原来的 `if b:` 保护照旧保留。`modules/versions/`、`tools/build_l1.py` 不改。

**只换查找方式，不得改变任何几何、材质参数或调用顺序。**

## 7. 不在本单范围（看到也不许改，写进汇报的「顺带发现」即可）

- `ship_kit.add_bevel` 默认 `limit_method="ANGLE"`：改了会改变全船几何，不在本轮。
- 灯光强度、AO、bounces、色彩管理（Q3 未定）。
- 动画与时间轴（20s 版本在老大 GUI 里）。
- 左舷反字（在 F2 里处理）。
- `docs/` 下的路径文字（由主控同步）。

## 8. 验收（全部通过才交付）

新建 `tools/checks_f1_repro.py`，用下面这条命令跑，输出单行 `DSH_RESULT {...}`：

```
blender.exe -b --factory-startup --python tools/checks_f1_repro.py
```

要求 `ok:true`，并逐项给出：

1. **H1**：空场景下 `mat_B0_mid08.apply_materials()` 与 `mat_B0_mid08_damaged.apply_materials()` 都能跑通；NewGeometry 只有 Pointiness 接了出线。
2. **H2-a**：§3.2 和 §3.3 列出的每一个路径常量，`resolve_asset` 都能解析到一个存在的文件。用 `importlib` 或正则从源码里取出路径字符串逐个解析，不要把清单手抄进脚本。
3. **H2-b**：`resolve_asset("build/epochs/不存在.blend")` 抛 FileNotFoundError，信息里含两处尝试路径；`must_exist=False` 时返回候选 1。
4. **H3**：对以下路径调用 `guard_output`，都要抛 PermissionError：`build/epochs/x.blend`、`build/export/x.blend`、`build/samples/../epochs/x.blend`、`X:/General-Project/Space-Ship/build/epochs/x.blend`、`C:/tmp/x.blend`。`build/samples/x.blend` 要放行。
5. **H3 静态检查**：`run_ship_materials.py`、`rig_ship.py`、`build_ship.py`、`run_module.py`、`run_mat_mid08*.py` 中，每一个 `save_as_mainfile` 调用的 filepath 都经过 `guard_output`。用 AST 检查，并列出命中的行号。
6. **只读证明**：`build/epochs/` 与 `build/export/` 下所有文件的 mtime 和 size，跑前跑后一致。由脚本自己做前后快照比对。
7. **烟测 `build_ship.py`**：`blender.exe -b --factory-startup --python tools/build_ship.py -- --out=f1_smoke_build --mid08=epoch1` 能跑完且不报 FileNotFoundError。它会在 `build/samples/f1_smoke_build.blend` 落一个样件，这是本单唯一允许的 .blend 写入。不加 `--render`。
8. 每个改动文件都能 `python -m py_compile` 通过。

## 9. 交付汇报（一段 JSON + 一段话）

```json
{"brief":"F1","ok":true,"h1":"...","h2_sites_fixed":27,"h3_guards":["file:line",...],"readme":"...","bsdf_lookups":7,
 "checks_f1_repro":{...DSH_RESULT 原样...},"files_changed":["..."],"not_done":["..."],"side_findings":["..."]}
```

再附一句：**这次修改哪里最可能有问题**。不要只报好消息。
