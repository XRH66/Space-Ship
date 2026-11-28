import os
MOD = r'X:\General-Project\Space-Ship\modules\mod_B1_fwd_wedge.py'
t = open(MOD, encoding='utf-8').read()
t = t.replace('CHEEK_YS = [-17.20, -17.15, -16.30, -16.25, -13.78, -13.32, -10.20, -6.20]',
              'CHEEK_YS = [-17.20, -17.15, -16.30, -16.25, -13.78, -13.62, -13.48, -13.32, -10.20, -6.20]')
open(MOD, 'w', encoding='utf-8').write(t)
print('STATIONS ADDED')