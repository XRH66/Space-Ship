"""P04 / doc03 #4#5#6: 三条只能靠第三方插件与 Windows 桌面会话复现的条目。
本脚本不试图复现，只给出「无头测不了」的可核证据。"""
import json, bpy, addon_utils
sc = bpy.context.scene
areas = []
try:
    areas = [a.type for a in bpy.context.window.screen.areas]
except Exception as e:
    areas = ["<%s: %s>" % (type(e).__name__, e)]
mods = sorted(m.__name__ for m in addon_utils.modules())
res = {
    "background": bpy.app.background,
    "window_manager_window_count": len(bpy.context.window_manager.windows),
    "screen_area_types": areas,
    "available_addon_modules": len(mods),
    "bridge_addon_candidates": [m for m in mods if any(k in m.lower() for k in ("bridge", "mcp", "dsh", "render_raw", "renderraw"))],
    "render_raw_in_available": [m for m in mods if "raw" in m.lower()],
    "can_open_tcp_bridge": not bpy.app.background,
}
print("PROBE_JSON " + json.dumps({"id": "P04", "result": res}, ensure_ascii=False))
