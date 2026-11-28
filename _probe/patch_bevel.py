import os
MOD = r'X:\General-Project\Space-Ship\modules\mod_B1_fwd_wedge.py'
t = open(MOD, encoding='utf-8').read()
old = '''    b = ob.modifiers.new("BEVEL", "BEVEL")
    b.width = hard_w
    b.segments = 2
    b.limit_method = "WEIGHT"
    b.use_clamp_overlap = True
    wn = ob.modifiers.new("WN", "WEIGHTED_NORMAL")
    wn.keep_sharp = True
    return ob'''
new = '''    b = ob.modifiers.new("BEVEL", "BEVEL")
    b.width = hard_w
    b.segments = 2
    b.limit_method = "WEIGHT"
    b.use_clamp_overlap = True
    wn = ob.modifiers.new("WN", "WEIGHTED_NORMAL")
    wn.keep_sharp = True
    # 立即应用倒角并清退化，避免求值网格残留零面积面
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.modifier_apply(modifier=b.name)
    ob.select_set(False)
    _clean(ob, 1e-3, 5e-4)
    return ob'''
assert old in t
t = t.replace(old, new)
open(MOD, 'w', encoding='utf-8').write(t)
print('BEVEL APPLY PATCHED')