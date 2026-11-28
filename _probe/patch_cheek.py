import os
MOD = r'X:\General-Project\Space-Ship\modules\mod_B1_fwd_wedge.py'
t = open(MOD, encoding='utf-8').read()
old = 'CHEEK_YS = [-17.20, -17.0464, -17.00, -16.70, -14.0, -10.20, -6.20]'
new = ('CHEEK_YS = [-17.20, -17.15, -16.40, -16.35, -14.0, -10.20, -6.20]\n'
       'CHEEK_LIP_HI = 3.95\n'
       '\n'
       '\n'
       'def _cheek_lip(y):\n'
       '    # lip: -17.20..-16.40 raised to 3.95 to clear ROD_A / clamp A\n'
       '    if y <= -17.20:\n'
       '        return CHEEK_LIP\n'
       '    if y < -17.15:\n'
       '        return CHEEK_LIP + (CHEEK_LIP_HI - CHEEK_LIP) * (y + 17.20) / 0.05\n'
       '    if y <= -16.40:\n'
       '        return CHEEK_LIP_HI\n'
       '    if y < -16.35:\n'
       '        return CHEEK_LIP_HI + (CHEEK_LIP - CHEEK_LIP_HI) * (-16.40 - y) / 0.05\n'
       '    return CHEEK_LIP')
assert old in t
t = t.replace(old, new)
old2 = ('def _cheek_sec(y):\n'
        '    xo = _pw(OUT_FWD1, y) if y <= Y_SPD_F else _pw(OUT_FWD2, y)\n'
        '    z_top = _cheek_ridge_z(y) - DECK_T + 0.020\n'
        '    xin = xo - (z_top - CHEEK_LIP) * TH11\n'
        '    c11 = math.cos(math.radians(11.0))\n'
        '    s11 = math.sin(math.radians(11.0))\n'
        '    A = (xo, z_top)\n'
        '    B = (xo - c11 * CHEEK_T, z_top - s11 * CHEEK_T)\n'
        '    C = (xin - c11 * CHEEK_T, CHEEK_LIP - s11 * CHEEK_T)\n'
        '    D = (xin, CHEEK_LIP)\n'
        '    return [A, B, C, D]')
new2 = ('def _cheek_sec(y):\n'
        '    xo = _pw(OUT_FWD1, y) if y <= Y_SPD_F else _pw(OUT_FWD2, y)\n'
        '    z_top = _cheek_ridge_z(y) - DECK_T + 0.020\n'
        '    lip = _cheek_lip(y)\n'
        '    xin = xo - (z_top - lip) * TH11\n'
        '    c11 = math.cos(math.radians(11.0))\n'
        '    s11 = math.sin(math.radians(11.0))\n'
        '    A = (xo, z_top)\n'
        '    B = (xo - c11 * CHEEK_T, z_top - s11 * CHEEK_T)\n'
        '    C = (xin - c11 * CHEEK_T, lip - s11 * CHEEK_T)\n'
        '    D = (xin, lip)\n'
        '    return [A, B, C, D]')
assert old2 in t
t = t.replace(old2, new2)
open(MOD, 'w', encoding='utf-8').write(t)
print('CHEEK NOTCH PATCHED')