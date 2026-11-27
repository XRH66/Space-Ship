import bpy, os
bpy.ops.wm.open_mainfile(filepath=os.path.join(r'X:\General-Project\Space-Ship','build/samples/mid08_v13.blend'))
o = bpy.data.objects['MID_backplate_01']
vs=[v.co for v in o.data.vertices]
print('PLATE x %.3f..%.3f y %.2f..%.2f z %.2f..%.2f' % (min(v[0] for v in vs), max(v[0] for v in vs), min(v[1] for v in vs), max(v[1] for v in vs), min(v[2] for v in vs), max(v[2] for v in vs)))
