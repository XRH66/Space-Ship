"""P02 / doc03 #2: 无头 Cycles 默认 compute_device_type。"""
import json, bpy
sc = bpy.context.scene
addon = bpy.context.preferences.addons.get("cycles")
cp = addon.preferences if addon else None
res = {
    "background": bpy.app.background,
    "scene_render_engine_default": sc.render.engine,
    "addon_present": bool(addon),
    "compute_device_type": getattr(cp, "compute_device_type", "addon_missing"),
    "device_count_before_get_devices": len(getattr(cp, "devices", []) or []),
}
if cp is not None:
    try:
        cp.get_devices()
        res["device_count_after_get_devices"] = len(cp.devices)
        res["devices"] = [(d.name, d.type, bool(d.use)) for d in cp.devices][:8]
    except Exception as e:
        res["get_devices_error"] = type(e).__name__ + ": " + str(e)
sc.render.engine = "CYCLES"
res["cycles_scene_device_after_switch"] = sc.cycles.device
res["cycles_denoiser"] = getattr(sc.cycles, "denoiser", None)
res["cycles_use_denoising"] = getattr(sc.cycles, "use_denoising", None)
print("PROBE_JSON " + json.dumps({"id": "P02", "result": res}, ensure_ascii=False))
