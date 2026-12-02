# -*- coding: utf-8 -*-
'''Parity: decalsafe against the original box-gate / flip library.'''
import importlib

import numpy as np

import _guard
_guard.install_image_guard()

import _harness as H
H.setup()
from _harness import Result

import decalsafe as new

orig = importlib.import_module('tools.portflip_lib')
R = Result('decalsafe')


def _image(w, h, boxes, value=200):
    arr = np.zeros((h, w, 4), np.uint8)
    for x0, y0, x1, y1 in boxes:
        arr[y0:y1, x0:x1, :3] = value
        arr[y0:y1, x0:x1, 3] = 255
    return arr


def _meta(w, h, y0, y1, z0=0.0, z1=2.0):
    return {'size': [w, h], 'bounds': [y0, y1, z0, z1]}


def test_components():
    rng = np.random.default_rng(5)
    for k in range(5):
        mask = np.zeros((40, 60), bool)
        for _ in range(2 + k):
            x, y = int(rng.integers(0, 50)), int(rng.integers(0, 30))
            mask[y:y + 6, x:x + 8] = True
        la, ca = new.components(mask)
        lb, cb = orig._components(mask)
        R.expect('components/%d/labels' % k, 'imported', np.array_equal(la, lb))
        R.expect('components/%d/boxes' % k, 'imported', ca == cb)


def test_gates():
    meta = _meta(80, 60, 0.0, 4.0)
    arr = _image(80, 60, [(10, 10, 30, 30), (50, 10, 70, 30)])
    rec = {'image': 'a', 'label': 'A', 'box': [12, 12, 28, 28]}
    R.expect('gate_box/pass', 'imported',
             new.gate_box(arr, rec, meta) == orig.gate_box(arr, rec, meta))
    bad = arr.copy()
    bad[2, 8, 3] = 255
    R.expect('gate_box/ring', 'imported',
             new.gate_box(bad, rec, meta) == orig.gate_box(bad, rec, meta))
    rec2 = {'image': 'a', 'label': 'B', 'box': [4, 10, 40, 30]}
    R.expect('gate_box/outside', 'imported',
             new.gate_box(arr, rec2, meta) == orig.gate_box(arr, rec2, meta))
    rec3 = {'image': 'a', 'label': 'C', 'box': [10, 10, 30, 30], 'mode': 'rect_opaque'}
    R.expect('gate_box/opaque', 'imported',
             new.gate_box(bad, rec3, meta) == orig.gate_box(bad, rec3, meta))
    R.expect('gate_rect', 'imported',
             new.gate_rect(arr, [10, 10, 30, 30]) == orig.gate_rect(arr, [10, 10, 30, 30]))
    recs = [rec, {'image': 'a', 'label': 'B', 'box': [40, 12, 60, 28]}]
    ga, pa = new.gate_image(arr, 'a', recs, meta)
    gb, pb = orig.gate_image(arr, 'a', recs, meta)
    R.expect('gate_image/gates', 'imported', ga == gb)
    R.expect('gate_image/pairs', 'imported', pa == pb)


def _data(alpha_fail=False):
    ma = _meta(80, 40, 0.0, 4.0)
    mb = _meta(80, 40, 0.0, 8.0)
    mc = _meta(60, 40, 0.0, 6.0)
    arr_a = _image(80, 40, [(8, 6, 20, 18), (50, 6, 62, 18)])
    arr_b = _image(80, 40, [(20, 6, 34, 18), (4, 24, 24, 36)])
    arr_c = _image(60, 40, [(20, 6, 34, 18)])
    if alpha_fail:
        arr_b[10, 2, 3] = 255
    data = {'images': {'a': ma, 'b': mb, 'c': mc},
            'boxes': [
                {'image': 'a', 'label': 'A', 'box': [8, 6, 20, 18]},
                {'image': 'a', 'label': 'B', 'box': [50, 6, 62, 18]},
                {'image': 'b', 'label': 'C', 'box': [20, 6, 34, 18]},
                {'image': 'b', 'label': 'D', 'box': [4, 24, 24, 36]},
                {'image': 'c', 'label': 'E', 'box': [20, 6, 34, 18]},
            ],
            'groups': [['a', 'b'], ['b', 'c']]}
    alpha = {'a': arr_a[:, :, 3], 'b': arr_b[:, :, 3], 'c': arr_c[:, :, 3]}
    return data, alpha, {'a': arr_a, 'b': arr_b, 'c': arr_c}


