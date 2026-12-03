import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:]; mode, out = a[0], a[1]
sc = bpy.context.scene
def cube(name, loc, s=0.5):
    m = bpy.data.meshes.new(name); h = s
    v = [(-h,-h,-h),(h,-h,-h),(h,h,-h),(-h,h,-h),(-h,-h,h),(h,-h,h),(h,h,h),(-h,h,h)]
    m.from_pydata(v, [], [(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    o = bpy.data.objects.new(name, m); o.location = loc; return o
kit = bpy.data.collections.new('KIT')
if mode == 'pick':      # each point picks a different child: DOU at p0, GONG at p1 -> two sets, one part each
    kit.objects.link(cube('DOU', (0, 0, 0))); kit.objects.link(cube('GONG', (0, 0, 0)))
    count, off = 2, (0.75, 0.3, 0.2)
else:                   # 'three': 3 sets of DOU+GONG, spacing makes neighbours clash
    kit.objects.link(cube('DOU', (0, 0, 0))); kit.objects.link(cube('GONG', (0.4, 0.4, 0.3)))
    count, off = 3, (0.75, 0, 0)
me = bpy.data.meshes.new('C'); car = bpy.data.objects.new('CARRIER', me); sc.collection.objects.link(car)
ng = bpy.data.node_groups.new('G', 'GeometryNodeTree')
ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
N = ng.nodes; L = ng.links
line = N.new('GeometryNodeMeshLine'); line.inputs['Count'].default_value = count
line.inputs['Offset'].default_value = off
m2p = N.new('GeometryNodeMeshToPoints')
ci = N.new('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value = kit
iop = N.new('GeometryNodeInstanceOnPoints'); o = N.new('NodeGroupOutput')
L.new(line.outputs[0], m2p.inputs[0]); L.new(m2p.outputs[0], iop.inputs['Points'])
L.new(ci.outputs[0], iop.inputs['Instance'])
if mode == 'pick':
    ci.inputs['Separate Children'].default_value = True
    ci.inputs['Reset Children'].default_value = True
    iop.inputs['Pick Instance'].default_value = True
    idx = N.new('GeometryNodeInputIndex'); L.new(idx.outputs[0], iop.inputs['Instance Index'])
L.new(iop.outputs[0], o.inputs[0])
md = car.modifiers.new('GN', 'NODES'); md.node_group = ng
bpy.ops.wm.save_as_mainfile(filepath=out); print('SCENE_OK', mode)
