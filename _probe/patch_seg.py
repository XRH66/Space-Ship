import os
MOD = r'X:\General-Project\Space-Ship\modules\mod_B1_fwd_wedge.py'
t = open(MOD, encoding='utf-8').read()
old = '''    b.width = hard_w
    b.segments = 2
    b.limit_method = "WEIGHT"'''
new = '''    b.width = hard_w
    b.segments = 1
    b.limit_method = "WEIGHT"'''
assert old in t
t = t.replace(old, new)
open(MOD, 'w', encoding='utf-8').write(t)
print('SEG1')