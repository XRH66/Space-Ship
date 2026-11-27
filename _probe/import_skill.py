import sys, os, json
SK = r'C:\Users\13179\.dsh\skills\blender-reference-modeling\scripts'
if SK not in sys.path:
    sys.path.insert(0, SK)
import numpy as np
out = {}
try:
    import parts; out["parts"] = "ok"
except Exception as e:
    out["parts"] = "FAIL " + repr(e)
try:
    import facets; out["facets"] = "ok"
except Exception as e:
    out["facets"] = "FAIL " + repr(e)
try:
    import arrange; out["arrange"] = "ok"
except Exception as e:
    out["arrange"] = "FAIL " + repr(e)
try:
    import support; out["support"] = "ok"
except Exception as e:
    out["support"] = "FAIL " + repr(e)
try:
    import bodies; out["bodies"] = "ok"
except Exception as e:
    out["bodies"] = "FAIL " + repr(e)
try:
    import instancing; out["instancing"] = "ok"
except Exception as e:
    out["instancing"] = "FAIL " + repr(e)
try:
    import polys_bpy; out["polys_bpy"] = "ok"
except Exception as e:
    out["polys_bpy"] = "FAIL " + repr(e)
print("DSH_RESULT " + json.dumps(out))