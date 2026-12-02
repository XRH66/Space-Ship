# -*- coding: utf-8 -*-
'''Parity: detail_tex against the original map generators (pure Python).'''
import math
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

import _guard
_guard.install_image_guard()

import _harness as H
H.setup()
from _harness import Result, load_function, load_function_ns

import detail_tex as new

R = Result('detail_tex')
OUT = H.OUT


def _projector_from(namespace, *, u_axis, v_axis, u_keys, v_keys, size, u_flip, v_flip):
    return new.Projector(u_axis=u_axis, v_axis=v_axis,
                         u_range=(namespace[u_keys[0]], namespace[u_keys[1]]),
                         v_range=(namespace[v_keys[0]], namespace[v_keys[1]]),
                         size=size, u_flip=u_flip, v_flip=v_flip)


def test_projections():
    rng = np.random.default_rng(7)
    pts = [(float(rng.uniform(-5, 5)), float(rng.uniform(-5, 5)), float(rng.uniform(-5, 5)))
           for _ in range(200)]
    cases = [
        ('top_fwd', 'tools/gen_tex_top_fwd.py', 'xy_to_px', dict(u_axis=1, v_axis=0,
         u_keys=('Y_MIN', 'Y_MAX'), v_keys=('X_MIN', 'X_MAX'), size=(4096, 2048),
         u_flip=False, v_flip=False), {}),
        ('top_spd', 'tools/gen_tex_top_spd.py', 'xy_to_px', dict(u_axis=1, v_axis=0,
         u_keys=('Y_MIN', 'Y_MAX'), v_keys=('X_MIN', 'X_MAX'), size=(4096, 1024),
         u_flip=False, v_flip=False), 'spd'),
        ('side_eng', 'tools/gen_tex_side_eng.py', 'yz', dict(u_axis=1, v_axis=2,
         u_keys=('YA', 'YB'), v_keys=('ZA', 'ZB'), size=(4096, 3328),
         u_flip=False, v_flip=True), 'eng'),
        ('side_cargo', 'tools/gen_tex_side_cargo.py', 'uy_vz', dict(u_axis=1, v_axis=2,
         u_keys=('Y_MIN', 'Y_MAX'), v_keys=('Z_MIN', 'Z_MAX'), size=(4096, 2816),
         u_flip=False, v_flip=True), 'cargo'),
        ('side_fwd_pod', 'tools/gen_tex_side_fwd_pod.py', 'px_y_px_z', dict(u_axis=1, v_axis=2,
         u_keys=('Y_MIN', 'Y_MAX'), v_keys=('Z_MIN', 'Z_MAX'), size=(4096, 2816),
         u_flip=False, v_flip=True), {}),
    ]
    for name, rel, fn_name, cfg, kind in cases:
        if fn_name == 'uy_vz':
            fn_y, ns = load_function_ns(rel, 'uy')
            sx = ns['W'] / (ns['Y_MAX'] - ns['Y_MIN'])
            sz = ns['H'] / (ns['Z_MAX'] - ns['Z_MIN'])
            fn_z, _ = load_function_ns(rel, 'vz', extra_ns={'SZ': sz})
            fn_y = load_function(rel, 'uy', extra_ns={'SX': sx})
            fn_z = load_function(rel, 'vz', extra_ns={'SZ': sz})
            pj = _projector_from(ns, **cfg)
            got = [pj.uv(p) for p in pts]
            want = [(fn_y(p[1]), fn_z(p[2])) for p in pts]
        elif fn_name == 'px_y_px_z':
            fn_y, ns = load_function_ns(rel, 'px_y')
            fn_z = load_function(rel, 'px_z', extra_ns={'H': ns['H'], 'Z_MIN': ns['Z_MIN'], 'Z_MAX': ns['Z_MAX']})
            pj = _projector_from(ns, **cfg)
            got = [pj.uv(p) for p in pts]
            want = [(fn_y(p[1]), fn_z(p[2])) for p in pts]
        else:
            extra = {}
            if kind == 'spd':
                ns0 = load_function_ns(rel, 'mirror_x')[1]
                extra = {'S_U': ns0['W'] / (ns0['Y_MAX'] - ns0['Y_MIN']),
                         'S_V': ns0['H'] / (ns0['X_MAX'] - ns0['X_MIN'])}
            elif kind == 'eng':
                ns0 = load_function_ns(rel, 'down')[1]
                extra = {'KY': ns0['W'] / (ns0['YB'] - ns0['YA']),
                         'KZ': ns0['H'] / (ns0['ZB'] - ns0['ZA'])}
            fn, ns = load_function_ns(rel, fn_name, extra_ns=extra)
            pj = _projector_from(ns, **cfg)
            got = [pj.uv(p) for p in pts]
            want = [fn(p[0], p[1]) if fn_name == 'xy_to_px' else fn(p[1], p[2]) for p in pts]
        R.points('projector/%s' % name, 'ast', got, want, 1e-9)


