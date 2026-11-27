# Space-Ship 项目工作规则

> 最后更新：2026-11-26 23:31（America/Los_Angeles）
> 项目级规则，补充全局 `~/.dsh/AGENTS.md`；冲突时项目级优先。

## 环境（2026-11-26 实测，环境变动需重验）

- Blender：`X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe`（4.5.12 LTS / Python 3.11.11）
- **不用 4.2.9**：RTX 5070 Ti 是 Blackwell（sm_120），4.2 的 CUDA kernel 不覆盖该架构
- Cycles 必须显式开 GPU（默认 `compute_device_type='NONE'`，不设等于整夜 CPU）：
  ```python
  p = bpy.context.preferences.addons['cycles'].preferences
  p.compute_device_type = 'OPTIX'
  p.get_devices()
  for d in p.devices: d.use = (d.type == 'OPTIX')
  scene.cycles.device = 'GPU'
  ```
- 主机：i5-13600KF（14C/20T）/ 31.8GB RAM / X 盘剩 377GB
- 无头调用：`blender.exe -b --factory-startup --python <script>`，单行 `print('DSH_RESULT ' + json.dumps(obj))` 回传
- 桥接插件 v2.6.0；后端 9877，addon 9876。`blender_viewport(op='launch')` 幂等拉起并自动 Connect
- **重启闭环已实测**（2026-11-26）：首次 launch 含 addon 连接 10.7s；`quit_blender` 后进程干净退出；带 file 重开 **3.1s**，对象数与 BEVEL 修改器完整保留；`rt_do` 执行 66-80ms，`rt_see` 出帧 31-84ms
- 写操作前先 `blender_viewport(op='lease', scope='...')` 拿租约

## 双通道分工

| 通道 | 干什么 | 不干什么 |
|---|---|---|
| GUI Blender 常开 + addon | 实时视口、需区域上下文的 `bpy.ops`、改一步看一眼 | 并发批量任务（抢主线程） |
| 无头 `blender -b` | 批量构建、多机位渲染、审计、子代理自测、长渲染 | 依赖视口上下文的操作 |

**同一时刻只允许一个进程写 `.blend`。长任务一律走无头，GUI 重启不打断主线。**

**每版出来先送显（2026-11-26 老大要求，修订）**：无头产物默认不会出现在 GUI 里。每个版本一出来（不论是否通过主控验收），在派下一轮之前先执行
`python tools/gui_open.py build/samples/<名>.blend`——先把 GUI 当前场景另存 `build/gui/before_<时间>.blend`，再打开样件的副本 `build/gui/view_<名>.blend` 并全显视口；GUI 只显示不建模，任何保存只写副本。结果在 `ProjectStatus.md` 记一行。

## Blender 生命周期（防卡死）

定时保存 + 心跳探活 + 保存后验证 + 失败降级，四件一起做。缺任何一件，「重启」本身就会变成新的故障点。

### 保存

- 轮转 3 槽：`build/autosave/ship_autosave_{A,B,C}.blend` 循环覆盖。禁止只存一个文件，坏状态会覆盖好状态
- 脚本执行前后包一层：`bpy.context.preferences.edit.use_global_undo = False` → 跑 → 恢复 `True`
  （**undo 栈是长时间跑代码卡死的主因**，比内存泄漏更直接）
- 大文件保存后轮询文件大小两次，稳定才算写完（避免工具超时误判）
- **保存 ≠ 存档成功**：必须用无头进程重新打开，验对象数 + 网格审计通过，这次存档才算有效
- **插件自带 autosave 不可用**：2026-11-26 实测其 `save_post` handler 抛 `TypeError: AutosaveService.autosave_packs() takes 1 positional argument but 3 were given`。保存动作本身正常，但插件自动存档功能等于废的，**必须自己在脚本层做定时保存**
- **阶段快照另存**：每个 milestone 存具名文件，与轮转槽并存，便于回退到任意成熟节点：`build/epochs/epoch1_blockout.blend` / `epoch1_clay_done.blend` / `epoch2_textured.blend` / `epoch3_final.blend`

### 重启

