# -*- coding: utf-8 -*-
'''detail_decal.py -- decal-layer primitives for geometry-aligned maps.

Text with tracking, chevrons, 45-degree hazard bands, barcode blocks, a
single-side logo layer, half-resolution preview compositing and core+halo
emissive packing.  Fonts are passed in as paths; a missing font falls back to
``ImageFont.load_default``.  No palette, copy or canvas constant is baked in.

Run ``python -B detail_decal.py --selftest``.
'''
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont


def load_font(paths, size):
    '''First readable font in ``paths`` at ``size``; else Pillow default.'''
    for path in paths or ():
        if path and os.path.isfile(path):
            try:
                return ImageFont.truetype(path, int(size))
            except Exception:
                pass
    return ImageFont.load_default()


def tracked_text(draw, xy, text, font, fill, tracking=0.0, anchor='lt'):
    '''Draw character by character with a fixed pixel gap; returns end x.'''
    x, y = float(xy[0]), float(xy[1])
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill, anchor=anchor)
        x += font.getlength(ch) + float(tracking)
    return x


def text_width(text, font, tracking=0.0):
    '''Width of ``text`` under the same advance rule as ``tracked_text``.'''
    if not text:
        return 0.0
    return sum(font.getlength(ch) for ch in text) + float(tracking) * (len(text) - 1)


def fitted_text(draw, xy, text, font, fill, *, tracking_factor=0.055, align='left'):
    '''Cargo-style stencil line: gap proportional to the font size, aligned.'''
    if align not in ('left', 'center', 'right'):
        raise ValueError('align must be left/center/right')
    tracking = float(getattr(font, 'size', 12)) * float(tracking_factor)
    total = text_width(text, font, tracking)
    x, y = float(xy[0]), float(xy[1])
    if align == 'center':
        x -= total * 0.5
    elif align == 'right':
        x -= total
    tracked_text(draw, (x, y), text, font, fill, tracking, anchor='ls')
    return total


def chevron(draw, xy, length, half_height, width, fill, joint='curve'):
    '''One > shape; coordinates and sizes are pixels.'''
    x, y = float(xy[0]), float(xy[1])
    pts = [(x, y + half_height), (x + length, y), (x, y - half_height)]
    draw.line(pts, fill=fill, width=max(1, int(round(width))), joint=joint)


def hazard_strip(col, rect, *, period_px, yellow, black, inset_px=2.2, supersample=8):
    '''Bake a 45-degree yellow/black band into ``col`` (H,W,3 float or uint8).

    Supersampled pattern then LANCZOS down, matching the original band
    renderer.  ``period_px`` is one full on+off cycle.
    '''
    u0, v0, u1, v1 = [int(round(v)) for v in rect]
    h, w = col.shape[:2]
    u0, v0 = max(0, u0), max(0, v0)
    u1, v1 = min(w, u1), min(h, v1)
    bw, bh = u1 - u0, v1 - v0
    if bw <= 0 or bh <= 0:
        return 0
    ss = max(1, int(supersample))
    gx, gy = np.meshgrid(np.arange(bw * ss, dtype=np.float32) / ss,
                         np.arange(bh * ss, dtype=np.float32) / ss)
    pat = ((gx + gy) / max(period_px * 0.5, 1e-6)) % 2.0
    edge = np.minimum(np.minimum(gx, bw - gx), np.minimum(gy, bh - gy))
    inside = (edge >= inset_px).astype(np.float32)
    is_y = ((pat < 1.0) & (edge >= inset_px)).astype(np.float32)
    a_in = np.asarray(Image.fromarray((inside * 255).astype(np.uint8), 'L')
                      .resize((bw, bh), Image.Resampling.LANCZOS), np.float32) / 255.0
    a_y = np.asarray(Image.fromarray((is_y * 255).astype(np.uint8), 'L')
                     .resize((bw, bh), Image.Resampling.LANCZOS), np.float32) / 255.0
    sub = col[v0:v1, u0:u1]
    y = np.asarray(yellow, np.float32)
    b = np.asarray(black, np.float32)
    if sub.dtype == np.uint8:
        y, b = y * 255.0, b * 255.0
    base = b[None, None, :] * (1.0 - a_y[..., None]) + y[None, None, :] * a_y[..., None]
    sub[:] = sub * (1.0 - a_in[..., None]) + base * a_in[..., None]
    return int(a_in.size)


def hazard_indexed(rect, *, stripe_px, yellow, black):
    '''Hard-edged diagonal band tile; returns (h,w,3) uint8.'''
    u0, v0, u1, v1 = [int(round(v)) for v in rect]
    w, h = u1 - u0, v1 - v0
    if w <= 0 or h <= 0:
        raise ValueError('empty rectangle')
    uu = np.arange(u0, u1, dtype=np.float32)[None, :]
    vv = np.arange(v0, v1, dtype=np.float32)[:, None]
    t = ((uu + vv) / max(float(stripe_px), 1e-6)).astype(np.int32) % 2
    y = np.asarray(yellow, np.uint8)
    b = np.asarray(black, np.uint8)
    return np.where(t[..., None] == 0, y, b).astype(np.uint8)


def barcode_block(draw, rect, *, seed, color, bar_width=(1, 3), gap=(1, 2)):
    '''Vertical bars from a seeded RNG; deterministic for the same rect.'''
    u0, v0, u1, v1 = [int(round(v)) for v in rect]
    rng = np.random.default_rng(int(seed))
    x = u0 + 2
    while x < u1 - 3:
        bw = int(rng.integers(bar_width[0], bar_width[1] + 1))
        gp = int(rng.integers(gap[0], gap[1] + 1))
        draw.rectangle([x, v0, x + bw - 1, v1], fill=color)
        x += bw + gp


