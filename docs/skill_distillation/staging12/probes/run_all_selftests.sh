#!/usr/bin/env bash
# 跑 code-index.md「怎么跑自检」表里的全部自检；每条记退出码，日志写到 _out/selftests/。
# 用法：bash run_all_selftests.sh <skill 根目录> <输出目录>
SK="$1"; OUT="$2"; mkdir -p "$OUT"
BL="/x/Blender_Version/blender-4.5.12-windows-x64/blender.exe"
export PYTHONIOENCODING=utf-8
cd "$SK" || exit 2
SUM="$OUT/summary.txt"; : > "$SUM"
run() { local tag="$1"; shift; local t0=$(date +%s); "$@" > "$OUT/$tag.log" 2>&1; local rc=$?; echo "$tag rc=$rc t=$(( $(date +%s)-t0 ))s" | tee -a "$SUM"; }
for s in formkit refcalib scanstruct silhouette_iou texture_gate detail_tex detail_decal detailgen decalsafe poly2d polyline meshbuild prims sectionkit cold_check verify_packed \
         support sweep arrange instancing parts bodies camkit multiview profilefit preview variants roofkit gate; do
  run "py_$s" python -B "scripts/$s.py" --selftest
done
run py_ref_trace python -B scripts/ref_trace.py selftest
run py_primitives python -B scripts/primitives_selftest.py
run py_facets python -B scripts/facets.py
run py_cold_check_scripts python -B scripts/cold_check.py scripts
for s in eval_audit anchor_export rigcheck layered_material flowfield rigkit decalbake maskrender boolops build_bpy meshquery; do
  run "bl_$s" "$BL" -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python "scripts/$s.py" -- --selftest
done
run bl_rigcheck_selftest "$BL" -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python scripts/rigcheck_selftest.py
echo "pycache: $(find "$SK" -name __pycache__ | wc -l)" | tee -a "$SUM"
echo ALL_DONE >> "$SUM"
