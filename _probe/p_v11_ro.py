
import bpy, json, sys
print("MATS " + json.dumps(sorted(m.name for m in bpy.data.materials)))
obs = [o for o in bpy.data.objects if o.type=="MESH"]
print("OBJS " + json.dumps([[o.name, len(o.data.vertices)] for o in obs]))
import spec
print("SPEC " + json.dumps({"z_top": spec.MID08["z_top"], "z_bot": spec.MID08["z_bot"],
  "shell": spec.MID08["shell_profile_px"], "d560": spec.mid08_depth(560.0),
  "fz": [round(spec.front_z(p[1]),4) for p in spec.MID08["shell_profile_px"]],
  "fr": [round(spec.front_frac(p[0]),4) for p in spec.MID08["shell_profile_px"]],
  "depth418": spec.mid08_depth(418.0)}))
