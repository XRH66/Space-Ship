"""P15 / doc03 #17: Noise 的 scale 语义与「大模型单层高频噪波」的量化。"""
import json, bpy
from mathutils import Vector, noise
m = bpy.data.materials.new("M_noise")
m.use_nodes = True
nt = m.node_tree
n = nt.nodes.new("ShaderNodeTexNoise")
res = {"noise_inputs": [i.name for i in n.inputs],
       "scale_default": n.inputs["Scale"].default_value,
       "detail_default": n.inputs["Detail"].default_value,
       "roughness_default": n.inputs["Roughness"].default_value}

def crossings(scale, span=46.0, samples=20000):
    prev = None
    cnt = 0
    for i in range(samples):
        x = span * i / (samples - 1)
        v = noise.noise(Vector((x * scale, 0.0, 0.0)))
        s = 1 if v >= 0 else -1
        if prev is not None and s != prev:
            cnt += 1
        prev = s
    return cnt

for sc in (0.75, 1.5, 10.0, 20.0, 32.0):
    c = crossings(sc)
    res["crossings_scale_%s_over_46m" % sc] = {"zero_crossings": c,
                                               "mean_feature_len_m": round(46.0 / max(c, 1), 3)}
print("PROBE_JSON " + json.dumps({"id": "P15", "result": res}, ensure_ascii=False))
