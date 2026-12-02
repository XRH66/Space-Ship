# -*- coding: utf-8 -*-
"""Aggregate the parity runs into report.json.

Usage:
    python _aggregate.py [<blender.exe>]

Reads every ``_out/<script>.json`` written by the individual tests.  When a
Blender executable is given, the two merged scripts are re-run too (their
self-tests need bpy) so the merge column in the report is fresh, not quoted.
"""
import glob
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MERGE = os.path.join(os.path.dirname(HERE), 'scripts', 'merge')


def read_runs():
    out = {}
    for path in sorted(glob.glob(os.path.join(HERE, '_out', '*.json'))):
        with open(path, encoding='utf-8') as f:
            doc = json.load(f)
        out[doc['script']] = doc
    return out


def run(cmd, cwd=None):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    text = (p.stdout or '') + (p.stderr or '')
    m = re.search(r'self-test\][^:]*: (\d+)/(\d+) pass', text)
    return ('%s/%s' % (m.group(1), m.group(2))) if m else 'not run'


def main(argv):
    doc = {
        'brief': 'S2-B',
        'scope': '9 staged scripts vs the project originals, imported read-only',
        'modes': {
            'imported': 'original module imported and called',
            'ast': 'single function lifted out of a script that runs at import',
            'copy': 'inline logic copied verbatim into the test',
            'spec': 'documented value / property, not differential evidence',
        },
        'tolerances': {
            'exact': 'pure float64 both sides; any difference means rewritten arithmetic',
            '1e-5': 'one side passes coordinates through mathutils (single precision)',
            '1e-6': 'matrix frames built as mathutils Matrix on the original side',
            '1e-9': 'affine maps with equivalent but differently ordered operations',
        },
    }
    runs = read_runs()
    scripts, total, failed = {}, 0, 0
    for name, d in runs.items():
        scripts[name] = {'status': d['status'], 'cases': d['cases'], 'failed': d['failed'],
                         'modes': d['modes'], 'seconds': d['seconds']}
        total += d['cases']
        failed += d['failed']
    doc['scripts'] = scripts
    doc['total_cases'] = total
    doc['total_failed'] = failed

    ref = runs.get('refcalib', {}).get('detail', [])
    best = next((c for c in ref if c['name'] == 'mirror/axis'), None)
    iou = next((c for c in ref if c['name'] == 'mirror/iou'), None)
    doc['axis_parity'] = {
        'best': float(re.search(r'best ([0-9.]+)', best['detail']).group(1)) if best else None,
        'iou': float(re.search(r'iou ([0-9.]+)', iou['detail']).group(1)) if iou else None,
        'expected': {'best': 213.0, 'iou': 0.967},
        'source': 'main agent measurement, reproduced inside the refcalib test',
    }

    merge = {'eval_audit': 'not run', 'silhouette_iou': 'not run'}
    if len(argv) > 1 and argv[1]:
        merge['eval_audit'] = run([argv[1], '-b', '--factory-startup', '--python',
                                   os.path.join(MERGE, 'eval_audit.py'), '--', '--selftest'],
                                  cwd=MERGE)
        merge['silhouette_iou'] = run([sys.executable, 'silhouette_iou.py', '--selftest'],
                                      cwd=MERGE)
    doc['merge_selftest'] = merge

    doc['findings'] = [
        'ship_kit.ear_clip double-covers concave loops when a reflex vertex sits exactly on a candidate ear edge (L-shape sums to 4.0 for a true area of 3.0). Kept bit-identical; ear_clip_exact is the corrected variant.',
        'Two pixel scales for the same length in the project: analyze uses L/835, measure uses 1/(834/L). Each view is built from its own module constants; the mismatch is a real 0.12% scale difference, not a rounding artefact.',
        'Top-view mirror axis: 214.5 (analyze, measure) vs 211.0 (curvature, corner check); measured optimum 213.0 at IoU 0.9670.',
        'analyze.px_to_x_top returns abs(py - axis) * scale, dropping the side; refcalib keeps the sign and the test compares through abs().',
        'measure.world_from_pixel(side) returns the normalised station t, not a world length; the test converts back with -L/2 + t*L.',
        'The negative-X fold rule is inline inside a function that writes gate/assemblies.json; that case is a verbatim copy (mode=copy), not an import.',
    ]
    path = os.path.join(HERE, 'report.json')
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print('WROTE', path)
    print('cases', total, 'failed', failed)
    print('merge', merge)


if __name__ == '__main__':
    main(sys.argv)