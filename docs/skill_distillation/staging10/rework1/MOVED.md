# MOVED（SK5-fix-rework1）

## 1. `audit_instances --allow` 的匹配对象（返工第 1 项）

- **改前**：`src = inst.parent.original.name` 取的是**载体**，`--allow` 只能写载体名——`--allow SET1,SET1` 会把一套内部所有穿插一起放过，`--allow DOU,GONG` 一条都匹配不上。
- **改后**：每个实例记 `carrier` / `src`（`inst.object.original.name`）/ `pid` 三样，`--allow A,B` 按**源对象名**匹配且**只放过同一套内部**；新增 `--allow-cross A,B` 放过跨套的设计接触。
- **套号怎么判**（两种都实测了）：
  - 集合实例空物体：每个空物体一套，载体名天然不同；`persistent_id` 是 `(对象索引, 哨兵…)`，同源件之间不变化。
  - GN `Instance on Points` + `Collection Info`：共用一个载体，`persistent_id` 是 `(对象索引, 0, 点序号, 哨兵…)`——**同一源件多次出现时会变的那几位才是套号**，代码按此自适应取位。
  - 判不出（同源多实例但 pid 完全相同）→ 打印 `SET_UNKNOWN …` 并**不放行**，不静默当同一套。
- 输出：`allowed_contacts` / `by_pair` 的键是 `DOU × GONG`（跨套的加「（跨套）」后缀），`sample` 里带 `a_set` / `b_set`（载体 + 套号）与位置。
- 白名单里写了不存在的源件名会打一条 warning（提示现在按源件名匹配，不是载体名）。

## 2. anchor 数值必须有限（返工第 2 项）

`gate.py` 的 `anchor.value` / `error_budget` / `checks[].value` 改成 `math.isfinite` 校验（NaN / Infinity 一律拦），`--selftest` 加 3 条反例（value NaN、value inf、checks value inf）。

## 3. 探针

- `probes/allow_probe.py`：两种实例方式 × 8 个用例（无白名单 / 套内 / 顺序反 / 套内+跨套 / 单套 / `--allow` 缺段 / `--allow-cross` 缺值 / 对象模式回归）。
- `probes/anchor_finite_probe.py`：正常值 pass，NaN / Infinity / error_budget NaN / checks inf 全 fail。