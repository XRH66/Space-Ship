import bpy, sys
out = sys.argv[sys.argv.index('--') + 1]
sc = bpy.context.scene
def cube(name, loc, s=0.5):
    m = bpy.data.meshes.new(name); h = s
    v = [(-h,-h,-h),(h,-h,-h),(h,h,-h),(-h,h,-h),(-h,-h,h),(h,-h,h),(h,h,h),(-h,h,h)]
    m.from_pydata(v, [], [(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    o = bpy.data.objects.new(name, m); o.location = loc; return o
kit = bpy.data.collections.new('KIT')
kit.objects.link(cube('DOU', (0, 0, 0)))
kit.objects.link(cube('GONG', (0.4, 0.4, 0.3)))     # designed: DOU x GONG overlap inside one set
def inst(name, x):
    e = bpy.data.objects.new(name, None); e.instance_type = 'COLLECTION'; e.instance_collection = kit
    e.location = (x, 0, 0); sc.collection.objects.link(e)
inst('SET1', 0.0); inst('SET2', 0.75)               # SET2 shifted: SET1.GONG x SET2.DOU / GONG real clash
bpy.ops.wm.save_as_mainfile(filepath=out); print('SCENE_OK')
