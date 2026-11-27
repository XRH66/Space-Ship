STACK = {
  'fwd':    (0.45,0.35,2.65,2.45),
  'fwd_up': (0.40,3.15,2.70,5.55),
  'mid_up': (3.45,2.65,9.50,5.65),
  'mid_lo': (6.10,0.30,11.30,2.50),
  'aft':    (14.10,2.60,19.60,5.70),
}
PARTS = [
  ('step_run','mid_lo',3.53,0.34,4.03,2.44),
  ('louver_1','mid_lo',4.80,0.27,5.90,2.57),
  ('warning_stripe','mid_up',9.75,3.38,13.15,4.02),
  ('handle_1','mid_up',9.83,5.37,11.28,5.47),
  ('handle_3','aft',13.68,1.40,14.93,1.50),
  ('louver_2','aft',15.40,0.20,18.50,2.24),
  ('sensor_1','mid_up',12.63,3.03,12.87,3.18),
  ('sensor_2','aft',19.73,3.53,19.97,3.68),
  ('hazard_1','mid_up',12.52,5.39,12.69,5.51),
  ('hazard_2','aft',19.51,1.89,19.69,2.01),
  ('ring_1','mid_up',10.98,2.93,11.22,3.17),
  ('ring_2','aft',19.73,2.98,19.97,3.22),
  ('ring_3','aft',19.73,1.08,19.97,1.32),
  ('groove_1','aft',16.80,0.40,19.00,0.70),
]
import itertools
def ov(a,b): return not (a[2]<=b[0] or b[2]<=a[0] or a[3]<=b[1] or b[3]<=a[1])
bad=0
for n,p,u0,v0,u1,v1 in PARTS:
    s=STACK[p]
    if ov((u0,v0,u1,v1),s):
        print('CONFLICT',n,'on',p,(u0,v0,u1,v1),'vs',s); bad+=1
bad2=0
for (n1,_,a0,b0,a1,b1),(n2,_,c0,d0,c1,d1) in itertools.combinations(PARTS,2):
    if ov((a0,b0,a1,b1),(c0,d0,c1,d1)):
        print('OVERLAP',n1,'<->',n2); bad2+=1
print('RESULT conflicts=%d overlaps=%d' % (bad,bad2))