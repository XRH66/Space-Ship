# -*- coding: utf-8 -*-
'''Parity: detail_decal against the original decal drawing code.'''
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import _guard
_guard.install_image_guard()

import _harness as H
H.setup()
from _harness import Result, load_function, load_function_ns

import detail_decal as new
import detail_tex

R = Result('detail_decal')
OUT = H.OUT
FONT_DIR = 'C:/Windows/Fonts'


def _font_path():
    for name in ('bahnschrift.ttf', 'arialbd.ttf', 'consolab.ttf'):
        path = os.path.join(FONT_DIR, name)
        if os.path.isfile(path):
            return path
    return None


def test_text():
    path = _font_path()
    font = ImageFont.truetype(path, 20) if path else ImageFont.load_default()
    shared = {'W': 256, 'H': 128, 'Y_MIN': -2.0, 'Y_MAX': 2.0, 'Z_MIN': -2.0, 'Z_MAX': 2.0,
              'np': np, 'FONT_DIR': FONT_DIR, 'os': os, 'ImageFont': ImageFont}
    for name in ('px_y', 'px_z'):
        shared[name] = load_function('tools/gen_tex_side_fwd_pod.py', name, extra_ns=shared)
    txt = load_function('tools/gen_tex_side_fwd_pod.py', 'txt', extra_ns=shared)
    pj = detail_tex.Projector(u_axis=1, v_axis=2, u_range=(-2.0, 2.0), v_range=(-2.0, 2.0),
                       size=(256, 128), u_flip=False, v_flip=True)
    a = Image.new('L', (256, 128), 0)
    b = Image.new('L', (256, 128), 0)
    txt(ImageDraw.Draw(a), 0.2, -0.4, 'ABC//01', font, 255, track=3.0)
    new.tracked_text(ImageDraw.Draw(b), pj.uv2((0.2, -0.4)), 'ABC//01', font, 255, tracking=3.0)
    R.expect('text/tracked', 'ast', np.array_equal(np.asarray(a), np.asarray(b)),
             'differing pixels=%d' % int((np.asarray(a) != np.asarray(b)).sum()))

    shared2 = {'W': 256, 'H': 128, 'Y_MIN': -2.0, 'Y_MAX': 2.0, 'Z_MIN': -2.0, 'Z_MAX': 2.0,
               'SZ': 32.0, 'FONT_PATH': path, 'ImageFont': ImageFont, 'np': np}
    shared2['uy'] = load_function('tools/gen_tex_side_cargo.py', 'uy',
                                   extra_ns={'SX': 256 / 4.0, 'Y_MIN': -2.0})
    shared2['vz'] = load_function('tools/gen_tex_side_cargo.py', 'vz',
                                   extra_ns={'SZ': 32.0, 'Z_MAX': 2.0})
    shared2['DR'] = None
    draw_line = load_function('tools/gen_tex_side_cargo.py', 'draw_line', extra_ns=shared2)
    size = max(6, int(round(0.05 * 32.0 / 0.72)))
    font2 = ImageFont.truetype(path, size) if path else ImageFont.load_default()
    for align in ('left', 'center', 'right'):
        c = Image.new('RGBA', (256, 128), (0, 0, 0, 0))
        d = Image.new('RGBA', (256, 128), (0, 0, 0, 0))
        draw_line.__globals__['DR'] = ImageDraw.Draw(c)
        draw_line('BAY-U1', shared2['uy'](0.0), -0.6, 0.05, align, (214, 219, 212), 240)
        new.fitted_text(ImageDraw.Draw(d), (float(shared2['uy'](0.0)), float(shared2['vz'](-0.6))),
                        'BAY-U1', font2, (214, 219, 212, 240), align=align)
        R.expect('text/fitted/%s' % align, 'ast', np.array_equal(np.asarray(c), np.asarray(d)),
                 'differing pixels=%d' % int((np.asarray(c) != np.asarray(d)).sum()))


def test_chevron():
    shared = {'W': 256, 'H': 160, 'S': 1, 'YA': 0.0, 'YB': 4.0, 'ZA': 0.0, 'ZB': 4.0,
              'np': np, 'ImageDraw': ImageDraw}
    shared['KY'] = shared['W'] / (shared['YB'] - shared['YA'])
    shared['KZ'] = shared['H'] / (shared['ZB'] - shared['ZA'])
    shared['yz'] = load_function('tools/gen_tex_side_eng.py', 'yz', extra_ns=shared)
    shared['yz2'] = load_function('tools/gen_tex_side_eng.py', 'yz2', extra_ns=shared)
    shared['L'] = load_function('tools/gen_tex_side_eng.py', 'L', extra_ns=shared)
    chevron = load_function('tools/gen_tex_side_eng.py', 'chevron', extra_ns=shared)
    a = Image.new('L', (256, 160), 0)
    b = Image.new('L', (256, 160), 0)
    chevron(ImageDraw.Draw(a), 1.0, 2.0, 0.5, 0.4, 3)
    u, v = shared['yz2'](1.0, 2.0)
    new.chevron(ImageDraw.Draw(b), (u, v), 0.5 * shared['KY'], 0.4 * shared['KZ'], 3, 255)
    R.expect('chevron/pixels', 'ast', np.array_equal(np.asarray(a), np.asarray(b)),
             'differing pixels=%d' % int((np.asarray(a) != np.asarray(b)).sum()))


