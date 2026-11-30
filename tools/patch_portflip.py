# -*- coding: utf-8 -*-
"""tools/patch_portflip.py —— 给终版副本打左舷文字翻正补丁（F2 / D052）。

用法：
  blender.exe -b --factory-startup build/epochs/ship_v11_epoch3_final.blend \
    --python tools/patch_portflip.py -- --out build/samples/ship_v11_epoch3_final_portfix.blend

只读封版、只写副本；不调用任何 build_*_mat / apply_ship_materials（避免 nodes.clear() 抹掉
老大在 GUI 里手调的参数）；只做两件增量：材质末尾接 port 图 + MID_number_01 烘成旋转拷贝。
"""
import hashlib
import json
import os
import sys
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from modules import mat_ship_core
from tools.asset_paths import guard_output
from tools.portflip_lib import bake_port_readable

EXPECTED = {
    'MID08_M_Orange.001': 3,
    'MID08_M_LabelGrey.001': 1,
    'MID08_M_Gunmetal.001': 2,
    'MID08_M_White.001': 2,
    'M_Orange_POD_A1A': 2,
    'M_Orange_FwdTop': 1,
    'M_Cargo_Container': 1,
    'M_Orange_EngUpper': 1,
    'M_Dark_Armor_EngSide': 1,
    'M_Gunmetal_ENG_A1A': 2,
}
OFFLINE = ['mid08_tech_decal.png', 'mid08_damage_col.png', 'mid08_damage_data.png',
           'side_fwd_pod_decal.png', 'side_cargo_decal.png', 'side_eng_decal.png']


def parse_args():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    out = None
    for i, a in enumerate(argv):
        if a == '--out' and i + 1 < len(argv):
            out = argv[i + 1]
        elif a.startswith('--out='):
            out = a.split('=', 1)[1]
    if not out:
        raise SystemExit('缺少 --out <副本路径>')
    return out


def md5_bytes(b):
    return hashlib.md5(b).hexdigest()


def eval_hash(ob, dg):
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    try:
        co = np.array([v.co[:] for v in me.vertices], dtype=np.float64)
        return md5_bytes(np.round(co, 5).tobytes()), len(me.vertices), len(me.polygons)
    finally:
        ev.to_mesh_clear()


def material_counts():
    out = {}
    for m in bpy.data.materials:
        if m.use_nodes and m.node_tree:
            out[m.name] = [len(m.node_tree.nodes), len(m.node_tree.links)]
    return out


def baseline(dg):
    mats = material_counts()
    hashes = {}
    mods = {}
    for ob in bpy.data.objects:
        mods[ob.name] = [m.type for m in ob.modifiers]
        if ob.type == 'MESH':
            hashes[ob.name] = eval_hash(ob, dg)
    return {'materials': mats, 'hashes': hashes, 'modifiers': mods}


