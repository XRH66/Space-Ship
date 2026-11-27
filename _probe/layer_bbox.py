ARMOR = [
  ('fwd',    [(0.00,0.00),(3.10,0.00),(3.10,2.00),(2.30,2.80),(0.00,2.80)]),
  ('fwd_up', [(0.02,2.84),(2.32,2.84),(3.10,3.64),(3.10,5.88),(0.02,5.88)]),
  ('mid_up', [(3.12,2.82),(3.12,5.90),(13.30,5.90),(13.30,2.30),(11.60,2.30),(11.60,2.82)]),
  ('mid_lo', [(3.12,0.00),(11.58,0.00),(11.58,2.80),(3.12,2.80)]),
  ('aft',    [(13.32,0.00),(20.70,0.00),(20.70,4.60),(19.70,5.90),(13.32,5.90)]),
]
def bbox(pts):
    xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))
def scale_pts(pts, s):
    cx = sum(p[0] for p in pts)/len(pts)
    cy = sum(p[1] for p in pts)/len(pts)
    return [(cx + (x-cx)*s, cy + (y-cy)*s) for (x,y) in pts]
print('%-8s %-26s %-26s %-26s' % ('plate','base bbox','layer1 (0.78)','layer2 (0.56)'))
for nm, pts in ARMOR:
    b  = bbox(pts)
    b1 = bbox(scale_pts(pts, 0.78))
    b2 = bbox(scale_pts(pts, 0.56))
    f = lambda t: '(%.2f,%.2f)-(%.2f,%.2f)' % t
    print('%-8s %-26s %-26s %-26s' % (nm, f(b), f(b1), f(b2)))