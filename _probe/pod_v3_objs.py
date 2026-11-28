# -*- coding: utf-8 -*-
import bpy, bmesh, sys, os, json, importlib.util
ROOT = r"X:\General-Project\Space-Ship"
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
MOD = os.path.join(ROOT, "modules", "mod_B5_pod_duc.py")
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
for c in list(bpy.data.collections):
    bpy.data.collections.remove(c)
scene = bpy.context.scene
coll = bpy.data.collections.new("COL_probe")
scene.collection.children.link(coll)
import spec
ctx = {"spec": spec, "collection": coll, "side": "R", "batch": "B1"}
sp = importlib.util.spec_from_file_location("mod_probe", MOD)
mod = importlib.util.module_from_spec(sp)
sys.modules["mod_probe"] = mod
sp.loader.exec_module(mod)
for fn in ("build_front", "build_shell", "build_lid", "build_skirt", "build_details", "build_duc", "build_waist", "build_mounts", "build_bolts"):
    ob = getattr(mod, fn)(coll)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    obe = ob.evaluated_get(dg)
    me = obe.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me)
    nm = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    dg2 = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
    tris = sum(max(len(f.verts) - 2, 0) for f in bm.faces)
    pts = [obe.matrix_world @ v.co for v in me.vertices]
    lo = [round(min(p[i] for p in pts), 4) for i in range(3)]
    hi = [round(max(p[i] for p in pts), 4) for i in range(3)]
    print("OBJ %-24s tris=%5d nm=%4d dg=%3d bbox=%s..%s" % (ob.name, tris, nm, dg2, lo, hi))
    if nm or dg2:
        # count shells and report edge lengths of nonmanifold
        bad = [e for e in bm.edges if len(e.link_faces) != 2]
        if bad:
            zs = [round(v.co.z, 3) for e in bad for v in e.verts]
            ys = [round(v.co.y, 3) for e in bad for v in e.verts]
            xs = [round(v.co.x, 3) for e in bad for v in e.verts]
            print("   bad edges first: x %s y %s z %s" % (sorted(set(xs))[:6], sorted(set(ys))[:6], sorted(set(zs))[:6]))
    if ob.name == "POD_a1a_lid_01":
        mn = min(pts, key=lambda p: p.x)
        mx = max(pts, key=lambda p: p.x)
        print("   lid min_x vert", tuple(round(c,4) for c in mn), " max_x vert", tuple(round(c,4) for c in mx))
        mz = min(pts, key=lambda p: p.z)
        print("   lid min_z vert", tuple(round(c,4) for c in mz))
    bm.free(); obe.to_mesh_clear()