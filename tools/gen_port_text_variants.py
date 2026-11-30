# -*- coding: utf-8 -*-
"""tools/gen_port_text_variants.py —— 离线生成 6 张左舷 port 贴图（A1.A 两张由构建时现画）。

用法：blender 自带 python 或无 bpy 的 python 均可
  python tools/gen_port_text_variants.py [--check-only]

读取 tools/port_text_boxes.json，扫描全部材质的图对重叠，算共享翻转中心，
生成 build/textures/<stem>_port.png；默认会把解析后的 flip_center_u 写回 JSON。
只处理 6 张离线原图；ship_pod_a1a / ship_eng_a1a 由 modules/mat_ship_core.generate_a1a_decals()
在构建时用同一套 portflip_lib 现场生成。
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import portflip_lib as pf

TEX_DIR = os.path.join(ROOT, 'build', 'textures')

OFFLINE = [
    'mid08_tech_decal.png',
    'mid08_damage_col.png',
    'mid08_damage_data.png',
    'side_fwd_pod_decal.png',
    'side_cargo_decal.png',
    'side_eng_decal.png',
]
ALL = OFFLINE + ['ship_pod_a1a_decal.png', 'ship_eng_a1a_decal.png']


def main(argv):
    check_only = '--check-only' in argv
    data = pf.load_box_data()
    missing = [n for n in ALL if not os.path.isfile(os.path.join(TEX_DIR, n))]
    if missing:
        print('DSH_RESULT ' + json.dumps({'ok': False, 'error': 'missing_sources', 'files': missing}, ensure_ascii=False))
        return 2
    # 全部 8 张原图的 alpha 一次读入，供共享中心的目标透明度门禁
    alpha = {}
    imgs = {}
    for name in ALL:
        arr, mode = pf.load_rgba(os.path.join(TEX_DIR, name))
        imgs[name] = (arr, mode)
        alpha[name] = arr[:, :, 3]
    resolved, clusters, errors = pf.resolve_centers(data, None, alpha_by_image=alpha)
    by_key = {(r['image'], r['label']): r for r in resolved}
    # 门禁 + 生成
    report = {'ok': True, 'images': {}, 'clusters': clusters, 'errors': list(errors)}
    for name in ALL:
        recs = [r for r in resolved if r['image'] == name]
        meta = data['images'][name]
        gates, pairs = pf.gate_image(imgs[name][0], name, recs, meta)
        bad = {k: v for k, v in gates.items() if not v['ok']}
        report['images'][name] = {'gates_ok': not bad, 'bad_gates': bad, 'box_overlap': pairs, 'n_boxes': len(recs)}
        if bad or pairs:
            report['ok'] = False
    if not report['ok']:
        print('DSH_RESULT ' + json.dumps(report, ensure_ascii=False))
        return 1
    for name in OFFLINE:
        src = os.path.join(TEX_DIR, name)
        dst = os.path.join(TEX_DIR, pf.port_name(name))
        info = pf.make_port_image(src, dst, data, name, alpha_by_image=alpha)
        report['images'][name]['port'] = info
        if not info.get('ok'):
            report['ok'] = False
    # 把解析后的共享中心写回 JSON（仅记录与自身中心不同的）
    changed = 0
    for rec in data['boxes']:
        key = (rec['image'], rec['label'])
        r = by_key.get(key)
        if r is None:
            continue
        val = r.get('flip_center_u')
        if rec.get('flip_center_u') != val:
            rec['flip_center_u'] = val
            changed += 1
    data['resolved_clusters'] = [
        {'images': c['images'], 'labels': c['labels'], 'world_y_center': c['world_y_center'],
         'fallback': c['fallback'], 'reason': c['reason']}
        for c in clusters
    ]
    if not check_only:
        pf.save_box_data(data)
    report['centers_written'] = changed
    report['check_only'] = check_only
    print('DSH_RESULT ' + json.dumps(report, ensure_ascii=False))
    return 0 if report['ok'] else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
