# -*- coding: utf-8 -*-
"""tools/closeups_portflip.py —— F2 左舷翻正核对特写（8 机位：4 左舷 + 4 右舷对照）。

用法（补丁副本）：
  blender.exe -b --factory-startup build/samples/ship_v11_epoch3_final_portfix.blend \
    --python tools/closeups_portflip.py -- --only=port --samples=64

正交相机固定第 20 帧；不保存 .blend；不改场景灯光/世界/色彩管理；渲染受 build/render.lock 互斥。
"""
import bpy
import json
import math
import os
import sys
import time
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import build_ship

# 机位按第 20 帧实际世界包围盒校正（原单估算 Z1 4.5/2.0、Z2 -12.8、Z3 16.8、Z4 -4.2）
SHOTS = {
    'z1': {'y': 4.0, 'z': 0.5, 'ortho': 14.0},
    'z2': {'y': -14.0, 'z': 1.0, 'ortho': 14.0},
    'z3': {'y': 16.5, 'z': 1.6, 'ortho': 16.0},
    'z4': {'y': -4.8, 'z': -1.2, 'ortho': 14.0},
}


def parse_args():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    opt = {'only': 'all', 'samples': 64, 'outdir': os.path.join(ROOT, 'renders', 'sample')}
    for a in argv:
        if a.startswith('--only='):
            opt['only'] = a.split('=', 1)[1]
        elif a.startswith('--samples='):
            opt['samples'] = int(a.split('=', 1)[1])
        elif a.startswith('--outdir='):
            opt['outdir'] = a.split('=', 1)[1]
    return opt


def setup_cycles(scene, samples):
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'OPTIX'
    p.get_devices()
    for d in p.devices:
        d.use = (d.type == 'OPTIX')
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'GPU'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPTIX'
    try:
        scene.cycles.denoising_use_gpu = True
    except Exception:
        pass
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = 1.0
    scene.render.pixel_aspect_y = 1.0
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'


def main():
    opt = parse_args()
    scene = bpy.context.scene
    frame = 20
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    setup_cycles(scene, opt['samples'])
    opt['outdir'] = os.path.abspath(opt['outdir'])
    os.makedirs(opt['outdir'], exist_ok=True)
    prev_cam = scene.camera
    cd = bpy.data.cameras.new('CAM_PORTFLIP_TMP')
    cd.type = 'ORTHO'
    cd.sensor_fit = 'HORIZONTAL'
    cam = bpy.data.objects.new('CAM_PORTFLIP_TMP', cd)
    scene.collection.objects.link(cam)
    scene.camera = cam
    lock = build_ship.acquire_render_lock()
    paths = {}
    try:
        sides = [('port', -40.0), ('stbd', 40.0)]
        for side, x in sides:
            if opt['only'] not in ('all', side) and not opt['only'].startswith(side + '_'):
                continue
            for tag, cfg in SHOTS.items():
                if opt['only'] not in ('all', side, side + '_' + tag):
                    continue
                loc = Vector((x, cfg['y'], cfg['z']))
                tgt = Vector((0.0, cfg['y'], cfg['z']))
                cam.location = loc
                cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()
                cd.ortho_scale = cfg['ortho']
                out = os.path.abspath(os.path.join(opt['outdir'], 'portflip_%s_%s.png' % (side, tag)))
                scene.render.filepath = out
                t0 = time.time()
                bpy.ops.render.render(write_still=True)
                paths[side + '_' + tag] = {'path': out, 'elapsed_s': round(time.time() - t0, 1)}
    finally:
        build_ship.release_render_lock(lock)
        scene.camera = prev_cam
        bpy.data.objects.remove(cam, do_unlink=True)
        bpy.data.cameras.remove(cd)
    print('DSH_RESULT ' + json.dumps({'ok': True, 'frame': frame, 'samples': opt['samples'],
                                      'pixel_aspect': [scene.render.pixel_aspect_x, scene.render.pixel_aspect_y],
                                      'renders': paths}, ensure_ascii=False))


if __name__ == '__main__':
    main()
