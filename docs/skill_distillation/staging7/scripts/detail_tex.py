# -*- coding: utf-8 -*-
'''detail_tex.py -- geometry-aligned detail-map core.
Projector (world axes -> pixel u/v, no default canvas), SDF primitives on the
pixel grid, relief operators with a required purpose, blur / curvature fields,
and explicit RGB channel packing.  Run ``--selftest``.
'''
import math
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import detailgen
def smoothstep(x):
    '''Clamped cubic smoothstep, array in / array out.'''
    x = np.clip(np.asarray(x, np.float32), 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)
class Projector:
    '''Map a world point to pixel coordinates on one orthographic canvas.
    ``u_axis`` / ``v_axis`` are 0,1,2 for X,Y,Z.  ``u_range`` and
    ``v_range`` are the world interval that spans the full image width /
    height.  ``u_flip`` / ``v_flip`` reverse that axis.  All six arguments
    are required: there is deliberately no project canvas in this file.
    '''
    def __init__(self, *, u_axis, v_axis, u_range, v_range, size, u_flip, v_flip):
        self.u_axis = int(u_axis)
        self.v_axis = int(v_axis)
        if self.u_axis == self.v_axis:
            raise ValueError('u_axis and v_axis must differ')
        for ax in (self.u_axis, self.v_axis):
            if ax not in (0, 1, 2):
                raise ValueError('axis must be 0/1/2, got %r' % (ax,))
        self.u_range = (float(u_range[0]), float(u_range[1]))
        self.v_range = (float(v_range[0]), float(v_range[1]))
        if self.u_range[0] == self.u_range[1] or self.v_range[0] == self.v_range[1]:
            raise ValueError('projection range must be non-zero')
        self.size = (int(size[0]), int(size[1]))
        if self.size[0] <= 0 or self.size[1] <= 0:
            raise ValueError('image size must be positive')
        self.u_flip = bool(u_flip)
        self.v_flip = bool(v_flip)
    @property
    def width(self):
        return self.size[0]
    @property
    def height(self):
        return self.size[1]
    def _axis_t(self, value, rng, flip):
        t = (float(value) - rng[0]) / (rng[1] - rng[0])
        return 1.0 - t if flip else t
    def uv(self, point):
        '''World point -> (u_px, v_px).'''
        p = point
        tu = self._axis_t(p[self.u_axis], self.u_range, self.u_flip)
        tv = self._axis_t(p[self.v_axis], self.v_range, self.v_flip)
        return tu * self.size[0], tv * self.size[1]
    def uv2(self, point):
        '''Already-picked world pair (u, v) -> pixel coordinates.'''
        tu = self._axis_t(point[0], self.u_range, self.u_flip)
        tv = self._axis_t(point[1], self.v_range, self.v_flip)
        return tu * self.size[0], tv * self.size[1]
    def uvs(self, points):
        return [self.uv(p) for p in points]
    def uv2s(self, points):
        return [self.uv2(p) for p in points]
    def u_of_px(self, px):
        '''Pixel u -> world coordinate on the u axis (inverse of ``uv``).'''
        t = np.asarray(px, dtype=np.float64) / self.size[0]
        if self.u_flip:
            t = 1.0 - t
        return self.u_range[0] + t * (self.u_range[1] - self.u_range[0])
    def v_of_px(self, py):
        t = np.asarray(py, dtype=np.float64) / self.size[1]
        if self.v_flip:
            t = 1.0 - t
        return self.v_range[0] + t * (self.v_range[1] - self.v_range[0])
def window_for_uvs(projector, pts, pad, *, pairs=True):
    '''Bounding pixel window for world points, clamped to the canvas.'''
    uv = projector.uv2s(pts) if pairs else projector.uvs(pts)
    if not uv:
        raise ValueError('no points')
    us = [p[0] for p in uv]
    vs = [p[1] for p in uv]
    w, h = projector.size
    u0 = max(0, int(math.floor(min(us) - pad)))
    u1 = min(w, int(math.ceil(max(us) + pad)))
    v0 = max(0, int(math.floor(min(vs) - pad)))
    v1 = min(h, int(math.ceil(max(vs) + pad)))
    return (slice(v0, v1), slice(u0, u1))
def pixel_grid(window):
    '''(PX row, PY column) at half-pixel centres, matching the originals.'''
    v0, v1 = window[0].start, window[0].stop
    u0, u1 = window[1].start, window[1].stop
    PX = (np.arange(u0, u1, dtype=np.float32) + 0.5)[None, :]
    PY = (np.arange(v0, v1, dtype=np.float32) + 0.5)[:, None]
    return PX, PY
