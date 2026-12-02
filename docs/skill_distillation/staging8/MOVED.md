# MOVED（SK3-leftover）

清掉 SK3-fix 的 `MOVED.md`「没动的」一节里留下的三处残留。

## 1. 通用篇里的两条读数

| # | 读数 | 通用篇原位 | 案例篇落点 |
|---|---|---|---|
| 1 | `img_probe` → `img_measure` 回代：正交渲染上误差 0.22%，约 0.6 px | `toolchain.md` 阶段表「1 识别：量尺寸」行 | **案例篇原本没有** → 新增到 `case-xiuxian.md` 附 A（标「SK3-leftover 移入」） |
| 2 | 台肩差 0.4、倒角 0.25 → 96 个退化面；降到 0.15 后 0 | `geometry-math.md` §5「台阶高 ≥ 2·w_b」条 | `case-gauntlet.md` 第 7 行（原有，且更全：销身 2.4 / 销帽 2.8） |

通用篇侧只留规则与验证方式：

- 第 1 条写成「正交渲染上给已知长度回代，误差压在亚像素级（读数见 `case-xiuxian.md` 附 A）」，「已验证」标注保留。
- 第 2 条规则「台阶高 ≥ 2·w_b」原样保留，例子改成现象（台阶高不够 → 活 Bevel 挤出一片退化面 → 把倒角降下来），指针保留。

## 2. 顺带清掉的一条（超出派活单 3 项）

`math-form.md` §3.7「3. **公平**」那条括号里还有一处真批次号 + 读数：「（C1 吃过两次亏：没对位、山面镜像下垂 1.75 m 被算成"真转角的代价"）」。这是本单按派活单 §3 做批次号 grep 时露出来的，不在原清单里。

改成「（吃过两次亏：一档没沿视线对位、另一档把山面镜像的下垂算成了「真转角的代价」；读数见 `case-xiuxian.md`）」——`1.75 m` 在 `case-xiuxian.md` 阶段七那张表里本来就有。
若主控认为超范围，回退 `diffs/reference-math-form.md` 一处即可，其余不受影响。

## 3. `roofkit.py` 的批次号标识符

| 旧名 | 新名 | 类型 | 兼容方式 |
|---|---|---|---|
| `e1_items()` | `midaxis_rafter_items()` | `BladeCorner` 的方法 | 类内别名 `e1_items = midaxis_rafter_items` |
| `self.E1` | `self.eave_pts` | `TrueCorner` 的属性 | `@property` + `@E1.setter` |
| `self.E1th` | `self.eave_th` | `TrueCorner` 的属性 | `@property` + `@E1th.setter` |

名字取「这是什么」而不是「这是哪一批」：不放角梁时法向指向中轴、长度按 `span_cap` 截的椽件；前檐下皮的本体点与它们的切线角。
三处别名旁都写了「旧名，来自 case-xiuxian 的批次号，保留兼容；新代码用 <新名>」。

注释 / docstring 里的批次号同时改成参数描述：`axis_beam=False`（不放角梁）、`sag = 0 / 1`；`jl_tail_fixed` 那条注释里的 `2800` 改成「回归核对旧方案用（读数见 case-xiuxian.md）」。

## 4. 行为没变的证据

- `roofkit.py --selftest` 改名前后的输出**逐行相同**（`_out/selftest_before_after.txt`，统一 diff 为空）。
- `probes/alias_equivalence.py`：同一组参数下五个档位（真转角 sag = 1 / 0.4 / 0，刀锋族 axis_beam = False / True）的多边形汤**逐元素相等**（4830 / 4830 / 4830 / 1188 / 1712 个），`summary` 字典也相等；`hasattr(K, 'E1')` / `hasattr(K, 'E1th')` / `hasattr(K, 'e1_items')` 全为真，`e1_items.__func__ is midaxis_rafter_items`，旧名赋值（setter）与读回都通。

## 5. 没动的

- `roofkit.py` 里小写的 `e0 / e1 / e2`：边向量与正交基的数学中间量，不是批次号。
- `case-*.md` 里的 C1 / C2 / E1 / B3：案例篇记录读数，按规则允许。
- `animated-assets.md` 的 `E1 可动装配`：skill 自己的阶段代号（E1 / E2 / E3），不是案例批次。