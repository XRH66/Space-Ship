import bpy, bmesh, sys, os, importlib.util, json
ROOT = r"X:\General-Project\Space-Ship"
sys.path.insert(0, ROOT)
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
for c in list(bpy.data.collections):
    bpy.data.collections.remove(c)
coll = bpy.data.collections.new("T")
bpy.context.scene.collection.children.link(coll)
import spec
from modules import ship_kit as kit
GU, BK, LG = kit.GU, kit.BK, kit.LG
sm = importlib.util.spec_from_file_location("m", os.path.join(ROOT, "modules", "mod_B1_eng_housing.py"))
mod = importlib.util.module_from_spec(sm)
sm.loader.exec_module(mod)

def mk_plate(name, bevel):
    plate = kit.extrude_y(name, coll, mod._oct(mod.FD["x0"], mod.FD["x1"], mod.FD["z0"], mod.FD["z1"], mod.FD["ch"]),
                          mod.FD["y0"], mod.FD["y1"], GU, bevel=0.0, seal=True)
    sb = kit.SB()
    for p in mod.PORTS:
        kit.prism_y(sb, mod._oct(p["x0"], p["x1"], p["z0"], p["z1"], p["ch"]),
                    mod.FD["y0"] - 0.10, mod.FD["y1"] + 0.10, GU)
    cut = kit.finish("_c", sb, coll, bevel=0.0, seal=False)
    kit.cut(plate, cut)
    if bevel:
        kit.add_bevel(plate, bevel, segments=2, angle_deg=40.0)
    return plate

def mk_detail(name, bevel):
    sb = kit.SB()
    for p in mod.PORTS:
        lip_o = mod._oct(p["x0"] - 0.060, p["x1"] + 0.060, p["z0"] - 0.060, p["z1"] + 0.060, p["ch"] + 0.020)
        lip_i = mod._oct(p["x0"] + 0.003, p["x1"] - 0.003, p["z0"] + 0.003, p["z1"] - 0.003, p["ch"] - 0.003)
        mod._ring_poly_y(sb, lip_o, lip_i, 13.030, 13.100, LG)
        sl_o = mod._oct(p["x0"] - 0.004, p["x1"] + 0.004, p["z0"] - 0.004, p["z1"] + 0.004, p["ch"] + 0.004)
        sl_i = mod._oct(p["x0"] + 0.042, p["x1"] - 0.042, p["z0"] + 0.042, p["z1"] - 0.042, p["ch"] - 0.042)
        mod._ring_poly_y(sb, sl_o, sl_i, 13.080, 13.560, BK)
        kit.prism_y(sb, mod._oct(p["x0"] + 0.010, p["x1"] - 0.010, p["z0"] + 0.010, p["z1"] - 0.010, p["ch"] - 0.010), 13.530, 13.600, BK)
        for i in range(3):
            zc = p["z0"] + (i + 1) * (p["z1"] - p["z0"]) / 4.0
            pts = [(13.100, zc + 0.160), (13.520, zc - 0.140), (13.520, zc - 0.195), (13.100, zc + 0.105)]
            kit.prism_x(sb, pts, p["x0"] - 0.030, p["x1"] + 0.030, GU)
    ob = kit.finish(name, sb, coll, bevel=0.0, seal=True)
    if bevel:
        kit.add_bevel(ob, bevel, segments=2, angle_deg=40.0)
    return ob

def count(ob):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    obe = ob.evaluated_get(dg)
    me = obe.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    ds = [f for f in bm.faces if f.calc_area() < 1e-6]
    ex = []
    for f in ds[:5]:
        c = f.calc_center_median()
        ex.append([round(c.x,3), round(c.y,3), round(c.z,3)])
    bm.free(); obe.to_mesh_clear()
    return len(ds), ex

res = {}
p0 = mk_plate("plate_nb", 0.0)
res["plate_nb"] = count(p0)
p1 = mk_plate("plate_b", 0.018)
res["plate_b"] = count(p1)
d0 = mk_detail("detail_nb", 0.0)
res["detail_nb"] = count(d0)
d1 = mk_detail("detail_b", 0.018)
res["detail_b"] = count(d1)
print("DSH_DUCT " + json.dumps(res, ensure_ascii=False))