def main():
    t0 = time.time()
    out_rel = parse_args()
    out_abs = guard_output(out_rel)
    prev_undo = bpy.context.preferences.edit.use_global_undo
    bpy.context.preferences.edit.use_global_undo = False
    try:
        # ---------- 0. 预检
        pre = {'ok': True, 'errors': []}
        if bpy.data.objects.get('MIRROR_ORIGIN_X0') is None:
            pre['errors'].append('missing_MIRROR_ORIGIN_X0')
        imgs = {i.name: i for i in bpy.data.images}
        for name in OFFLINE:
            disk = os.path.join(ROOT, 'build', 'textures', name)
            if not os.path.isfile(disk):
                pre['errors'].append('missing_disk:' + name)
                continue
            img = imgs.get(name)
            if img is None or img.packed_file is None:
                pre['errors'].append('not_packed:' + name)
                continue
            disk_md5 = md5_bytes(open(disk, 'rb').read())
            pack_md5 = md5_bytes(bytes(img.packed_file.data))
            if disk_md5 != pack_md5:
                pre['errors'].append('packed_md5_mismatch:' + name)
            pre[name] = {'disk_md5': disk_md5, 'packed_md5': pack_md5, 'size': list(img.size)}
        for fname in mat_ship_core.PORT_TEXT_IMAGES.values():
            p = os.path.join(ROOT, 'build', 'textures', fname)
            if not os.path.isfile(p):
                pre['errors'].append('missing_port:' + fname)
        if pre['errors']:
            print('DSH_RESULT ' + json.dumps({'ok': False, 'stage': 'preflight', 'pre': pre}, ensure_ascii=False))
            return 1

        # ---------- 1. 基线
        dg = bpy.context.evaluated_depsgraph_get()
        base = baseline(dg)

        # ---------- 2. port 图挂接
        flip = mat_ship_core.apply_port_text_flip()
        if flip['materials'] != 10 or flip['nodes'] != 16:
            print('DSH_RESULT ' + json.dumps({'ok': False, 'stage': 'apply_port_text_flip', 'got': flip, 'expected_materials': 10, 'expected_nodes': 16}, ensure_ascii=False))
            return 2
        if flip['per_material'] != EXPECTED:
            print('DSH_RESULT ' + json.dumps({'ok': False, 'stage': 'per_material', 'got': flip['per_material'], 'expected': EXPECTED}, ensure_ascii=False))
            return 3

        # ---------- 3. 08 几何
        mid = bpy.data.objects.get('MID_number_01')
        if mid is None:
            print('DSH_RESULT ' + json.dumps({'ok': False, 'stage': 'missing_MID_number_01'}, ensure_ascii=False))
            return 4
        mid_info = bake_port_readable(mid)

        # ---------- 4. 自检
        dg = bpy.context.evaluated_depsgraph_get()
        after = baseline(dg)
        errors = []
        for name, val in base['materials'].items():
            if name in EXPECTED:
                continue
            if after['materials'].get(name) != val:
                errors.append('unrelated_material_changed:' + name)
        changed_mats = {k for k, v in after['materials'].items() if base['materials'].get(k) != v}
        if changed_mats != set(EXPECTED):
            errors.append('changed_materials_mismatch:' + json.dumps(sorted(changed_mats)))
        for name, val in base['hashes'].items():
            if name == 'MID_number_01':
                continue
            if after['hashes'].get(name) != val:
                errors.append('geometry_changed:' + name)
        for name, val in base['modifiers'].items():
            if name == 'MID_number_01':
                continue
            if after['modifiers'].get(name) != val:
                errors.append('modifier_changed:' + name)

        # 幂等
        nodes_before = {k: v[0] for k, v in after['materials'].items()}
        links_before = {k: v[1] for k, v in after['materials'].items()}
        flip2 = mat_ship_core.apply_port_text_flip()
        nodes_after = {k: len(m.node_tree.nodes) for k, m in bpy.data.materials.items() if m.use_nodes and m.node_tree}
        links_after = {k: len(m.node_tree.links) for k, m in bpy.data.materials.items() if m.use_nodes and m.node_tree}
        if flip2['nodes'] != 0 or flip2['materials'] != 0:
            errors.append('not_idempotent:' + json.dumps(flip2))
        if nodes_before != nodes_after or links_before != links_after:
            errors.append('idempotent_counts_changed')

        # ---------- 5. 保存副本
        bpy.ops.wm.save_as_mainfile(filepath=out_abs, copy=True)
        sizes = []
        for _ in range(20):
            try:
                sizes.append(os.path.getsize(out_abs))
            except OSError:
                sizes.append(-1)
            if len(sizes) >= 3 and len(set(sizes[-3:])) == 1:
                break
            time.sleep(0.4)
        if len(set(sizes[-2:])) != 1:
            errors.append('file_size_not_stable:' + str(sizes))

        res = {
            'ok': not errors,
            'errors': errors,
            'out_blend': out_abs,
            'file_size': sizes[-1],
            'portflip': flip,
            'mid_number': mid_info,
            'changed_materials': sorted(changed_mats),
            'preflight': {k: v for k, v in pre.items() if k != 'errors'},
            'elapsed_s': round(time.time() - t0, 2),
        }
        print('DSH_RESULT ' + json.dumps(res, ensure_ascii=False))
        return 0 if res['ok'] else 5
    finally:
        bpy.context.preferences.edit.use_global_undo = prev_undo


if __name__ == '__main__':
    sys.exit(main())