def polygon_sdf(px, py, pts_px):
    '''Signed distance to a simple polygon, positive inside (even-odd).'''
    px = np.asarray(px, np.float64)
    py = np.asarray(py, np.float64)
    pts = np.asarray(pts_px, dtype=np.float64)
    n = len(pts)
    if n < 3:
        raise ValueError('polygon needs at least 3 points')
    d2 = np.full(px.shape, 1e18, np.float64)
    inside = np.zeros(px.shape, bool)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        dx, dy = x1 - x0, y1 - y0
        inv = 1.0 / max(dx * dx + dy * dy, 1e-12)
        t = np.clip(((px - x0) * dx + (py - y0) * dy) * inv, 0.0, 1.0)
        qx = x0 + t * dx
        qy = y0 + t * dy
        d2 = np.minimum(d2, (px - qx) ** 2 + (py - qy) ** 2)
        if abs(dy) > 1e-9:
            cross = ((y0 > py) != (y1 > py)) & (px < (x1 - x0) * (py - y0) / dy + x0)
            inside ^= cross
    d = np.sqrt(d2)
    return np.where(inside, d, -d).astype(np.float32)
def segment_distance(px, py, pts_px):
    '''Distance to an open polyline (minimum over its segments).'''
    px = np.asarray(px, np.float32)
    py = np.asarray(py, np.float32)
    pts = list(pts_px)
    d = np.full(px.shape, 1e18, np.float32)
    for p0, p1 in zip(pts[:-1], pts[1:]):
        x0, y0 = p0
        x1, y1 = p1
        dx, dy = x1 - x0, y1 - y0
        inv = 1.0 / max(dx * dx + dy * dy, 1e-12)
        t = np.clip(((px - x0) * dx + (py - y0) * dy) * inv, 0, 1)
        d = np.minimum(d, np.hypot(px - (x0 + t * dx), py - (y0 + t * dy)))
    return d
def oriented_box_sdf(px, py, *, center, half_u, half_v, deg, v_up=True):
    '''Signed distance to a rotated box on the pixel grid.
    ``center`` is in pixel units.  With ``v_up`` the vertical difference is
    taken upwards (same convention as the original side-map renderer); set
    it False for a conventional top-down pixel frame.
    '''
    cu, cv = float(center[0]), float(center[1])
    t = math.radians(float(deg))
    c, s = math.cos(t), math.sin(t)
    du = np.asarray(px, np.float32) - cu
    dv = (cv - np.asarray(py, np.float32)) if v_up else (np.asarray(py, np.float32) - cv)
    a = du * c + dv * s
    b = -du * s + dv * c
    qx = np.abs(a) - float(half_u)
    qy = np.abs(b) - float(half_v)
    return np.hypot(np.maximum(qx, 0.0), np.maximum(qy, 0.0)) + np.minimum(np.maximum(qx, qy), 0.0)
def polygon_mask(projector, window, pts, blur=2.0):
    '''Soft filled polygon mask inside ``window`` as float 0..1.'''
    v0, v1 = window[0].start, window[0].stop
    u0, u1 = window[1].start, window[1].stop
    img = Image.new('L', (u1 - u0, v1 - v0), 0)
    dr = ImageDraw.Draw(img)
    dr.polygon([(u - u0, v - v0) for u, v in projector.uv2s(pts)], fill=255)
    if blur > 0:
        img = img.filter(ImageFilter.GaussianBlur(blur))
    return np.asarray(img, dtype=np.float32) / 255.0
def _require(h, ao, curv, purpose):
    detailgen.check_purpose(purpose)
    for name, arr in (('height', h), ('ao', ao), ('curv', curv)):
        if arr.shape != h.shape:
            raise ValueError('%s shape differs from height' % name)
def relief_groove(h, ao, curv, projector, pts, *, purpose, half_px, depth,
                  taper, ao_k, curv_k, pad=26):
    '''Cut an open groove along a polyline; updates height / AO / curvature.'''
    _require(h, ao, curv, purpose)
    ws = window_for_uvs(projector, pts, pad)
    PX, PY = pixel_grid(ws)
    d = segment_distance(PX, PY, projector.uv2s(pts))
    prof = smoothstep((half_px + taper - d) / taper)
    base = h[ws]
    h[ws] = np.minimum(base, base * (1.0 - prof) - depth * prof)
    near = np.clip((half_px + 26.0 - d) / 26.0, 0.0, 1.0)
    ao[ws] = np.minimum(ao[ws], 1.0 - ao_k * prof - 0.16 * near)
    curv[ws] = np.maximum(curv[ws], curv_k * prof)
    return {'purpose': purpose, 'op': 'groove'}
