# -*- coding: utf-8 -*-
'''Record rigcheck.selftest checks as a parity-style evidence file (bpy).'''
import json
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import _guard
_guard.install_image_guard()
try:
    bpy.ops.wm.save_as_mainfile = None
except Exception:
    pass

import _harness as H
H.setup()
from _harness import Result

import rigcheck_selftest

R = Result('rigcheck')


if __name__ == '__main__':
    result = rigcheck_selftest.selftest()
    for name, ok in sorted(result['checks'].items()):
        R.expect(name, 'spec', ok)
    for key in ('wrong_parent', 'external_mirror', 'world_material', 'designed_contact'):
        R.expect('negative/%s' % key, 'spec', result['negative'].get(key) is True)
    with open(os.path.join(H.OUT, '_rigcheck_measurements.json'), 'w', encoding='utf-8') as f:
        json.dump(result.get('measurements', {}), f, ensure_ascii=False, indent=1)
    R.report()
    print('save_guard_tripped', _guard.trip_count())