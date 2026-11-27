# tools/ 索引

> 形成：2026-11-26 23:5x（America/Los_Angeles）　维护：主控
> 项目不是 git 仓库：版本靠 `modules/versions/`、`build/samples/`、`build/epochs/` 与本索引留档。

## 现行（v13f 复现与日常流程必用）

| 文件 | 干什么 | 怎么用 |
|---|---|---|
| `run_module.py` | 无头跑一个构件模块 `build(ctx)`，落盘样件 `.blend`（唯一允许写样件的入口） | `blender.exe -b --factory-startup --python tools/run_module.py -- modules/mod_B0_mid08.py mid08_v13f` |
| `checks_mid08_v13f.py` | v13f 验收校验（依赖 `modules/versions/mid08_v13e.py`、`_probe/side_fixed_mid08_v13{e,f}.png`） | `blender.exe -b --factory-startup --python tools/checks_mid08_v13f.py` |
| `closeups_mid08_v13f.py` | v13f 近景出图 | 同上 |
| `diff_mid08_v11.py` | **固定机位 side 正交出图 + 像素差**；第 71 行写 `_probe/side_fixed_<名>.png`（checks 依赖它） | 参数在 `--` 之后，见文件头 `ARGV` |
| `gui_open.py` | 送显：GUI 当前场景另存 `build/gui/before_*.blend`，再开样件副本 `build/gui/view_*.blend` | `python tools/gui_open.py build/samples/<名>.blend` |
| `ds.sh` | 派单给 DeepSeek（dsh web 3080）：`start / send / wait / status` | 见 `Handoffs/Handoff202611262331.md` §3 |
| `restart_dsh_web.ps1` | 重启 dsh web（从用户环境变量注入 token，不落盘） | PowerShell 运行 |
| `health.ps1` | 心跳初筛（进程 / 端口 / 存档年龄 / 内存）；终判必须靠 `rt_do` | PowerShell 运行 |
| `save_snapshot.py` | 轮转 3 槽保存 `build/autosave/ship_autosave_{A,B,C}.blend` | GUI 或无头内执行 |

## 主控探针 `probes/`（只读，开样件量数，不写任何文件）

都是无头一次性脚本：`blender.exe -b --factory-startup --python tools/probes/<名>.py`，结果打印 JSON。路径写死了当时的样件，复用时改第 2–5 行。

| 文件 | 当时用途 |
|---|---|
| `probe.py` | v13c 全部网格包围盒（定位不漂核对） |
| `probe2.py` | v13c 每对象连通岛统计（找游离件） |
| `probe3.py` | 后端框 / band_02 在 y=7.472 截面点，frame_int 后端面（v13d 端框接缝） |
| `probe4.py` / `probe6.py` | D9 包围盒与到内衬 / band / frame_int 的最近距离、穿入点计数（v13d D9 根因：穿透而非悬空） |
| `probe5.py` | 红灯到芯墙 / 端盖 / 端框距离，芯墙截面点（灯柱父件） |
| `probe_neck.py` | 加载模块读 `SEC` 截面、ZT/ZB/ZS 与 Y 关键站（颈部设计输入） |
| `neck_probe.py` | v13c 颈区 y 7.2–10.3 各对象 x/z 范围 |
| `neck_probe2.py` | v13e 颈部件 x/y/z 范围（定位「大 X」：块伸到 x=13，D025 根因） |
| `epoch_verify.py` | 无头重开 `build/epochs/mid08_epoch1_clay_done.blend` 验对象数 / tris / 非流形 / 材质 |

## 派单前审查 `workflows/`（Claude Workflow 脚本，存档用）

| 文件 | 用途 |
|---|---|
| `verify-v13c-brief-*.js` / `verify-v13d-brief-*.js` | 3 个只读视角（可行性 / 数字 / 缺口）审单子，派单前跑 |
| `audit-docs-v13f-*.js` | v13f 封版后文档审计 |

再用：在 Claude Code 里 `Workflow({scriptPath: "tools/workflows/<名>.js"})`；里面的 brief 路径按新单改。

## dsh 插件补丁 `dsh_patches/`（改的是项目外文件，这里只留 diff）

见 `dsh_patches/README.md`。dsh 升级后若派单通道坏了，照它重打。

## 历史（保留可回退，不再用于新版本）

| 文件 | 说明 |
|---|---|
| `checks_mid08_v11/v13/v13c/v13d/v13e.py`、`closeups_mid08_v13/v13c/v13d/v13e.py` | 各版验收与近景；配合 `modules/versions/mid08_<版>.py` 复现旧版 |
| `measure_assemblies.py` | B1 全船总成量测 + 三视剪影 IoU（铺开全船时还会用） |
| `extract_contours_v2.py` | 参考图轮廓提取 → `ref/measured_v2.json`（v1 `extract_contours.py` 已被替代） |
| `build_l1.py` | 早期 L1 放样（D020 架构前），仅作参考 |
| `dsh_headless_model.yml` | `dsh --profile headless` 配置；该 profile 缺模型 key，未使用 |