def _key(recs):
    return [(r['image'], r['label'], r['flip_center_u'], r.get('_target_u0')) for r in recs]


def test_resolve():
    for fail in (False, True):
        data, alpha, _ = _data(alpha_fail=fail)
        ra, ca, ea = new.resolve_centers(data, alpha_by_image=alpha)
        rb, cb, eb = orig.resolve_centers(data, alpha_by_image=alpha)
        R.expect('resolve/%s/records' % fail, 'imported', _key(ra) == _key(rb))
        R.expect('resolve/%s/clusters' % fail, 'imported', ca == cb)
        R.expect('resolve/%s/errors' % fail, 'imported', ea == eb)


def test_flip_and_verify():
    data, alpha, arrays = _data(alpha_fail=False)
    ra, ca, ea = new.resolve_centers(data, alpha_by_image=alpha)
    rb, cb, eb = orig.resolve_centers(data, alpha_by_image=alpha)
    recs_a = [r for r in ra if r['image'] == 'a']
    recs_b = [r for r in rb if r['image'] == 'a']
    out_a, pa, erra = new.apply_flips(arrays['a'], recs_a)
    out_b, pb, errb = orig.apply_flips(arrays['a'], recs_b)
    R.expect('flip/bytes', 'imported', np.array_equal(out_a, out_b))
    R.expect('flip/errors', 'imported', erra == errb)
    R.expect('flip/placements', 'imported',
             [(p['u0'], p['v0'], p['t0'], p['w']) for p in pa] ==
             [(p['u0'], p['v0'], p['t0'], p['w']) for p in pb])
    va = new.verify_texture(arrays['a'], out_a, recs_a)
    vb = orig.verify_port_texture(arrays['a'], out_b, recs_b)
    R.expect('verify/ok', 'imported', va == vb)
    tampered = out_a.copy()
    tampered[8, 10, 0] ^= 1
    R.expect('verify/tamper', 'imported',
             new.verify_texture(arrays['a'], tampered, recs_a) ==
             orig.verify_port_texture(arrays['a'], tampered, recs_b))


def test_flip_image():
    meta = _meta(80, 40, 0.0, 4.0)
    arr_a = _image(80, 40, [(10, 6, 30, 18)])
    arr_a[8:12, 10:14, :3] = 50
    arr_b = _image(80, 40, [(30, 6, 50, 18)])
    data = {'images': {'a': meta, 'b': meta},
            'boxes': [{'image': 'a', 'label': 'A', 'box': [10, 6, 30, 18]},
                      {'image': 'b', 'label': 'B', 'box': [30, 6, 50, 18]}],
            'groups': [['a', 'b']]}
    alpha = {'a': arr_a[:, :, 3], 'b': arr_b[:, :, 3]}
    out, rep = new.flip_image(arr_a, data, 'a', alpha_by_image=alpha)
    rb, cb, eb = orig.resolve_centers(data, ['a'], alpha_by_image=alpha)
    recs_b = [r for r in rb if r['image'] == 'a']
    want, pls, errs = orig.apply_flips(arr_a, recs_b)
    R.expect('image/bytes', 'imported', out is not None and np.array_equal(out, want))
    R.expect('image/ok', 'imported', rep['ok'] and not errs, str(rep.get('errors')))


if __name__ == '__main__':
    test_components()
    test_gates()
    test_resolve()
    test_flip_and_verify()
    test_flip_image()
    R.report()