def relief_slot(h, ao, curv, projector, y0, y1, z, *, purpose, half_px,
                depth, fade, ao_k, curv_k):
    '''Straight slot with a fade at both ends; coordinates are world (u, v).'''
    _require(h, ao, curv, purpose)
    ws = window_for_uvs(projector, [(y0 - fade, z - 0.02), (y1 + fade, z + 0.02)], 26)
    PX, PY = pixel_grid(ws)
    d = segment_distance(PX, PY, projector.uv2s([(y0, z), (y1, z)]))
    prof = smoothstep((half_px + 2.4 - d) / 2.4)
    uw = projector.u_range[0] + PX * ((projector.u_range[1] - projector.u_range[0]) / projector.width)
    if projector.u_flip:
        uw = projector.u_range[0] + projector.u_range[1] - uw
    prof = prof * smoothstep((uw - y0) / fade) * smoothstep((y1 - uw) / fade)
    base = h[ws]
    h[ws] = np.minimum(base, base * (1.0 - prof) - depth * prof)
    ao[ws] = np.minimum(ao[ws], 1.0 - ao_k * prof - 0.14 * np.clip((half_px + 18.0 - d) / 18.0, 0.0, 1.0))
    curv[ws] = np.maximum(curv[ws], curv_k * prof)
    return {'purpose': purpose, 'op': 'slot'}
def relief_louver(h, ao, curv, projector, center, *, purpose, half_u, half_v,
                  depth, lip):
    '''One 45-degree louvre opening, seen as a rotated box SDF.'''
    _require(h, ao, curv, purpose)
    du = abs(half_u) / max(projector.width, 1) * (projector.u_range[1] - projector.u_range[0])
    dv = abs(half_v) / max(projector.height, 1) * (projector.v_range[1] - projector.v_range[0])
    half_h = max(du, dv, 1e-6)
    ws = window_for_uvs(projector, [(center[0] - half_h, center[1] - half_h),
                                    (center[0] + half_h, center[1] + half_h)], 30)
    PX, PY = pixel_grid(ws)
    cuv = projector.uv2(center)
    d = oriented_box_sdf(PX, PY, center=cuv, half_u=half_u, half_v=half_v, deg=45.0)
    prof = smoothstep((2.6 - d) / 2.6)
    ring = np.clip(smoothstep((3.4 - d) / 2.0) - smoothstep((-1.4 - d) / 2.0), 0.0, 1.0)
    base = h[ws]
    h[ws] = np.minimum(base, base + (-depth - base) * prof + lip * ring)
    ao[ws] = np.minimum(ao[ws], 1.0 - 0.64 * prof - 0.10 * ring)
    curv[ws] = np.maximum(curv[ws], 0.98 * prof)
    return {'purpose': purpose, 'op': 'louver'}
def relief_rivet(h, ao, curv, projector, center, *, purpose, r_px, depth):
    '''Countersunk rivet: shallow dish with a raised lip ring.'''
    _require(h, ao, curv, purpose)
    rng = abs(r_px) / max(projector.width, 1) * (projector.u_range[1] - projector.u_range[0])
    ws = window_for_uvs(projector, [(center[0] - rng, center[1] - rng),
                                    (center[0] + rng, center[1] + rng)], 26)
    PX, PY = pixel_grid(ws)
    cu, cv = projector.uv2(center)
    d = np.hypot(PX - cu, PY - cv)
    prof = smoothstep((r_px - d) / 1.8)
    ring = np.clip(smoothstep((r_px + 2.8 - d) / 2.2) - smoothstep((r_px - 0.8 - d) / 2.2), 0.0, 1.0)
    h[ws] = h[ws] - depth * prof + 5.0 * ring
    ao[ws] = np.minimum(ao[ws], 1.0 - 0.42 * prof)
    curv[ws] = np.maximum(curv[ws], 0.45 * prof)
    return {'purpose': purpose, 'op': 'rivet'}
