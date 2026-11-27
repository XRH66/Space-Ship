"""遮挡检查：从多个外部视点向百叶窗中心发射射线，看第一命中是不是百叶窗自己。"""
import bpy, os, math, json
from mathutils import Vector

fp = r"X:\General-Project\Space-Ship\modules\mod_mid_plate.py"
exec(open(fp, encoding="utf-8").read())

deps = bpy.context.evaluated_depsgraph_get()
scene = bpy.context.scene

TARGETS = {"louver_1": (8.25, 1.40), "louver_2": (16.90, 4.15)}

# 8 个外部方向（板面朝 +X）
DIRS = []
for az in (0, 25, 45, 70, 90, -25, -45, -70):
    for el in (0, 20, -20):
        a = math.radians(az); e = math.radians(el)
        DIRS.append(Vector((math.cos(e)*math.cos(a), math.cos(e)*math.sin(a), math.sin(e))))

report = {}
for name, (uu, vv) in TARGETS.items():
    c = hull(Y0 + uu, Z0 + vv) + np.array([TH + 0.01, 0, 0])
    cv = Vector((float(c[0]), float(c[1]), float(c[2])))
    blocked = 0
    hits = {}
    for d in DIRS:
        d = d.normalized()
        origin = cv + d * 4.0
        res = scene.ray_cast(deps, origin, -d, distance=8.0)
        ok, loc, nrm, idx, obj, mat = res
        oname = obj.name if ok else "MISS"
        hits[oname] = hits.get(oname, 0) + 1
        if not ok or not oname.startswith("MID_louver"):
            blocked += 1
    report[name] = {"total_dirs": len(DIRS), "blocked": blocked, "first_hits": hits}

print("DSH_RESULT " + json.dumps(report, ensure_ascii=False))