# 派活单 B1 · 识别八问（其余 44 个节点）

你是执行者。目标：把 `gate/ident.json` 里还没写的节点补齐，格式和已有的 SPD_keel / FWD_wedge / MID_plate / ENG_housing 四个完全一致，然后让 skill 的 `gate.py ident` 通过。

## 必读
- `gate/ident.json`（已有 4 个节点是样板，字段照抄：interface / symmetry / repeat / outline / height / assembly / surface / conform / conform_reason / conform_why / section_along / section_around / inherited / evidence）
- `docs/COMPONENT_TREE.md`（48 个节点清单、role、级别、来源）
- `AGENTS.md`「证据纪律」与「参考图的作用边界」：**看不清的不许编具体造型**；来源是 rule 的件写明「按规制自创」，不要写成从图上看到的
- skill `C:\Users\13179\.dsh\skills\blender-reference-modeling\`：`SKILL.md` 里「八问」的定义、`scripts/gate.py`、`scripts/ref_trace.py`（切局部放大图）

## 只许写
`gate/ident.json`、`gate/crops/<节点id>.png`（新建）。其它一律不动。注意：`gate/crops/MID_plate_read.png` 是我的核对图，不要覆盖；MID_plate 节点的内容也不要改。

## 要求
1. 每个节点切一张参考局部放大图到 `gate/crops/<id>.png`（来源是纯 rule 且参考上找不到位置的，写 `"evidence": []` 并在 outline 里注明「参考不可见，按规制」）
2. 每个节点在放大图上**用框标出你认为它在哪**（框旁写 id），让人能一眼否掉；不确定的用虚线框并在 JSON 里写「待核」
3. `interface` 写 t / Z / X 区间时用 `spec.t_of_px`、`spec.z_of_px` 换算，写明来自哪个视图的哪几个像素
4. `parent` 按 COMPONENT_TREE 的总成归属；节点 id 与 TASK_LEDGER.json 一致
5. 跑 `python <skill>/scripts/gate.py ident gate/ident.json`（参数以 gate.py 的 usage 为准）直到通过

## 最终只回复（≤ 20 行）
补了多少个节点；gate.py 结果原文最后 3 行；标「待核」的节点列表和原因；至少 2 条你没把握的判断。
