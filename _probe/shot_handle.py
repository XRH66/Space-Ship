import bpy, os, math, json
fp = r"X:\General-Project\Space-Ship\modules\mod_mid_plate.py"
exec(open(fp, encoding="utf-8").read())
import sys
# 把手实际位置：u=5.05 v=5.28 -> Y=-6.68 Z=2.53
target = hull(Y0 + 5.05, Z0 + 5.28)
cam.location = (target[0] + 2.6, target[1] - 2.2, target[2] + 0.9)
look_at(cam, (target[0], target[1], target[2]))
cd.lens = 90
sc.render.resolution_x = 1200
sc.render.resolution_y = 900
sc.cycles.samples = 110
p = os.path.join(OUT, "handle_closeup.png")
sc.render.filepath = p
bpy.ops.render.render(write_still=True)
print("DSH_RESULT " + json.dumps({"shot": p, "target": [round(float(x),2) for x in target]}))