import os
MOD = r'X:\General-Project\Space-Ship\modules\mod_B1_fwd_wedge.py'
t = open(MOD, encoding='utf-8').read()
t = t.replace('CHEEK_YS = [-17.20, -17.15, -16.40, -16.35, -14.0, -10.20, -6.20]',
              'CHEEK_YS = [-17.20, -17.15, -16.30, -16.25, -14.0, -10.20, -6.20]')
t = t.replace('    if y <= -16.40:\n        return CHEEK_LIP_HI\n    if y < -16.35:\n        return CHEEK_LIP_HI + (CHEEK_LIP - CHEEK_LIP_HI) * (-16.40 - y) / 0.05',
              '    if y <= -16.30:\n        return CHEEK_LIP_HI\n    if y < -16.25:\n        return CHEEK_LIP_HI + (CHEEK_LIP - CHEEK_LIP_HI) * (-16.30 - y) / 0.05')
open(MOD, 'w', encoding='utf-8').write(t)
print('NOTCH EXTENDED')