- 频率：建模密集期 **45 分钟**；轻编辑期 90 分钟；纯渲染期**不重启**
- 叠加阈值触发（任一命中即登记重启请求）：RSS > 8GB / 对象数 > 5000 / addon 心跳连续 2 次超时（30s）
- **延迟重启，绝不打断进行中的任务**：触发时先写 `build/restart_pending.flag`，检查是否有进行中的渲染/构建/子代理任务；有则等其自然结束，结束且**再保存一次**后才真正重启。禁止 `Stop-Process` 强杀
- 流程：保存（重启前必存）→ 无头验证 → `bpy.ops.wm.quit_blender()` → 确认进程真退出（`Get-Process blender` 为空，且 ≥60s）→ `launch(file=最近有效存档)` → 验 addon 连通 + 对象数一致
- 重启期间禁止任何渲染
- **连续 2 次重启失败 → 降级纯无头模式继续**。GUI 坏掉不许导致整夜停摆

### 已知故障模式：空闲后通道失联（2026-11-26 实测）

- **症状**：进程在、`Responding=True`、9876 端口 listen，但 `rt_do` 超时、`doctor` aborted、连 `CloseMainWindow()` 都不响应
- **处置**：优雅关闭失败后强杀（此时无进行中任务，强杀是安全的）→ `launch(file=最近存档)` → 实测 3.6 秒恢复，`rt_do` 61ms、`rt_see` 82ms
- **可能诱因**：本机有 GameViewer 与 Virtual Display 两个虚拟显示适配器，GPU 上下文在虚拟显示器上容易丢；也可能是 addon timer 被 depsgraph 重算阻塞。未定论
- **对策**：心跳必须做第三步探测；反复出现则降级纯无头（无头不依赖视口上下文）

### 渲染并发

- 同时最多 **2 个** Cycles 渲染进程（16GB 显存，每进程 1-2GB）
- 其余子代理只跑几何审计，不许各自起渲染
- 渲染任务排队，`build/render.lock` 做互斥

## 参考图的作用边界（老大 2026-11-26 澄清）

参考图是**骨架与设计语言**，不是像素级的还原目标。分辨率（1376×768，每块约 500×300 px）只决定「哪些大形能确认」，**不构成细节上限**。

- **采信**：整体轮廓、大分件位置、可辨标识（`08`、`A1.A`、`>>>>>>`）、配色与疏密节奏
- **按工程规制自创**（不假装是复刻）：分缝间距、螺栓与法兰规格、面板厚度与倒角梯队、散热鳍片密度、检修盖与线缆走向——这些由尺寸体系与工业常识推导，不是「看不清就糊弄」
- **禁止两种错**：① 脑补参考图里不存在的具体造型还说是还原；② 因为图上看不清就把细节做糙

## 证据纪律（2026-11-26 老大纠正，硬规则）

从参考图读出来的每一条结论，必须分三类标注，不许混：

| 类别 | 要求 |
|---|---|
| **实测** | 工具量出来的数字。写清测量方法（颜色阈值 / 边界扫描 / 拟合残差） |
| **目测** | 只能用于「大致位置」，**不能当作数值依据** |
| **推断** | 必须是可视化核对过的结论。没核对过的只能写成待核 |

三条铁律：
1. **不得从模糊像素推断语义**。看到一块深色形状就说「这是人头 / 这是螺栓」，属于过度解读。原图那块只有 43px 宽，AI 生成的玻璃内阴影本来就没有明确语义
2. **任何形态推断必须画在图上给人核对**。标注出「我认为这块是 X」，让用户一眼就能否掉。这一步能省掉后面整条链路的返工
3. **数值结论一律用工具实测**。目测只能给初值，初值必须标成「先验」，且写明什么条件下重校

违反过的代价：D006 第一版把玻璃里的模糊凸起判成人影，据此把全船尺寸从 48m 改到 40m，整条尺寸链被污染，改回 46m 才恢复。

## 心跳流程（每次被定时唤醒或自行续跑时执行）

1. **核对磁盘，不信记忆**：读 `ProjectStatus.md` 的最后更新时间和 `TASK_LEDGER.json`。
   - 若距上次更新超过 20 分钟，说明上一轮可能中断，先核对实际产物（`build/autosave/*.blend` 的 mtime、`modules/` 文件数）再决定从哪继续
