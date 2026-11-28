import os
MOD = r'X:\General-Project\Space-Ship\modules\mod_B1_fwd_wedge.py'
t = open(MOD, encoding='utf-8').read()
t = t.replace('CHEEK_YS = [-17.20, -17.15, -16.30, -16.25, -14.0, -10.20, -6.20]',
              'CHEEK_YS = [-17.20, -17.15, -16.30, -16.25, -13.78, -13.32, -10.20, -6.20]')
old = ('def _cheek_sec(y):\n'
        '    xo = _pw(OUT_FWD1, y) if y <= Y_SPD_F else _pw(OUT_FWD2, y)\n')
new = ('def _cheek_xo(y):\n'
        '    # 卡箍 C (Y -13.62..-13.48) 让位：局部内收 0.10 m\n'
        '    xo = _pw(OUT_FWD1, y) if y <= Y_SPD_F else _pw(OUT_FWD2, y)\n'
        '    if -13.78 < y < -13.32:\n'
        '        d = min(y + 13.78, -13.32 - y)\n'
        '        xo -= 0.10 * min(1.0, d / 0.10)\n'
        '    return xo\n'
        '\n'
        '\n'
        'def _cheek_sec(y):\n'
        '    xo = _cheek_xo(y)\n')
assert old in t
t = t.replace(old, new)
open(MOD, 'w', encoding='utf-8').write(t)
print('CLAMP C RELIEF PATCHED')