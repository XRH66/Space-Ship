"""P26 / D048 附加核对: 视口降载配方的四个属性名在 4.5.12 上是否存在。"""
import json, bpy
sc = bpy.context.scene
res = {}
def probe(name, fn):
    try:
        res[name] = fn()
    except Exception as e:
        res[name] = "<%s: %s>" % (type(e).__name__, e)
probe("cycles_preview_pixel_size", lambda: sc.cycles.preview_pixel_size)
probe("cycles_use_preview_denoising", lambda: sc.cycles.use_preview_denoising)
probe("cycles_preview_denoiser", lambda: sc.cycles.preview_denoiser)
probe("render_use_compositing", lambda: sc.render.use_compositing)
probe("render_use_sequencer", lambda: sc.render.use_sequencer)
probe("render_compositor_device", lambda: sc.render.compositor_device)
probe("system_gl_texture_limit", lambda: bpy.context.preferences.system.gl_texture_limit)
probe("gl_texture_limit_enum", lambda: [i.identifier for i in bpy.context.preferences.system.bl_rna.properties["gl_texture_limit"].enum_items])
probe("viewport_use_scene_lights_render", lambda: sc.display.shading.use_scene_lights_render)
print("PROBE_JSON " + json.dumps({"id": "P26", "result": res}, ensure_ascii=False))
