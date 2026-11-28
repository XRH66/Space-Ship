import os
MOD = r'X:\General-Project\Space-Ship\modules\mod_B1_fwd_wedge.py'
t = open(MOD, encoding='utf-8').read()
old = '[(Y_LEDGE_CROSS, X_LEDGE_START), (Y_PLAT_CROSS, LEDGE_X), (-14.0, LEDGE_X)], p1))'
new = '[(Y_LEDGE_CROSS, X_LEDGE_START), (-17.10, 3.80), (Y_PLAT_CROSS, LEDGE_X), (-14.0, LEDGE_X)], p1))'
assert old in t
t = t.replace(old, new)
# 外廓测量改为最近点距离
i0 = t.index('    # D040 R2 外廓 / 台阶 / 后端实测')
i1 = t.index('    zf = z_surface("FWD_deck_fwd_02"', i0)
newblock = '''    # D040 R2 外廓 / 台阶 / 后端实测（保角顶点最近点距离）
    outer_dev = []
    decks = [bpy.data.objects[n] for n in ("FWD_deck_fwd_01", "FWD_deck_fwd_02",
                                           "FWD_deck_aft_01", "FWD_deck_aft_02")
             if n in bpy.data.objects]
    pts = []
    for o in decks:
        oe = o.evaluated_get(dg)
        me = oe.to_mesh()
        for v in me.vertices:
            pts.append((v.co.y, v.co.x))
        oe.to_mesh_clear()
    for (yp, xp) in S7["plan_outer_yx"]:
        d = min(math.hypot(y - yp, x - xp) for (y, x) in pts) if pts else None
        outer_dev.append([yp, xp, None if d is None else round(d, 4)])
'''
t = t[:i0] + newblock + t[i1:]
open(MOD, 'w', encoding='utf-8').write(t)
print('PATCHED')