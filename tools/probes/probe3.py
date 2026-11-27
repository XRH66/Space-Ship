import bpy, json
bpy.ops.wm.open_mainfile(filepath=r"X:/General-Project/Space-Ship/build/samples/mid08_v13c.blend")
r={}
for n in ['MID_endframe_rear_01','MID_armor_band_02']:
    o=bpy.data.objects[n]; mw=o.matrix_world
    r[n]=sorted({(round((mw@v.co).x,3),round((mw@v.co).z,3)) for v in o.data.vertices if abs((mw@v.co).y-7.472)<0.003})
o=bpy.data.objects['MID_frame_int_01'];mw=o.matrix_world
fs=[]
for p in o.data.polygons:
    c=mw@p.center
    if c.y>7.4: fs.append(([round(x,3) for x in c],[round(x,2) for x in (mw.to_3x3()@p.normal)],round(p.area,4)))
r['fi_rear_faces']=fs
# who creates? custom props / collections
r['colls']={n:[c.name for c in bpy.data.objects[n].users_collection] for n in ['MID_frame_int_01','MID_endframe_rear_01']}
print('DSH_RESULT '+json.dumps(r))