def _fwd_ns():
    shared = {'W': 160, 'H': 120, 'Y_MIN': -2.0, 'Y_MAX': 2.0, 'Z_MIN': -2.0, 'Z_MAX': 2.0,
              'np': np, 'math': math, 'Image': Image, 'ImageDraw': __import__('PIL.ImageDraw', fromlist=['ImageDraw']),
              'ImageFilter': ImageFilter}
    order = ['px_y', 'px_z', 'sstep', 'make_win', 'win_for_pts', 'win_grid', 'seg_d',
             'poly_d', 'obox_d', 'poly_mask', 'groove', 'slot', 'louver', 'rivet', 'pad_up',
             'blur5', 'curvature']
    for name in order:
        shared[name] = load_function('tools/gen_tex_side_fwd_pod.py', name, extra_ns=shared)
    return shared


def test_sdf():
    shared = _fwd_ns()
    poly_sdf = load_function('tools/gen_tex_top_spd.py', 'poly_sdf', extra_ns={'np': np})
    seg_distance = load_function('tools/gen_tex_top_spd.py', 'seg_distance', extra_ns={'np': np})
    rng = np.random.default_rng(11)
    yy, xx = np.mgrid[0:64, 0:64]
    px = (xx + 0.5).astype(np.float32)
    py = (yy + 0.5).astype(np.float32)
    for k in range(6):
        n = 3 + k
        ang = np.sort(rng.uniform(0, 2 * np.pi, n))
        rad = rng.uniform(8, 28, n)
        poly = [(32 + rr * math.cos(a), 32 + rr * math.sin(a)) for rr, a in zip(rad, ang)]
        R.close('sdf/poly/%d' % k, 'ast',
                new.polygon_sdf(px, py, poly).ravel(), poly_sdf(px, py, poly).ravel(), 1e-6)
    for k in range(5):
        a = (rng.uniform(0, 64), rng.uniform(0, 64))
        b = (rng.uniform(0, 64), rng.uniform(0, 64))
        R.close('sdf/seg/%d' % k, 'ast',
                new.segment_distance(px, py, [a, b]).ravel(), seg_distance(px, py, [a, b]).ravel(), 1e-6)
    pj = new.Projector(u_axis=1, v_axis=2, u_range=(-2.0, 2.0), v_range=(-2.0, 2.0),
                       size=(160, 120), u_flip=False, v_flip=True)
    for k, (cy, cz, hu, hv, deg) in enumerate(((0.0, 0.0, 20.0, 4.0, 45.0),
                                               (0.6, -0.4, 9.0, 14.0, 30.0),
                                               (-0.8, 0.7, 25.0, 6.0, 60.0))):
        cx, cyy = pj.uv2((cy, cz))
        R.close('sdf/obox/%d' % k, 'ast',
                new.oriented_box_sdf(px, py, center=(cx, cyy), half_u=hu, half_v=hv, deg=deg).ravel(),
                shared['obox_d'](px, py, cy, cz, hu, hv, deg).ravel(), 1e-6)


