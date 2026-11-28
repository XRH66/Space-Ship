import os
MOD = r'X:\General-Project\Space-Ship\modules\mod_B1_fwd_wedge.py'
t = open(MOD, encoding='utf-8').read()
reps = [
    (', [(-17.55, xc)], [(', ', [(-17.55, 0.0)], [('),
    (', [(-14.0, xc)], [(', ', [(-14.0, 0.0)], [('),
    ('B_D1, -TH27), bow]', 'B_D1, -TH27)]'),
    ('B_D2, -TH27), bow]', 'B_D2, -TH27)]'),
    ('B_D1, 0.0), bow]', 'B_D1, 0.0)]'),
    ('B_D2, 0.0), bow]', 'B_D2, 0.0)]'),
    ('B_D1, -TH20), bow]', 'B_D1, -TH20)]'),
    ('B_D2, -TH20), bow]', 'B_D2, -TH20)]'),
]
for a, b in reps:
    assert a in t, 'missing: ' + a
    t = t.replace(a, b)
open(MOD, 'w', encoding='utf-8').write(t)
print('BANDS FIXED')