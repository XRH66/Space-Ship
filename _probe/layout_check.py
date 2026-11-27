"""布局检查：算出叠板占位区与每个功能件的占地，检查越界与相互重叠。"""
import itertools

# 叠板占位（shift 后，scale 0.78/0.56，取外包络 = 第一层 0.78）
ARMOR = [
  ('fwd',    [(0.00,0.00),(3.10,0.00),(3.10,2.00),(2.30,2.80),(0.00,2.80)], (0.0, 0.0)),
  ('fwd_up', [(0.02,2.84),(2.32,2.84),(3.10,3.64),(3.10,5.88),(0.02,5.88)], (0.0, 0.0)),
  ('mid_up', [(3.12,2.82),(3.12,5.90),(13.30,5.90),(13.30,2.30),(11.60,2.30),(11.60,2.82)], (-1.60, 0.0)),
  ('mid_lo', [(3.12,0.00),(11.58,0.00),(11.58,2.80),(3.12,2.80)], (1.20, 0.0)),
  ('aft',    [(13.32,0.00),(20.70,0.00),(20.70,4.60),(19.70,5.90),(13.32,5.90)], (0.0, 0.90)),
]

def layer_bbox(pts, scale, shift):
    cx = sum(p[0] for p in pts)/len(pts)
    cy = sum(p[1] for p in pts)/len(pts)
    sp = [(cx + (x-cx)*scale + shift[0], cy + (y-cy)*scale + shift[1]) for (x,y) in pts]
    xs=[p[0] for p in sp]; ys=[p[1] for p in sp]
    return (min(xs), min(ys), max(xs), max(ys))

STACK = {}
for nm, pts, sh in ARMOR:
    STACK[nm] = layer_bbox(pts, 0.78, sh)

# 功能件占地 (name, plate, u0, v0, u1, v1)
PARTS = [
  ('step_run',      'mid_lo', 3.53, 0.34, 4.03, 2.44),
  ('louver_1',      'mid_lo', 4.80, 0.27, 5.90, 2.57),
  ('warning_stripe','mid_up', 9.75, 3.38, 13.15, 4.02),
  ('handle_1',      'mid_up', 9.83, 5.37, 11.28, 5.47),
  ('handle_3',      'aft',   13.68, 1.40, 14.93, 1.50),
  ('louver_2',      'aft',   15.40, 0.20, 18.50, 2.24),
  ('sensor_1',      'mid_up',12.63, 3.03, 12.87, 3.18),
  ('sensor_2',      'aft',   19.73, 3.53, 19.97, 3.68),
  ('hazard_1',      'mid_up',12.52, 5.39, 12.69, 5.51),
  ('hazard_2',      'aft',   19.51, 1.89, 19.69, 2.01),
  ('ring_1',        'mid_up', 3.93, 2.93, 4.17, 3.17),
  ('ring_2',        'mid_up',10.98, 2.93, 11.22, 3.17),
  ('ring_3',        'aft',   19.73, 2.98, 19.97, 3.22),
  ('ring_4',        'aft',   19.73, 1.08, 19.97, 1.32),
  ('groove_1',      'aft',   16.80, 0.40, 19.00, 0.70),
]

def overlap(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])

print('=== 功能件 vs 叠板占位 ===')
bad = 0
for name, plate, u0, v0, u1, v1 in PARTS:
    s = STACK[plate]
    if overlap((u0,v0,u1,v1), s):
        print('  CONFLICT %-14s on %-7s  part=(%.2f,%.2f)-(%.2f,%.2f)  stack=(%.2f,%.2f)-(%.2f,%.2f)' % (name, plate, u0,v0,u1,v1, *s))
        bad += 1
print('  越界件数:', bad)

print('=== 功能件两两重叠 ===')
bad2 = 0
for (n1,_,a0,b0,a1,b1),(n2,_,c0,d0,c1,d1) in itertools.combinations(PARTS, 2):
    if overlap((a0,b0,a1,b1),(c0,d0,c1,d1)):
        print('  OVERLAP %s <-> %s' % (n1, n2))
        bad2 += 1
print('  重叠对数:', bad2)

print('=== 叠板占位一览 ===')
for k, v in STACK.items():
    print('  %-7s (%.2f,%.2f)-(%.2f,%.2f)' % (k, *v))