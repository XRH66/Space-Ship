import bpy, sys
print('BLENDER_VERSION=' + bpy.app.version_string)
try:
    p = bpy.context.preferences.addons['cycles'].preferences
    p.get_devices()
    print('COMPUTE_TYPE=' + str(p.compute_device_type))
    for d in p.devices:
        print('DEVICE=%s|%s' % (d.name, d.type))
except Exception as e:
    print('CYCLES_ERR=' + repr(e))
print('PY=' + sys.version.split()[0])