def relief_pad(h, ao, curv, projector, pts, *, purpose, height, blur=2.2):
    '''Raise a polygon pad; the silhouette edge feeds a weak AO line.'''
    _require(h, ao, curv, purpose)
    ws = window_for_uvs(projector, pts, 16)
    m = polygon_mask(projector, ws, pts, blur)
    h[ws] = h[ws] * (1.0 - m) + height * m
    edge = np.clip(m * (1.0 - m) * 4.0, 0.0, 1.0)
    ao[ws] = np.minimum(ao[ws], 1.0 - 0.04 * edge)
    return {'purpose': purpose, 'op': 'pad'}
def gaussian_soft(mask, radius):
    '''Gaussian-blurred 0..1 field from a mask image or an 8-bit array.'''
    if isinstance(mask, Image.Image):
        img = mask
    else:
        a = np.asarray(mask)
        if a.dtype != np.uint8:
            a = np.clip(a, 0, 255).astype(np.uint8)
        img = Image.fromarray(a)
    return np.asarray(img.filter(ImageFilter.GaussianBlur(radius)), np.float32) / 255.0
def binomial_blur5(a):
    '''Separable 5-tap binomial blur with the original edge handling.'''
    a = np.asarray(a, np.float32)
    k = (0.0625, 0.25, 0.375, 0.25, 0.0625)
    tmp = np.empty_like(a)
    tmp[:, 2:-2] = (k[0] * a[:, :-4] + k[1] * a[:, 1:-3] + k[2] * a[:, 2:-2]
                    + k[3] * a[:, 3:-1] + k[4] * a[:, 4:])
    tmp[:, :2] = a[:, :2]
    tmp[:, -2:] = a[:, -2:]
    out = np.empty_like(a)
    out[2:-2, :] = (k[0] * tmp[:-4, :] + k[1] * tmp[1:-3, :] + k[2] * tmp[2:-2, :]
                    + k[3] * tmp[3:-1, :] + k[4] * tmp[4:, :])
    out[:2, :] = tmp[:2, :]
    out[-2:, :] = tmp[-2:, :]
    return out
def curvature_from_height(height, gain=4.2, hi=205.0):
    '''Positive Laplacian only: flat stays neutral, convex lips light up.'''
    hb = np.asarray(height, np.float32)
    lap = np.zeros_like(hb)
    lap[1:-1, 1:-1] = (4.0 * hb[1:-1, 1:-1] - hb[:-2, 1:-1] - hb[2:, 1:-1]
                       - hb[1:-1, :-2] - hb[1:-1, 2:])
    return np.clip(np.maximum(0.0, lap) * gain, 0.0, hi)
def two_scale_difference(narrow, wide, gain=1.0, lo=0.0, hi=1.0):
    '''Wide blur minus narrow blur, clipped -- the lip / bevel read.'''
    return np.clip((np.asarray(wide) - np.asarray(narrow)) * gain, lo, hi)
def curvature_band(field, threshold, lo, hi):
    '''Zero below threshold, then clamp into a readable band.'''
    f = np.asarray(field, np.float32)
    return np.where(f >= threshold, np.clip(f, lo, hi), 0.0)
class Channel:
    '''One 8-bit channel: optional field clamp, scale, offset, output clamp.'''
    def __init__(self, *, scale, offset=0.0, lo=0.0, hi=255.0,
                 field_lo=None, field_hi=None, rounding='trunc'):
        if rounding not in ('trunc', 'round'):
            raise ValueError('rounding must be trunc or round')
        self.scale = float(scale)
        self.offset = float(offset)
        self.lo = float(lo)
        self.hi = float(hi)
        self.field_lo = field_lo
        self.field_hi = field_hi
        self.rounding = rounding
    def __call__(self, field):
        v = np.asarray(field, np.float32)
        if self.field_lo is not None:
            v = np.maximum(v, self.field_lo)
        if self.field_hi is not None:
            v = np.minimum(v, self.field_hi)
        v = np.clip(v * self.scale + self.offset, self.lo, self.hi)
        if self.rounding == 'round':
            return np.rint(v).astype(np.uint8)
        return v.astype(np.uint8)
def compose_rgb(r, g, b):
    '''Stack three already-quantised channels into an RGB uint8 array.'''
    r = np.asarray(r, np.uint8)
    g = np.asarray(g, np.uint8)
    b = np.asarray(b, np.uint8)
    if r.shape != g.shape or r.shape != b.shape:
        raise ValueError('channel shapes differ')
    out = np.empty(r.shape + (3,), np.uint8)
    out[..., 0] = r
    out[..., 1] = g
    out[..., 2] = b
    return out
