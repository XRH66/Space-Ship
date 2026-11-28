import os
MOD = r'X:\General-Project\Space-Ship\modules\mod_B1_fwd_wedge.py'
t = open(MOD, encoding='utf-8').read()
i0 = t.index('    # D040 R2 外廓 / 台阶 / 后端实测')
i1 = t.index('    zf = z_surface("FWD_deck_fwd_02"', i0)
new = '''    # D040 R2 外廓 / 台阶 / 后端实测（Y 截面取甲板最大 X）
    outer_dev = []
    decks = [bpy.data.objects[n] for n in ("FWD_deck_fwd_01", "FWD_deck_fwd_02",
                                           "FWD_deck_aft_01", "FWD_deck_aft_02")
             if n in bpy.data.objects]
    for (yp, xp) in S7["plan_outer_yx"]:
        best = None
        for o in decks:
            oe = o.evaluated_get(dg)
            me = oe.to_mesh()
            bm = bmesh.new()
            bm.from_mesh(me)
            bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces),
                                   dist=1e-6, plane_co=(0.0, yp, 0.0), plane_no=(0.0, 1.0, 0.0))
            for v in bm.verts:
                if abs(v.co.y - yp) < 1e-5:
                    if best is None or v.co.x > best:
                        best = v.co.x
            bm.free()
            oe.to_mesh_clear()
        outer_dev.append([yp, xp, None if best is None else round(best - xp, 4)])
'''
t = t[:i0] + new + t[i1:]
open(MOD, 'w', encoding='utf-8').write(t)
print('REPORT PATCHED')