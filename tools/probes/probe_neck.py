import bpy, sys, json, math, importlib.util
from mathutils import Vector
ROOT="X:/General-Project/Space-Ship"
sys.path.insert(0, ROOT)
bpy.ops.wm.open_mainfile(filepath=ROOT+"/build/samples/mid08_v13c.blend")
spec_=importlib.util.spec_from_file_location("modm", ROOT+"/modules/mod_B0_mid08.py")
m=importlib.util.module_from_spec(spec_); spec_.loader.exec_module(m)
S=m.SEC; spec=m.spec
R={}
R["outer"]=[tuple(round(c,4) for c in p) for p in S.outer]
R["ZT,ZB,ZS,ZBAND,XO,D"]=[m.ZT,m.ZB,m.ZS,m.ZBAND,m.XO,m.D]
R["Y_REAR,Y_NECK0,Y_CAP0,Y_CAP1"]=[m.Y_REAR,m.Y_NECK0,m.Y_CAP0,m.Y_CAP1]
P=S.path_of(['slope_up','face','slope_lo'])
R["P"]=[tuple(round(c,4) for c in p) for p in P]
R["lipz"]={"lip_up z range":[S.outer[1][1],S.outer[2][1]],"lip_lo":[S.outer[5][1],S.outer[6][1]]}
for f in ("lip_up","slope_up","slope_lo","lip_lo"):
    R["tan_"+f]=S.tangent(f)
for d in (0.44,0.5,0.6,0.66):
    R["off_%.2f"%d]=[tuple(round(c,4) for c in p) for p in m.offset_path(P,d)]
    R["SECoff_%.2f"%d]=[tuple(round(c,4) for c in p) for p in S.offset(d)]
R["shell_inner_0.12"]=[tuple(round(c,4) for c in p) for p in S.offset(0.12)]
R["frame_inner_0.17"]=[tuple(round(c,4) for c in p) for p in S.offset(0.1715)]
R["frame_out_0.42"]=[tuple(round(c,4) for c in p) for p in S.offset(0.1715+0.25)]
# objects near neck
ob_info={}
dg=bpy.context.evaluated_depsgraph_get()
for ob in bpy.data.objects:
    if ob.type!='MESH': continue
    me=ob.evaluated_get(dg).to_mesh()
    vs=[ob.matrix_world@v.co for v in me.vertices]
    ob.evaluated_get(dg).to_mesh_clear()
    if not vs: continue
    ys=[v.y for v in vs]
    if max(ys)<m.Y_REAR-0.4 or min(ys)>m.Y_CAP0+0.3: continue
    near=[v for v in vs if v.y>m.Y_REAR-0.2]
    if not near: continue
    ob_info[ob.name]=dict(y=[round(min(ys),4),round(max(ys),4)],
        x_near=[round(min(v.x for v in near),4),round(max(v.x for v in near),4)],
        z_near=[round(min(v.z for v in near),4),round(max(v.z for v in near),4)], nv=len(vs), hide=ob.hide_render)
R["objs"]=ob_info
# silhouette outline in neck region
R["outline_px"]=spec.MID08["outline_px"]
R["outline_yz_near"]=[(round(spec.y_of(spec.t_of_px(px)),3),round(spec.z_of_px(py),3),px,py) for px,py in spec.MID08["outline_px"] if 600<=px<=670]
R["MPX"]=spec.M_PER_PX
print("DSH_RESULT "+json.dumps(R))