def _selftest():
    checks = []
    def check(name, cond):
        checks.append((name, bool(cond)))
    pj = Projector(u_axis=1, v_axis=0, u_range=(-2.0, 2.0), v_range=(-1.0, 1.0),
                   size=(100, 50), u_flip=False, v_flip=False)
    check('corner ll', pj.uv((-1.0, -2.0, 0.0)) == (0.0, 0.0))
    check('corner ur', pj.uv((1.0, 2.0, 0.0)) == (100.0, 50.0))
    pjf = Projector(u_axis=1, v_axis=2, u_range=(-2.0, 2.0), v_range=(0.0, 4.0),
                    size=(100, 50), u_flip=False, v_flip=True)
    check('v flip', pjf.uv((0.0, 2.0, 0.0)) == (100.0, 50.0))
    check('u roundtrip', abs(float(pjf.u_of_px(37.5)) - (-0.5)) < 1e-9)
    yy, xx = np.mgrid[0:20, 0:20]
    sq = [(5.0, 5.0), (15.0, 5.0), (15.0, 15.0), (5.0, 15.0)]
    sd = polygon_sdf(xx + 0.5, yy + 0.5, sq)
    check('sdf inside', sd[10, 10] > 4.0)
    check('sdf outside', sd[0, 0] < -5.0)
    check('sdf edge', abs(float(sd[5, 10])) < 0.6)
    seg = segment_distance(xx + 0.5, yy + 0.5, [(0.0, 0.0), (10.0, 0.0)])
    check('seg end', abs(float(seg[0, 0]) - 0.5) < 1e-5)
    check('seg far', seg[10, 19] > 9.0)
    ob = oriented_box_sdf(xx + 0.5, yy + 0.5, center=(10.0, 10.0),
                          half_u=3.0, half_v=1.0, deg=0.0, v_up=False)
    check('obox inside', ob[10, 10] < 0.0)
    check('obox outside', ob[0, 0] > 0.0)
    h = np.full((40, 40), 0.5, np.float32)
    ao = np.ones((40, 40), np.float32)
    cv = np.zeros((40, 40), np.float32)
    pj2 = Projector(u_axis=1, v_axis=2, u_range=(-2.0, 2.0), v_range=(-2.0, 2.0),
                    size=(40, 40), u_flip=False, v_flip=True)
    relief_groove(h, ao, cv, pj2, [(-1.0, 0.0), (1.0, 0.0)], purpose='vent',
                  half_px=2.0, depth=0.2, taper=2.0, ao_k=0.5, curv_k=0.6)
    check('groove centre', h[20, 20] < 0.45)
    check('groove corner', abs(float(h[0, 0]) - 0.5) < 1e-6)
    check('groove curv', cv[20, 20] > 0.3)
    h2 = np.full((40, 40), 0.5, np.float32)
    ao2 = np.ones((40, 40), np.float32)
    cv2 = np.zeros((40, 40), np.float32)
    try:
        relief_groove(h2, ao2, cv2, pj2, [(-1.0, 0.0), (1.0, 0.0)],
                      half_px=2.0, depth=0.2, taper=2.0, ao_k=0.5, curv_k=0.6)
        check('purpose required', False)
    except (TypeError, ValueError):
        check('purpose required', True)
    m = np.zeros((32, 32), np.uint8)
    m[8:24, 8:24] = 255
    s1 = gaussian_soft(m, 1.5)
    s2 = gaussian_soft(m, 5.0)
    check('blur range', 0.0 <= float(s1.min()) and float(s2.max()) <= 1.0)
    check('blur wide softer', float(s2[0, 0]) > float(s1[0, 0]))
    lip = two_scale_difference(s1, s2, gain=2.0)
    check('lip range', float(lip.min()) >= 0.0 and float(lip.max()) <= 1.0)
    cur = curvature_from_height(np.pad(np.ones((4, 4)), 1))
    check('curv flat', float(np.abs(cur[2:-2, 2:-2]).max()) < 1e-6)
    ch = Channel(scale=255.0, lo=0.0, hi=255.0, rounding='round')
    arr = ch(np.array([[-1.0, 0.0], [1.0, 2.0]], np.float32))
    check('channel clip', arr.tolist() == [[0, 0], [255, 255]])
    rgb = compose_rgb(arr, arr, arr)
    check('rgb shape', rgb.shape == (2, 2, 3) and rgb.dtype == np.uint8)
    band = curvature_band(np.array([0.1, 0.5], np.float32), 0.3, 0.38, 0.84)
    check('curv band', band.tolist() == [0.0, 0.5])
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