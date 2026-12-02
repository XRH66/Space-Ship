# 返工单：SK3-fix-rework1

> 主控：Claude（2026-12-01）。沿用本会话。只改 `staging7/` 里对应的文件，体例照旧。

## 验收结论

以下几项通过，不用再动：
- 35 个脚本的改动。主控用 AST 去掉 docstring 后逐个比对：除 `arrange.py` 外，代码差异只有自检入口外面那层 `reconfigure` 的 try 包装。
- 用 `gate.py` 现有字段记录阵列抽查：主控核过 `check_accept`，同一个 node 多交一条不重复计数，覆盖检查也不受影响。
- 10 处读数的去向：在 `case-gauntlet.md` / `case-xiuxian.md` 里逐条查到。
- `levels.md` 的 `gate/` 位置说明、紧固件按原型件分组、5b 必做的判据。

## 1. `loop_stations` 的 bug（代码）

主控的反向场景：60 点的圆，名义节距 10，`phase=0.0` 时 `n=63`，但返回 **64 个站**，首件在接缝处重复了一次。`phase=0.5` 和 `0.999` 正常。

原因：`starts_along` 的停止条件是 `s > s1 + 1e-9`。你传进去的 `s1 = L·(1−1e-12)` 想排除 `s = L`，但被这 1e-9 的绝对容差抵消了。

修法：不要靠 `s1` 卡边界。直接按 `k = 0…n−1` 生成 `s = (k + phase)·pitch`，逐个调 `at_arc`；或者调用 `starts_along` 后截取前 `n` 个。`phase` 写明取值范围是 [0, 1)，越界时报错。

自检补两条：
- `phase=0` 时站数 = n，首站 s = 0；
- 名义节距大于周长时 n = 1，站数也是 1。

主控另测过这几种，都正常，保持不变：顶点重复（零长段）、反向绕行、3D 闭环、两点输入报错。

## 2. 「不写缓存」那段：主控原先的裁定不对，按下面重写

你在交付里已经指出：`.pyc` 写在**被 import 的模块文件旁边**，跟命令从哪里跑无关。所以 `code-index.md` 新加的那段说「构建 / 审计命令的产物与缓存都落在项目侧，不加守卫」是错的：
- `eval_audit` / `audit_instances` / `verify_packed --check` 是从 skill 的 `scripts/` 跑起来的，会 import 兄弟模块；
- 项目的 `build.py` 会 import skill 模块。

两者都会往 skill 的 `scripts/` 写缓存。

改成下面的口径：
- **判据**：凡是会 import skill 模块的进程，都会往 skill 的 `scripts/` 写缓存，与命令在哪个目录跑无关。
- **由 skill 自己的脚本起头的命令**（自检、色板、审计、打包验真）：一律带守卫。Blender 侧是 `--python-expr "import sys; sys.dont_write_bytecode=True"`，纯 Python 侧是 `-B`。
  - 需要补的：`code-index.md` 闸门三键那张表里的 `eval_audit` / `audit_instances` 命令、`verify_packed` 用法行，以及这几个脚本 docstring 里的同类命令。
- **项目自己的 `build.py`**：在 `toolchain.md`「从项目脚本里 import skill 脚本」那段的代码示例里，在 `sys.path.insert` 之前加一行 `sys.dont_write_bytecode = True`，并说明原因。冷启动构建命令本身不必再加守卫。
- 适用范围和反例：
  - 适用：skill 目录会被发布或共享的场合；
  - 反例：项目自己目录下的模块写缓存无害，不用管。
- `_out/commands.txt` 按新口径重新出一份；跑一遍审计类命令实测缓存，交「新增文件 0」的读数。可以用 `eval_audit` 对一个最小 `.blend` 跑，`.blend` 由临时脚本生成，放在临时目录里。

`SKILL.md` 那条建议（冷启动构建补 `sys.dont_write_bytecode`）与此一致，保留。

## 3. 两处措辞

- `geometry-math.md` §4「站距下限」：原文的「< 1 mm」本身是判据，不只是读数。改成「毫米级」以后判据没了。改成跟上一句同一个判据：「加密站离已有关键站不到 2·w_b 的丢掉」，读数指针保留。
- `detail-maps.md` 新开头这一段：
  - 「用几何刻字既不合规也做不细」里的「不合规」没有依据，改成「几何刻字做不到可读的细度，面数也划不来」；
  - 「适用范围」那一条写成了「反面做法是先不做…」，读起来混乱。改成两条：
    - 适用范围：参考里至少有一处可读标识的面；
    - 另起一句说明为什么不能拖到最后——文字位置要靠锚点导出，几何封版之后就没地方量了。

## 交付

覆盖 `staging7/` 下对应的 diffs、脚本和 `_out/`，然后汇报：

```json
{"brief":"SK3-fix-rework1","loop_stations":{"phase0_count":"n","pitch_gt_L":1,"selftest":"N/N"},
 "commands_fixed_total":N,"audit_pycache_after":0,"build_py_snippet":"added","wording":["geometry-math §4","detail-maps 开头"]}
```

交付后停下。