def logo_layer(size, painter, *, side=1):
    '''Painter draws a single-side mark; the other side stays transparent.

    ``painter(draw, side)`` is called once.  Use it to keep asymmetric marks
    out of the mirror pass instead of drawing both sides and cancelling one.
    '''
    if side not in (-1, 1):
        raise ValueError('side must be -1 or 1')
    img = Image.new('RGBA', (int(size[0]), int(size[1])), (0, 0, 0, 0))
    painter(ImageDraw.Draw(img), side)
    return img


def line_layer(size, alpha, rgb=(245, 245, 245)):
    '''Uniform line-visibility layer; alpha may be an array or a float 0..1.'''
    w, h = int(size[0]), int(size[1])
    arr = np.zeros((h, w, 4), np.uint8)
    arr[..., :3] = np.asarray(rgb, np.uint8)
    a = np.asarray(alpha, np.float32)
    if a.ndim == 0:
        a = np.full((h, w), float(a), np.float32)
    arr[..., 3] = np.clip(a * 255.0, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, 'RGBA')


def preview_composite(background, color, line, decal, size):
    '''Half-resolution check image: bg -> colour -> line -> decal.'''
    w, h = int(size[0]), int(size[1])
    def rs(img, mode='RGBA'):
        return img.convert(mode).resize((w, h), Image.Resampling.LANCZOS)
    bg = rs(background)
    bg = Image.alpha_composite(bg, rs(color))
    bg = Image.alpha_composite(bg, rs(line))
    bg = Image.alpha_composite(bg, rs(decal))
    return bg.convert('RGB')


def pack_emissive(core_mask, halo_mask, *, core_rgb, halo_rgb,
                  core_blur=1.2, halo_blur=4.2, halo_gain=0.65):
    '''Core + blurred halo into one RGB emissive image (uint8).'''
    def soft(mask, radius):
        if isinstance(mask, Image.Image):
            img = mask.convert('L')
        else:
            a = np.asarray(mask)
            if a.dtype != np.uint8:
                a = np.clip(a, 0, 255).astype(np.uint8)
            img = Image.fromarray(a, 'L')
        return np.asarray(img.filter(ImageFilter.GaussianBlur(radius)), np.float32) / 255.0
    c = soft(core_mask, core_blur)
    hal = soft(halo_mask, halo_blur)
    rr = np.zeros(c.shape + (3,), np.float32)
    for k in range(3):
        rr[..., k] = np.clip(hal * float(halo_rgb[k]) * halo_gain + c * float(core_rgb[k]), 0, 255)
    return rr.astype(np.uint8)


def _selftest():
    checks = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    font = ImageFont.load_default()
    img = Image.new('L', (160, 60), 0)
    dr = ImageDraw.Draw(img)
    end = tracked_text(dr, (4, 20), 'ABC', font, 255, tracking=3.0)
    check('tracked advances', end > 4 + sum(font.getlength(c) for c in 'ABC'))
    check('tracked pixels', np.asarray(img).max() > 0)
    img2 = Image.new('L', (160, 60), 0)
    dr2 = ImageDraw.Draw(img2)
    fitted_text(dr2, (80, 40), 'ABC', font, 255, align='center')
    check('fitted pixels', np.asarray(img2).max() > 0)
    img3 = Image.new('L', (80, 40), 0)
    chevron(ImageDraw.Draw(img3), (20, 20), 18, 7, 3, 255)
    check('chevron pixels', np.asarray(img3).max() > 0)

    col = np.zeros((40, 60, 3), np.float32)
    hazard_strip(col, (0, 0, 60, 40), period_px=20, yellow=(1, 0.7, 0), black=(0.1, 0.1, 0.1))
    check('hazard painted', float(col.max()) > 0.5)
    tile = hazard_indexed((0, 0, 20, 20), stripe_px=8, yellow=(200, 160, 0), black=(20, 20, 20))
    check('indexed stripes', tile.shape == (20, 20, 3) and len(np.unique(tile[..., 0])) == 2)
    im = Image.new('L', (80, 30), 0)
    barcode_block(ImageDraw.Draw(im), (0, 0, 80, 30), seed=7, color=255)
    check('barcode bars', 0 < int((np.asarray(im) > 0).sum()) < 80 * 30)
    lay = logo_layer((40, 40), lambda d, s: d.rectangle([0, 0, 15, 15], fill=(255, 255, 255, 255)), side=1)
    a = np.asarray(lay)[..., 3]
    check('logo one side', a[0, 0] > 0 and a[0, 39] == 0)
    bg = Image.new('RGBA', (20, 20), (10, 10, 10, 255))
    colim = Image.new('RGBA', (20, 20), (100, 50, 20, 0))
    prev = preview_composite(bg, colim, line_layer((20, 20), 0.5), Image.new('RGBA', (20, 20), (0, 0, 0, 0)), (20, 20))
    check('preview mode', prev.mode == 'RGB' and prev.size == (20, 20))
    em = pack_emissive(Image.new('L', (16, 16), 255), Image.new('L', (16, 16), 255),
                       core_rgb=(255, 195, 78), halo_rgb=(255, 130, 22))
    check('emissive shape', em.shape == (16, 16, 3) and em.dtype == np.uint8)
    check('emissive core', int(em[0, 0, 0]) > 200)

    ok = sum(1 for _, v in checks if v)
    for name, v in checks:
        if not v:
            print('  FAIL', name)
    print('self-test: %d/%d pass' % (ok, len(checks)))
    return ok == len(checks)


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    if '--selftest' in sys.argv:
        sys.exit(0 if _selftest() else 1)
    print(__doc__)
