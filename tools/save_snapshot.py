# 轮转三槽保存：存到最旧的那个槽，避免坏状态覆盖好状态
import bpy, os, json

SLOT_DIR = r'X:\General-Project\Space-Ship\build\autosave'

def pick_slot():
    os.makedirs(SLOT_DIR, exist_ok=True)
    slots = [os.path.join(SLOT_DIR, 'ship_autosave_%s.blend' % s) for s in ('A', 'B', 'C')]
    target = min(slots, key=lambda p: os.path.getmtime(p) if os.path.exists(p) else 0)
    return target

def save_roundtrip():
    t = pick_slot()
    bpy.ops.wm.save_as_mainfile(filepath=t)
    sz = os.path.getsize(t)
    return {'slot': t, 'bytes': sz, 'objects': len(bpy.data.objects),
            'meshes': len(bpy.data.meshes), 'materials': len(bpy.data.materials)}

if __name__ == '__main__':
    print('DSH_RESULT ' + json.dumps(save_roundtrip()))