2. **查 Blender 健康（三步，缺一不可）**：
   - 第一步 进程存在（`Get-Process blender`）
   - 第二步 端口 listen（9876）
   - 第三步 **`rt_do` 轻量往返探测，超时 10 秒** ← **只有这一步才是判决**
   - 前两步只是初筛。2026-11-26 实测过：进程在、`Responding=True`、端口 listen，但 addon 完全不回数据、连 WM_CLOSE 都处理不了。**只查端口会误判为健康**
   - 判定卡死 → 走「重启」节；连续 2 次失败降级纯无头
3. **保存**：在建模中则保存到轮转槽（`_A/_B/_C`），不覆盖
4. **更新状态**：在 `ProjectStatus.md` 的心跳表追加一行（时间 / 批次 / 完成数 / 异常）
5. **判断有没有活**：
   - 台账还有 `pending` 或未 `passed` 的条目 → 继续下一批
   - 全部 `passed`，或老大已叫停 → 写「待命」并结束这一轮，**不空转、不加戏**

## 留痕节奏（硬要求，禁止攒到收工）

| 时机 | 动作 | 写哪里 |
|---|---|---|
| 每 15 分钟 | 一行心跳：epoch / 批次 / 进度 / 异常 | `ProjectStatus.md` |
| 每批构件完成（4-6 件） | 更新账本与状态 | `TASK_LEDGER.json` + `ProjectStatus.md` |
| 每过一道门禁 G0-G5 | 一份工作记录：判据、数据、结论、图路径 | `WorkLogs/WorkLogYYYYMMDDHHmm*.md` |
| 每个 epoch 封版 | 工作记录 + 交接适用性 | `WorkLogs/` + `Handoffs/Index.md` |
| 每次 Blender 重启 | 一行：时间、原因、验证结果 | `ProjectStatus.md` |
| 出错 / 返工 / 自主拍板 | 一条决策：问题、选项、选择、理由 | `DECISIONS.md` |
| 阻塞 | BLOCKED 报告 + 记录收尾 | `WorkLogs/` + `ProjectStatus.md` |
| 收工 | 总报告 + 索引更新 | `ProjectStatus.md` + `Index.md` |

**中断保护**：任何时刻被意外终止，最后一条心跳不超过 15 分钟前，且 `ProjectStatus.md` 能独立回答「现在在哪、下一步做什么」。

## 写作用域（防踩踏）

| 角色 | 只写 |
|---|---|
| 主代理 | `spec.py`、`build_*.py`、`ProjectStatus.md`、`TASK_LEDGER.json`、`DECISIONS.md`、`renders/`、`WorkLogs/` |
| 构件子代理 / DeepSeek | `modules/mod_<批次>_<名>.py`，以及本单要求的 `tools/checks_<模块>_<版本>.py`、`tools/closeups_*.py`；样件 `.blend` 只由 `tools/run_module.py` 落盘 |
| 审计子代理 | `qa/report_<批次>.json` |
| 视觉冷读 | `qa/visual_<批次>.md` |

构件子代理**禁止**读写 `.blend`、禁止改 `spec.py`。`spec.py` 必须自包含到「一个陌生子代理读完就能建」。

## 记录约定

- 时间一律 America/Los_Angeles；文件名 `YYYYMMDDHHmm` 连写，不加分隔符
- 正文中文，UTF-8
- 链接用可解析相对路径
- 不预建空目录；新增区域必须有当前用途

## 禁止

- 删面 / 合并顶点掩盖穿模
- 布尔硬切不修边（规则切口且倒角能跟的除外）
- 把桁架、护盾、支臂糊成实心块
- **把任何小件做成裸方块**（细节要求见 `docs/BUILD_CONVENTIONS.md` §4b：三层结构 + 两处轮廓变化 + 全棱倒角 + 一凹一凸）
- **把所有面都铺满细节**（面条化，与裸方块同等不合格；按 70/20/10 留白）
- 用参考图贴图投射冒充几何起伏
- 为「看起来完成」降低几何标准
- 重复检查同一件事来制造进展感
- 未实测就写「已完成」
