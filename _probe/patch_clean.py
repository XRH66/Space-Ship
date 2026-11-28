import os
MOD = r'X:\General-Project\Space-Ship\modules\mod_B1_fwd_wedge.py'
t = open(MOD, encoding='utf-8').read()
t = t.replace('''    bpy.ops.object.modifier_apply(modifier=b.name)
    ob.select_set(False)
    _clean(ob, 1e-3, 5e-4)
    return ob''', '''    bpy.ops.object.modifier_apply(modifier=b.name)
    ob.select_set(False)
    _clean(ob, 2e-4, 1e-5)
    return ob''')
open(MOD, 'w', encoding='utf-8').write(t)
print('CLEAN TIGHTENED')