def test_hazard():
    shared = {'W': 120, 'H': 80, 'YA': 0.0, 'YB': 4.0, 'ZA': 0.0, 'ZB': 4.0, 'np': np, 'Image': Image}
    shared['KY'] = shared['W'] / (shared['YB'] - shared['YA'])
    shared['KZ'] = shared['H'] / (shared['ZB'] - shared['ZA'])
    shared['yz'] = load_function('tools/gen_tex_side_eng.py', 'yz', extra_ns=shared)
    col = np.zeros((80, 120, 3), np.float32)
    shared['col'] = col
    hazard = load_function('tools/gen_tex_side_eng.py', 'hazard', extra_ns=shared)
    hazard(1.0, 3.0, 1.0, 3.0)
    u0, v0 = shared['yz'](1.0, 3.0)
    u1, v1 = shared['yz'](3.0, 1.0)
    ours = np.zeros_like(col)
    new.hazard_strip(ours, (u0, v0, u1, v1), period_px=20.0,
                     yellow=(228 / 255.0, 182 / 255.0, 36 / 255.0),
                     black=(26 / 255.0, 26 / 255.0, 27 / 255.0))
    R.close('hazard/field', 'ast', ours.ravel(), col.ravel(), 1e-6)


def test_barcode_and_logo():
    a = Image.new('L', (120, 40), 0)
    b = Image.new('L', (120, 40), 0)

    def reference(draw, rect, seed, color):
        u0, v0, u1, v1 = rect
        x = u0 + 2
        rng = np.random.default_rng(int(u0) * 7 + 13)
        while x < u1 - 3:
            bw = int(rng.integers(1, 4))
            gp = int(rng.integers(1, 3))
            draw.rectangle([x, v0, x + bw - 1, v1], fill=color)
            x += bw + gp

    reference(ImageDraw.Draw(a), (10, 5, 110, 35), 7, 255)
    new.barcode_block(ImageDraw.Draw(b), (10, 5, 110, 35), seed=10 * 7 + 13, color=255)
    R.expect('barcode/pixels', 'copy', np.array_equal(np.asarray(a), np.asarray(b)),
             'differing pixels=%d' % int((np.asarray(a) != np.asarray(b)).sum()))
    layer = new.logo_layer((40, 40), lambda d, s: d.rectangle([0, 0, 10, 10], fill=(255, 255, 255, 255)), side=1)
    alpha = np.asarray(layer)[..., 3]
    R.expect('logo/one-side', 'spec', alpha[0, 0] == 255 and alpha[0, 39] == 0)


def test_preview():
    bg = Image.new('RGBA', (64, 32), (20, 22, 26, 255))
    col = Image.new('RGBA', (64, 32), (100, 50, 20, 30))
    line = Image.new('RGBA', (64, 32), (245, 245, 245, 80))
    dec = Image.new('RGBA', (64, 32), (10, 10, 10, 120))
    want = bg.convert('RGBA').resize((32, 16), Image.Resampling.LANCZOS)
    want = Image.alpha_composite(want, col.convert('RGBA').resize((32, 16), Image.Resampling.LANCZOS))
    want = Image.alpha_composite(want, line.convert('RGBA').resize((32, 16), Image.Resampling.LANCZOS))
    want = Image.alpha_composite(want, dec.convert('RGBA').resize((32, 16), Image.Resampling.LANCZOS)).convert('RGB')
    got = new.preview_composite(bg, col, line, dec, (32, 16))
    R.expect('preview/pixels', 'copy', np.array_equal(np.asarray(want), np.asarray(got)))


def test_emissive():
    fn, ns = load_function_ns('tools/gen_tex_hull_emissive.py', '_save_emissive',
                              extra_ns={'np': np, 'Image': Image, 'ImageFilter': __import__('PIL.ImageFilter', fromlist=['ImageFilter']),
                                        'os': os, 'TEX': OUT})
    core = Image.new('L', (32, 24), 0)
    halo = Image.new('L', (32, 24), 0)
    ImageDraw.Draw(core).rectangle([10, 8, 20, 16], fill=230)
    ImageDraw.Draw(halo).rectangle([8, 6, 22, 18], fill=120)
    path = os.path.join(OUT, 'orig_emissive.png')
    fn(core, halo, path, core_rgb=(255, 195, 78), halo_rgb=(255, 130, 22))
    want = np.asarray(Image.open(path).convert('RGB'), np.uint8)
    got = new.pack_emissive(core, halo, core_rgb=(255, 195, 78), halo_rgb=(255, 130, 22))
    R.expect('emissive/pixels', 'ast', np.array_equal(got, want),
             'max diff %d' % int(np.abs(got.astype(int) - want.astype(int)).max()))


if __name__ == '__main__':
    test_text()
    test_chevron()
    test_hazard()
    test_barcode_and_logo()
    test_preview()
    test_emissive()
    R.report()