# -*- coding: utf-8 -*-
"""Parity: refcalib.py against the project's reference-image calibrations.

Three things are checked here:

1. **Pixel/world mapping** -- against the functions in
   ``tools/analyze_ship_structure.py`` and ``tools/measure_assemblies.py``
   (imported), and against two one-line helpers lifted out of
   ``tools/review_corner_check.py`` (that script draws at import time, so it
   cannot be imported; the functions are extracted with ``ast`` together with
   the module constants they close over).
2. **The negative-fold rule** for one-sided bodies -- the rule lives inline
   inside a function that also writes files, so the test carries a verbatim
   copy of those lines (mode ``copy``).
3. **The mirror axis** -- measured on the real reference silhouette with the
   project's own mask function, and compared against the value the main agent
   measured (mode ``spec``).

Runs in system Python (needs numpy + cv2 + PIL).

  python test_refcalib.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Result, load_function_ns, setup  # noqa: E402

P, S = setup()

from tools import analyze_ship_structure as A  # noqa: E402
from tools import measure_assemblies as M  # noqa: E402
import refcalib as C  # noqa: E402

R = Result('refcalib')

# ---------------------------------------------------------------- views
SIDE = C.View('side', 'y', 'z',
              C.Channel(A.SIDE_X0, A.L_SHIP / A.SIDE_LEN, -A.L_SHIP / 2.0),
              C.Channel(A.SIDE_TOP_Y, -A.M_PER_PX, A.SIDE_TOP_Z))
TOP = C.View('top', 'y', 'x',
             C.Channel(A.TOP_X0, A.L_SHIP / A.TOP_LEN, -A.L_SHIP / 2.0),
             C.Channel(0.0, -A.M_PER_PX, A.TOP_AXIS_Y * A.M_PER_PX))
FRONT = C.View('front', 'x', 'z',
               C.Channel(A.FRONT_CX, A.M_PER_PX, 0.0),
               C.Channel(A.FRONT_TOP_Y, -A.M_PER_PX, A.SIDE_TOP_Z))

pxs = [A.SIDE_X0, A.SIDE_X0 + 1.0, A.SIDE_X0 + 200.5, A.SIDE_X0 + A.SIDE_LEN,
       A.SIDE_X0 - 10.0, A.TOP_X0 + 0.0, A.TOP_X0 + 417.0, A.FRONT_CX,
       A.FRONT_CX + 120.25, A.FRONT_CX - 60.0]
pys = [A.SIDE_TOP_Y, A.SIDE_TOP_Y + 1.0, A.SIDE_TOP_Y + 117.0, A.SIDE_TOP_Y + 234.0,
       A.FRONT_TOP_Y, A.FRONT_TOP_Y + 55.5, A.TOP_AXIS_Y, A.TOP_AXIS_Y - 3.5]

for px in pxs:
    R.close('side/px_to_y/%g' % px, 'imported', [A.px_to_y_side(px)], [SIDE.u.to_world(px)], 1e-9)
    R.close('side/y_to_px/%g' % A.px_to_y_side(px), 'imported',
            [A.y_to_px_side(A.px_to_y_side(px))], [SIDE.u.to_px(A.px_to_y_side(px))], 1e-9)
    R.close('top/px_to_y/%g' % px, 'imported', [A.px_to_y_top(px)], [TOP.u.to_world(px)], 1e-9)
    R.close('front/px_to_x/%g' % px, 'imported', [A.px_to_x_front(px)], [FRONT.u.to_world(px)], 1e-9)
    R.close('front/x_to_px/%g' % A.px_to_x_front(px), 'imported',
            [A.x_to_px_front(A.px_to_x_front(px))], [FRONT.u.to_px(A.px_to_x_front(px))], 1e-9)

for py in pys:
    R.close('side/px_to_z/%g' % py, 'imported', [A.px_to_z_side(py)], [SIDE.v.to_world(py)], 1e-9)
    R.close('side/z_to_px/%g' % A.px_to_z_side(py), 'imported',
            [A.z_to_py_side(A.px_to_z_side(py))], [SIDE.v.to_px(A.px_to_z_side(py))], 1e-9)
    R.close('front/px_to_z/%g' % py, 'imported', [A.px_to_z_front(py)], [FRONT.v.to_world(py)], 1e-9)
    R.close('front/z_to_px/%g' % A.px_to_z_front(py), 'imported',
            [A.z_to_py_front(A.px_to_z_front(py))], [FRONT.v.to_px(A.px_to_z_front(py))], 1e-9)
    # the source reports the top half-width with abs(); the view keeps the sign
    R.close('top/px_to_x_abs/%g' % py, 'imported',
            [A.px_to_x_top(py)], [abs(TOP.v.to_world(py))], 1e-9)
    R.close('top/x_to_py/%g' % py, 'imported',
            [A.x_to_py_top(A.px_to_x_top(py), -1)], [TOP.v.to_px(A.px_to_x_top(py))], 1e-9)
    R.close('top/x_to_py_pos/%g' % py, 'imported',
            [A.x_to_py_top(A.px_to_x_top(py), 1)], [TOP.v.to_px(-A.px_to_x_top(py))], 1e-9)

# ---------------------------------------------------------------- measure.world_from_pixel
# measure_assemblies carries its own scale (one length per 834 px) while
# analyze_ship_structure uses 835: build the views from each module's own
# numbers instead of assuming they agree.
SIDE_M = C.View('side_m', 'y', 'z',
                C.Channel(M.SIDE_X0, M.L / A.SIDE_LEN, -M.L / 2.0),
                C.Channel(M.SIDE_Y0, -M.M_PER_PX, M.Z_TOP))
TOP_M = C.View('top_m', 'y', 'x',
               C.Channel(A.TOP_X0, M.L / A.TOP_LEN, -M.L / 2.0),
               C.Channel(0.0, -M.M_PER_PX, A.TOP_AXIS_Y * M.M_PER_PX))
FRONT_M = C.View('front_m', 'x', 'z',
                 C.Channel(A.FRONT_CX, M.M_PER_PX, 0.0),
                 C.Channel(A.FRONT_TOP_Y, -M.M_PER_PX, M.Z_TOP))

for px in (A.SIDE_X0, A.SIDE_X0 + 300.0, A.SIDE_X0 + A.SIDE_LEN):
    for py in (A.SIDE_TOP_Y, A.SIDE_TOP_Y + 100.0):
        t, z, _ = M.world_from_pixel('side', px, py)
        w = SIDE_M.world(px, py)
        R.close('measure/side/t/%g' % px, 'imported', [t], [(w['y'] + M.L / 2.0) / M.L], 1e-9)
        R.close('measure/side/z/%g' % py, 'imported', [z], [w['z']], 1e-9)

for px in (A.TOP_X0, A.TOP_X0 + 400.0):
    for py in (A.TOP_AXIS_Y, A.TOP_AXIS_Y - 40.0):
        t, _, x = M.world_from_pixel('top', px, py)
        w = TOP_M.world(px, py)
        R.close('measure/top/t/%g' % px, 'imported', [t], [(w['y'] + M.L / 2.0) / M.L], 1e-9)
        R.close('measure/top/x/%g' % py, 'imported', [x], [w['x']], 1e-9)

for px in (A.FRONT_CX, A.FRONT_CX + 40.0):
    for py in (A.FRONT_TOP_Y, A.FRONT_TOP_Y + 80.0):
        _, z, x = M.world_from_pixel('front', px, py)
        w = FRONT_M.world(px, py)
        R.close('measure/front/x/%g' % px, 'imported', [x], [w['x']], 1e-9)
        R.close('measure/front/z/%g' % py, 'imported', [z], [w['z']], 1e-9)

# ---------------------------------------------------------------- lifted helpers (ast)
yv_side, ns_s = load_function_ns('tools/review_corner_check.py', 'yv_side')
yv_top, ns_t = load_function_ns('tools/review_corner_check.py', 'yv_top')
SIDE211 = C.View('side211', 'y', 'z',
                 C.Channel(ns_s['SX0'], ns_s['L'] / ns_s['SLEN'], -ns_s['L'] / 2.0),
                 C.Channel(ns_s['STY'], -ns_s['M'], ns_s['STZ']))
TOP211 = C.View('top211', 'y', 'x',
                C.Channel(ns_t['TOP_X0'], ns_t['L'] / ns_t['TOP_LEN'], -ns_t['L'] / 2.0),
                C.Channel(0.0, -ns_t['M'], ns_t['AX'] * ns_t['M']))
for y in (-20.0, -13.5, 0.0, 6.25, 18.0):
    R.close('ast/yv_side/%g' % y, 'ast', [yv_side(y)], [SIDE211.u.to_px(y)], 1e-9)
    R.close('ast/yv_top/%g' % y, 'ast', [yv_top(y)], [TOP211.u.to_px(y)], 1e-9)

axes = {'analyze/measure': A.TOP_AXIS_Y, 'review_corner_check': ns_t['AX']}
R.add('axis constants in source', 'spec', 'note', compared=2,
      detail='top axis px: ' + ', '.join('%s=%g' % (k, v) for k, v in axes.items()))

# ---------------------------------------------------------------- fold rule (copy)
def fold_ref(a, b):
    """Verbatim copy of the inline rule in measure_assemblies.measure()."""
    lo, hi = sorted((a, b))
    if lo < 0 < hi:
        return [0.0, hi]
    elif hi <= 0:
        return [abs(hi), abs(lo)]
    return [lo, hi]


for lo, hi in ((-2.0, 6.0), (-6.0, -2.0), (2.0, 6.0), (0.0, 3.0), (-3.0, 0.0), (6.0, -2.0)):
    R.close('fold/%g-%g' % (lo, hi), 'copy', fold_ref(lo, hi), list(C.fold_interval(lo, hi)), 0.0)

# ---------------------------------------------------------------- mirror axis (spec)
img, bg = M.load()
mask = M.view_mask(img, bg, 'top')
roi_y0 = M.REGIONS['top'][1]
best, curve = C.mirror_axis(mask, 195.0, 230.0, 0.5, row0=roi_y0)
iou = dict(curve)
ok_best = abs(best - 213.0) < 0.5
ok_iou = abs(iou[best] - 0.967) <= 0.001
R.expect('mirror/axis', 'spec', ok_best, 'best %.1f' % best, max_diff=abs(best - 213.0))
R.expect('mirror/iou', 'spec', ok_iou, 'iou %.4f at %.1f' % (iou[best], best),
         max_diff=abs(iou[best] - 0.967))
R.add('mirror/curve', 'spec', 'note', compared=len(curve),
      detail='; '.join('%.1f:%.4f' % (a, v) for a, v in curve
                       if abs(a - 207.0) < 1e-9 or abs(a - 211.0) < 1e-9
                       or abs(a - 213.0) < 1e-9 or abs(a - 214.5) < 1e-9))

doc = R.report()
sys.exit(0 if doc['status'] == 'pass' else 1)