def test_relief():
    shared = _fwd_ns()
    pj = new.Projector(u_axis=1, v_axis=2, u_range=(-2.0, 2.0), v_range=(-2.0, 2.0),
                       size=(160, 120), u_flip=False, v_flip=True)
    base_h = np.zeros((120, 160), np.float32)
    base_ao = np.ones((120, 160), np.float32)
    base_cv = np.zeros((120, 160), np.float32)
    ops = [
        ('groove', dict(pts=[(-1.0, 0.0), (1.0, 0.0)], half_px=3.2, depth=62.0,
                        taper=2.6, ao_k=0.50, cav_k=0.70, pad=26),
         dict(half_px=3.2, depth=62.0, taper=2.6, ao_k=0.50, curv_k=0.70, pad=26)),
        ('slot', dict(y0=-1.0, y1=1.0, z=0.2, half_px=3.0, depth=52.0, fade=0.05,
                      ao_k=0.45, cav_k=0.62),
         dict(half_px=3.0, depth=52.0, fade=0.05, ao_k=0.45, curv_k=0.62)),
        ('louver', dict(cy=0.0, cz=0.5, hl_px=20.0, hw_px=4.0, depth=88.0, lip=6.0),
         dict(half_u=20.0, half_v=4.0, depth=88.0, lip=6.0)),
        ('rivet', dict(y=0.3, z=-0.4, r_px=8.0, depth=11.0),
         dict(r_px=8.0, depth=11.0)),
    ]
    for name, orig_kw, new_kw in ops:
        h1, a1, c1 = base_h.copy(), base_ao.copy(), base_cv.copy()
        h2, a2, c2 = base_h.copy(), base_ao.copy(), base_cv.copy()
        if name == 'groove':
            shared['groove'](h1, a1, c1, orig_kw['pts'], **{k: v for k, v in orig_kw.items() if k != 'pts'})
            new.relief_groove(h2, a2, c2, pj, orig_kw['pts'], purpose='vent', **new_kw)
        elif name == 'slot':
            shared['slot'](h1, a1, c1, **orig_kw)
            new.relief_slot(h2, a2, c2, pj, orig_kw['y0'], orig_kw['y1'], orig_kw['z'], purpose='vent', **new_kw)
        elif name == 'louver':
            shared['louver'](h1, a1, c1, **orig_kw)
            new.relief_louver(h2, a2, c2, pj, (orig_kw['cy'], orig_kw['cz']), purpose='vent', **new_kw)
        else:
            shared['rivet'](h1, a1, c1, **orig_kw)
            new.relief_rivet(h2, a2, c2, pj, (orig_kw['y'], orig_kw['z']), purpose='fasten', **new_kw)
        R.close('relief/%s/h' % name, 'ast', h2.ravel(), h1.ravel(), 1e-6)
        R.close('relief/%s/ao' % name, 'ast', a2.ravel(), a1.ravel(), 1e-6)
        R.close('relief/%s/curv' % name, 'ast', c2.ravel(), c1.ravel(), 1e-6)
    square = [(-0.8, -0.6), (0.9, -0.5), (0.7, 0.8), (-0.9, 0.6)]
    h1, a1, c1 = base_h.copy(), base_ao.copy(), base_cv.copy()
    h2, a2, c2 = base_h.copy(), base_ao.copy(), base_cv.copy()
    shared['pad_up'](h1, a1, square, height=48.0, blur=2.2)
    new.relief_pad(h2, a2, c2, pj, square, purpose='other:raised pad', height=48.0, blur=2.2)
    R.close('relief/pad/h', 'ast', h2.ravel(), h1.ravel(), 1e-6)
    R.close('relief/pad/ao', 'ast', a2.ravel(), a1.ravel(), 1e-6)


def test_blur_and_channels():
    shared = _fwd_ns()
    rng = np.random.default_rng(3)
    arr = rng.random((64, 64), dtype=np.float32)
    R.close('blur/binomial', 'ast', new.binomial_blur5(arr).ravel(), shared['blur5'](arr).ravel(), 1e-6)
    R.close('blur/curvature', 'ast', new.curvature_from_height(arr).ravel(),
            shared['curvature'](arr).ravel(), 1e-6)
    mask = np.zeros((64, 64), np.uint8)
    mask[16:48, 16:48] = 255
    img = Image.fromarray(mask, 'L')
    want = np.asarray(img.filter(ImageFilter.GaussianBlur(2.7)), np.float32) / 255.0
    R.close('blur/gaussian', 'copy', new.gaussian_soft(mask, 2.7).ravel(), want.ravel(), 1e-7)

    h = np.zeros((120, 160), np.float32)
    h[40:80, 40:120] = 0.2
    ao = np.ones((120, 160), np.float32)
    cv = np.full((120, 160), 0.3, np.float32)
    fn, ns = load_function_ns('tools/gen_tex_side_fwd_pod.py', 'write_relief',
                              extra_ns={'np': np, 'Image': Image, 'os': os, 'H': 120, 'W': 160, 'TEX': OUT})
    _, R0, G0, B0 = fn(h.copy(), ao.copy(), cv.copy())
    ch_r = new.Channel(scale=1.0, offset=128.0, lo=0.0, hi=255.0, field_lo=-92.0, field_hi=82.0)
    ch_g = new.Channel(scale=255.0, lo=0.0, hi=255.0)
    ch_b = new.Channel(scale=1.0, lo=0.0, hi=255.0)
    R.close('channel/r', 'ast', ch_r(h).ravel(), R0.ravel(), 0.0)
    R.close('channel/g', 'ast', ch_g(ao).ravel(), G0.ravel(), 0.0)
    R.close('channel/b', 'ast', ch_b(cv).ravel(), B0.ravel(), 0.0)
    R.expect('guard/clean', 'spec', _guard.trip_count() == 0, 'trips=%d' % _guard.trip_count())


if __name__ == '__main__':
    test_projections()
    test_sdf()
    test_relief()
    test_blur_and_channels()
    R.report()