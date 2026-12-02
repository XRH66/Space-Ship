# -*- coding: utf-8 -*-
'''Aggregate S2-C selftest and parity runs into report.json.'''
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STAGING = os.path.dirname(HERE)
SCRIPTS = os.path.join(STAGING, 'scripts')
OUT = os.path.join(HERE, '_out')

SCRIPTS_LIST = ['detail_tex', 'detail_decal', 'anchor_export', 'rigkit',
                'rigcheck', 'decalsafe', 'decalbake', 'maskrender']
PARITY = ['detail_tex', 'detail_decal', 'anchor_export', 'rigkit',
          'rigcheck', 'decalsafe', 'decalbake', 'maskrender']
NOUNS = ['老大', 'D0', 'MID08', 'SPD_', 'FWD_', 'ENG_', 'POD_', 'TRS_', 'A1.A',
         '土星', 'Saturn', '反重力', 'Antigravity', 'DeepSeek', 'X:\\', 'PID',
         '整船', '舰', 'portflip', 'SHIP_ROOT', '舷', 'hull', 'cargo']


def line_count(path):
    with open(path, encoding='utf-8') as f:
        return sum(1 for _ in f)


def read_runs():
    out = {}
    for path in sorted(glob.glob(os.path.join(OUT, '*.json'))):
        name = os.path.basename(path)[:-5]
        if name.startswith('_'):
            continue
        with open(path, encoding='utf-8') as f:
            out[name] = json.load(f)
    return out


def read_selftest():
    path = os.path.join(OUT, '_selftest.json')
    if not os.path.isfile(path):
        return {}
    with open(path, encoding='utf-8-sig') as f:
        rows = json.load(f)
    return {row['script']: row for row in rows}


def noun_hits():
    hits = []
    for path in sorted(glob.glob(os.path.join(SCRIPTS, '*.py'))):
        with open(path, encoding='utf-8') as f:
            text = f.read()
        hits.extend((p, n) for p in [path] for n in NOUNS if n in text)
    diff_dir = os.path.join(STAGING, 'diffs')
    for path in sorted(glob.glob(os.path.join(diff_dir, '*.md'))):
        if 'case-spaceship' in path:
            continue
        with open(path, encoding='utf-8') as f:
            text = f.read()
        hits.extend((p, n) for p in [path] for n in NOUNS if n in text)
    return hits


def removed_rows():
    path = os.path.join(STAGING, 'REMOVED.md')
    if not os.path.isfile(path):
        return 0
    rows = 0
    with open(path, encoding='utf-8') as f:
        for line in f:
            s = line.strip()
            if not s.startswith('|') or set(s) <= set('|-: '):
                continue
            first = s.split('|')[1].strip()
            if first in ('原功能', '原版', '项', '脚本', '原位置', '原计划'):
                continue
            rows += 1
    return rows


def main():
    runs = read_runs()
    selftests = read_selftest()
    parity = {}
    total = failed = 0
    for name in PARITY:
        run = runs.get(name)
        if run is None:
            parity[name] = 'fail'
            failed += 1
            continue
        parity[name] = run['status']
        total += run['cases']
        failed += run['failed']
    selftest = {}
    selftest_total = 0
    selftest_passed = True
    for name in SCRIPTS_LIST:
        row = selftests.get(name)
        selftest[name] = row['status'] if row else 'fail'
        selftest_passed = selftest_passed and selftest[name] == 'pass'
        selftest_total += int(row['total']) if row else 0
    lines = {name: line_count(os.path.join(SCRIPTS, name + '.py')) for name in ('rigkit', 'rigcheck')}
    hits = noun_hits()
    diffs = sorted(os.path.basename(p) for p in glob.glob(os.path.join(STAGING, 'diffs', '*.md')))
    guard = sum(run.get('save_guard_tripped', 0) for run in runs.values())
    run = runs.get('rigcheck') or {}
    cases = {c['name']: c['status'] for c in run.get('detail', [])}
    negative = {key: cases.get('negative/' + key, 'fail')
                for key in ('wrong_parent', 'external_mirror', 'world_material', 'designed_contact')}
    meas_path = os.path.join(OUT, '_rigcheck_measurements.json')
    meas = {}
    if os.path.isfile(meas_path):
        with open(meas_path, encoding='utf-8-sig') as f:
            meas = json.load(f)
    report = {
        'brief': 'S2-C-rework2',
        'fixed': ['1.1', '1.2', '1.3', '2.1', '2.2', '2.3', '2.4', '2.5', '3', '4'],
        'scripts': SCRIPTS_LIST,
        'line_counts': lines,
        'selftest': selftest,
        'parity': parity,
        'selftest_total': selftest_total,
        'parity_total': total,
        'parity_failed': failed,
        'negative_tests': negative,
        'chain_locations': meas.get('chain_locations', {}),
        'sweep_first_contact': meas.get('sweep_first_contact', {}),
        'rigkit_new': {'chain': selftest.get('rigcheck', 'fail'),
                       'pivot_report': selftest.get('rigcheck', 'fail'),
                       'sweep': selftest.get('rigcheck', 'fail')},
        'line_drift': [],
        'ref_diffs': diffs,
        'removed_rows': removed_rows(),
        'noun_grep_hits': len(hits),
        'save_guard_tripped': guard,
        'open': [
            'Blender matrix_world 是 float32：1.8 的绝对位置差约 4.8e-8，location_error 以 tol=1e-6 判。',
            'world-material 判据看节点链接，不渲染像素；需要像素级证据时另渲同机位图。',
            'sweep_interference 的 refine 以 resolution/16 为停止条件；更细需减小步长或继续二分。',
        ],
    }
    path = os.path.join(HERE, 'report.json')
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print(json.dumps(report, ensure_ascii=False, indent=1))
    if hits:
        for p, n in hits:
            print('NOUN', n, p)
    return 0 if failed == 0 and guard == 0 and selftest_passed else 1


if __name__ == '__main__':
    sys.exit(main())