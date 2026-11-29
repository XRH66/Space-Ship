# -*- coding: utf-8 -*-
"""
tools/gen_env_textures.py
生成三套电影级背景所需的定制高分辨率贴图（写入 build/textures/env/）：
  1. env_space_starfield_4k.png   (4096x2048 真实倾斜银道面 + 暗尘埃带 + 幂律黑体星等星场)
  2. env_planet_gas_giant_4k.png  (4096x2048 卡西尼风格气态巨行星纬向急流云带 + 反气旋风暴眼)
  3. env_planet_rings_2k.png      (2048x64   140+ 细密冰晶环带 + 卡西尼缝隙与恩克缝隙 RGBA)
  4. env_storm_sky_4k.png         (4096x2048 外星平流层冷青暮光天顶 + 高空卷云丝)
全部基于三维单位球面坐标或非周期物理分布计算，杜绝极点畸变与平铺重复感。
"""
import math
import os
import time
import numpy as np
from PIL import Image, ImageFilter

OUT_DIR = r"X:\General-Project\Space-Ship\build\textures\env"


def _hash_noise_3d(x, y, z, seed=0):
    """Fast smooth value noise on 3D coords (trilinear interpolation, zero polar seams)."""
    xi = np.floor(x).astype(np.int32)
    yi = np.floor(y).astype(np.int32)
    zi = np.floor(z).astype(np.int32)
    xf = x - xi
    yf = y - yi
    zf = z - zi
    u = xf * xf * (3.0 - 2.0 * xf)
    v = yf * yf * (3.0 - 2.0 * yf)
    w = zf * zf * (3.0 - 2.0 * zf)

    def h(ix, iy, iz):
        with np.errstate(over="ignore"):
            n = (
                ix.astype(np.uint32) * np.uint32(374761393)
                + iy.astype(np.uint32) * np.uint32(668265263)
                + iz.astype(np.uint32) * np.uint32(2147483647)
                + np.uint32((seed * 1597334677) & 0xFFFFFFFF)
            )
            n = (n ^ (n >> np.uint32(13))) * np.uint32(1274126177)
            n = n ^ (n >> np.uint32(16))
        return (n & np.uint32(0xFFFFFF)).astype(np.float32) / float(0x1000000)

    c000 = h(xi, yi, zi)
    c100 = h(xi + 1, yi, zi)
    c010 = h(xi, yi + 1, zi)
    c110 = h(xi + 1, yi + 1, zi)
    c001 = h(xi, yi, zi + 1)
    c101 = h(xi + 1, yi, zi + 1)
    c011 = h(xi, yi + 1, zi + 1)
    c111 = h(xi + 1, yi + 1, zi + 1)

    c00 = c000 * (1.0 - u) + c100 * u
    c10 = c010 * (1.0 - u) + c110 * u
    c01 = c001 * (1.0 - u) + c101 * u
    c11 = c011 * (1.0 - u) + c111 * u
    c0 = c00 * (1.0 - v) + c10 * v
    c1 = c01 * (1.0 - v) + c11 * v
    return c0 * (1.0 - w) + c1 * w


def fbm_3d(x, y, z, octaves=5, lacunarity=2.15, gain=0.52, seed=11):
    val = np.zeros_like(x, dtype=np.float32)
    amp = 0.5
    freq = 1.0
    norm = 0.0
    for i in range(octaves):
        val += amp * _hash_noise_3d(x * freq, y * freq, z * freq, seed=seed + i * 37)
        norm += amp
        freq *= lacunarity
        amp *= gain
    return val / max(norm, 1e-6)


def sphere_dirs(w, h):
    u = (np.arange(w, dtype=np.float32) + 0.5) / w
    v = (np.arange(h, dtype=np.float32) + 0.5) / h
    lon = (u - 0.5) * (2.0 * math.pi)
    lat = (0.5 - v) * math.pi  # +pi/2 at top, -pi/2 at bottom
    clat = np.cos(lat)[:, None]
    slat = np.sin(lat)[:, None]
    clon = np.cos(lon)[None, :]
    slon = np.sin(lon)[None, :]
    dx = clat * clon
    dy = clat * slon
    dz = np.broadcast_to(slat, (h, w)).copy()
    return dx, dy, dz


def gen_space_starfield():
    """4096x2048 equirectangular realistic galactic sky dome."""
    t0 = time.time()
    W, H = 4096, 2048
    # Compute smooth nebula & galactic dust at 1024x512 then bicubic upsample (smooth & fast!)
    sw, sh = 1024, 512
    dx, dy, dz = sphere_dirs(sw, sh)

    # Tilted galactic plane normal (inclined ~34 deg for dramatic diagonal sweep)
    gn = np.array([0.36, -0.44, 0.822], dtype=np.float32)
    gn /= np.linalg.norm(gn)
    g_lat = dx * gn[0] + dy * gn[1] + dz * gn[2]  # [-1, 1]
    band = np.exp(-((g_lat / 0.24) ** 2)).astype(np.float32)
    band_wide = np.exp(-((g_lat / 0.52) ** 2)).astype(np.float32)

    # Domain-warped wispy nebula filaments (non-repetitive multi-scale warp)
    wx = fbm_3d(dx * 2.4 + 3.1, dy * 2.4 - 1.7, dz * 2.4 + 0.9, octaves=4, seed=101)
    wy = fbm_3d(dx * 2.4 - 2.3, dy * 2.4 + 4.2, dz * 2.4 - 1.4, octaves=4, seed=202)
    wz = fbm_3d(dx * 2.4 + 1.5, dy * 2.4 + 0.6, dz * 2.4 + 3.8, octaves=4, seed=303)

    wisps = fbm_3d(
        dx * 3.8 + (wx - 0.5) * 2.4,
        dy * 3.8 + (wy - 0.5) * 2.4,
        dz * 3.8 + (wz - 0.5) * 2.4,
        octaves=5, seed=404,
    )
    # Dark molecular dust rift slicing through the Milky Way core
    dust_raw = fbm_3d(
        dx * 5.2 + (wy - 0.5) * 1.9,
        dy * 5.2 - (wz - 0.5) * 1.9,
        dz * 5.2 + (wx - 0.5) * 1.9,
        octaves=5, seed=505,
    )
    dust_rift = np.clip((dust_raw - 0.44) * 3.2, 0.0, 1.0) * np.exp(-((g_lat / 0.13) ** 2))
    dust_att = 1.0 - 0.78 * dust_rift

    # Rich astronomical depth: deep pitch-black dust rifts vs subtle smoky-indigo & warm-dust star-cloud patches!
    glow_cool = np.clip((wisps - 0.36) * 2.1, 0.0, 1.0) ** 1.45 * band_wide * dust_att
    glow_core = np.clip((wisps - 0.45) * 2.5, 0.0, 1.0) ** 1.75 * band * dust_att
    # Large-scale dark-void vs subtle star-cloud pockets across entire sky (so sky isn't uniform black!)
    sky_mottle = fbm_3d(dx * 1.8 - 1.2, dy * 1.8 + 2.7, dz * 1.8 - 0.8, octaves=4, seed=611)
    sky_pockets = np.clip((sky_mottle - 0.42) * 2.4, 0.0, 1.0) ** 1.6 * dust_att

    r = 0.002 + sky_pockets * 0.016 + glow_cool * 0.048 + glow_core * 0.115
    g = 0.004 + sky_pockets * 0.026 + glow_cool * 0.082 + glow_core * 0.110
    b = 0.009 + sky_pockets * 0.048 + glow_cool * 0.145 + glow_core * 0.140

    # Upsample smooth background to 4096x2048
    bg_small = np.stack([r, g, b], axis=-1)
    bg_small_u8 = np.clip(bg_small * 255.0, 0, 255).astype(np.uint8)
    bg_img = Image.fromarray(bg_small_u8, mode="RGB").resize((W, H), Image.Resampling.BICUBIC)
    canvas = np.asarray(bg_img, dtype=np.float32) / 255.0

    # Add 32,000 physically distributed multi-tier stars with spatial clustering (bright/dim zones!)
    rng = np.random.default_rng(20261129)
    n_stars = 32000
    n_gal = int(n_stars * 0.58)
    n_clust = int(n_stars * 0.17)
    n_iso = n_stars - n_gal - n_clust

    ref = np.array([0.0, 0.0, 1.0], dtype=np.float32)
    t1 = np.cross(gn, ref); t1 /= np.linalg.norm(t1)
    t2 = np.cross(gn, t1)

    ang_g = rng.uniform(0, 2 * math.pi, n_gal).astype(np.float32)
    lat_g = rng.normal(0.0, 0.20, n_gal).clip(-1.45, 1.45).astype(np.float32)
    cg = np.cos(lat_g)
    dirs_g = (
        (cg * np.cos(ang_g))[:, None] * t1[None, :]
        + (cg * np.sin(ang_g))[:, None] * t2[None, :]
        + np.sin(lat_g)[:, None] * gn[None, :]
    )

    # 18 open star clusters scattered organically so some patches sparkle densely while dust rifts stay dark!
    n_centers = 18
    cz = rng.uniform(-0.85, 0.85, n_centers).astype(np.float32)
    ca = rng.uniform(0, 2 * math.pi, n_centers).astype(np.float32)
    cr_c = np.sqrt(np.maximum(0.0, 1.0 - cz * cz))
    centers = np.stack([cr_c * np.cos(ca), cr_c * np.sin(ca), cz], axis=-1)
    cid = rng.integers(0, n_centers, n_clust)
    dirs_c = centers[cid] + rng.normal(0.0, 0.075, (n_clust, 3)).astype(np.float32)
    dirs_c /= np.linalg.norm(dirs_c, axis=1, keepdims=True)

    z_i = rng.uniform(-1.0, 1.0, n_iso).astype(np.float32)
    a_i = rng.uniform(0, 2 * math.pi, n_iso).astype(np.float32)
    r_i = np.sqrt(np.maximum(0.0, 1.0 - z_i * z_i))
    dirs_i = np.stack([r_i * np.cos(a_i), r_i * np.sin(a_i), z_i], axis=-1)

    dirs = np.concatenate([dirs_g, dirs_c, dirs_i], axis=0)
    lons = np.arctan2(dirs[:, 1], dirs[:, 0])
    lats = np.arcsin(np.clip(dirs[:, 2], -1.0, 1.0))
    px = ((lons / (2.0 * math.pi) + 0.5) * W).astype(np.int32) % W
    py = ((0.5 - lats / math.pi) * H).astype(np.int32).clip(1, H - 2)

    # Wide multi-tier magnitude range (many subtle faint stars + clear medium stars + vivid hero stars)
    u_mag = rng.uniform(0.0, 1.0, n_stars).astype(np.float32)
    bri = (0.10 + 0.90 * (u_mag ** 3.8))

    palette = np.array([
        [0.64, 0.80, 1.00],  # O/B ice-blue
        [0.86, 0.93, 1.00],  # A cool white
        [1.00, 0.98, 0.94],  # F pure white
        [1.00, 0.90, 0.72],  # G warm gold
        [1.00, 0.74, 0.52],  # K/M warm amber
    ], dtype=np.float32)
    cls_idx = rng.choice(len(palette), size=n_stars, p=[0.24, 0.28, 0.22, 0.16, 0.10])
    cols = palette[cls_idx] * bri[:, None]

    np.add.at(canvas, (py, px), cols)
    med = bri > 0.28
    for dy_o, dx_o, wgt in [(-1, 0, 0.40), (1, 0, 0.40), (0, -1, 0.40), (0, 1, 0.40),
                             (-1, -1, 0.18), (1, 1, 0.18), (-1, 1, 0.18), (1, -1, 0.18)]:
        np.add.at(canvas, ((py[med] + dy_o).clip(0, H - 1), (px[med] + dx_o) % W), cols[med] * wgt)

    hero_idx = np.where(bri > 0.76)[0][:60]
    for i in hero_idx:
        cx, cy = int(px[i]), int(py[i])
        c = cols[i]
        for rad in range(1, 8):
            att = math.exp(-rad * 0.52) * 0.55
            canvas[max(0, cy - rad), cx] += c * att
            canvas[min(H - 1, cy + rad), cx] += c * att
            canvas[cy, (cx - rad) % W] += c * att
            canvas[cy, (cx + rad) % W] += c * att

    out_path = os.path.join(OUT_DIR, "env_space_starfield_4k.png")
    Image.fromarray(np.clip(canvas * 255.0, 0, 255).astype(np.uint8), mode="RGB").save(out_path, optimize=False)
    print(f"Saved {out_path} ({time.time()-t0:.2f}s)")


def gen_gas_giant_planet():
    """4096x2048 authentic Cassini Saturn banded zonal-jet atmosphere (muted champagne/ochre/taupe + polar blue-slate)."""
    t0 = time.time()
    W, H = 2048, 1024
    dx, dy, dz = sphere_dirs(W, H)

    # Multi-scale horizontal zonal jet shear + Kelvin-Helmholtz fluid eddies
    shear1 = fbm_3d(dx * 3.2, dy * 3.2, dz * 13.0, octaves=5, seed=711)
    shear2 = fbm_3d(dx * 7.8 + shear1 * 1.5, dy * 7.8 - shear1 * 1.5, dz * 26.0 + shear1 * 0.7, octaves=5, seed=712)
    fine_eddy = fbm_3d(dx * 16.0 + shear2 * 1.3, dy * 16.0 + shear1 * 1.3, dz * 42.0, octaves=4, seed=713)

    # Warped latitude for non-uniform Saturnian jet belts (subtle fluid waviness, zero repetitive stripes!)
    lat_w = dz + (shear1 - 0.5) * 0.085 + (shear2 - 0.5) * 0.036 + (fine_eddy - 0.5) * 0.014

    # Rich multi-frequency asymmetric Saturn zonal belts (equatorial bright cream band + mid-lat ochre/taupe belts)
    eq_bright = np.exp(-((lat_w / 0.16) ** 2)) * 0.24
    band_sig = (
        0.46
        + eq_bright
        + 0.20 * np.sin(lat_w * 19.0 + 0.5)
        + 0.13 * np.cos(lat_w * 37.0 - 1.1)
        + 0.09 * np.sin(lat_w * 68.0 + shear2 * 3.4)
        + 0.06 * np.cos(lat_w * 118.0 + fine_eddy * 4.2)
    )
    band_sig = np.clip(band_sig, 0.0, 1.0)

    # Authentic Saturn dark slate-teal polar hood (Cassini northern hexagon region tone)
    polar = np.clip((np.abs(dz) - 0.64) / 0.36, 0.0, 1.0) ** 1.4

    # Authentic muted Cassini Saturn palette (harmonizes seamlessly with warm-gold/orange industrial starship!)
    p0 = np.array([0.24, 0.20, 0.16], dtype=np.float32)  # Deep dusty umber-taupe belt
    p1 = np.array([0.46, 0.39, 0.30], dtype=np.float32)  # Muted ochre-tan mid-latitude band
    p2 = np.array([0.66, 0.59, 0.46], dtype=np.float32)  # Classic Saturn pale butterscotch/champagne zone
    p3 = np.array([0.78, 0.72, 0.60], dtype=np.float32)  # Bright equatorial ammonia cream cloud top
    p_pole = np.array([0.16, 0.21, 0.25], dtype=np.float32)  # Muted polar slate-blue vortex

    img = np.zeros((H, W, 3), dtype=np.float32)
    for c in range(3):
        t = band_sig
        col = np.where(
            t < 0.32,
            p0[c] + (p1[c] - p0[c]) * (t / 0.32),
            np.where(
                t < 0.70,
                p1[c] + (p2[c] - p1[c]) * ((t - 0.32) / 0.38),
                p2[c] + (p3[c] - p2[c]) * ((t - 0.70) / 0.30),
            ),
        )
        col = col * (1.0 - 0.72 * polar) + p_pole[c] * (0.72 * polar)
        img[:, :, c] = col

    # Add 4 subtle asymmetric Saturnian storm eddies / dragon-storm ovals along mid-latitudes
    u_g = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    v_g = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    for su, sv, rx, ry, scol in [
        (0.28, 0.36, 0.048, 0.020, np.array([0.82, 0.76, 0.66])),
        (0.54, 0.44, 0.036, 0.016, np.array([0.34, 0.27, 0.21])),
        (0.72, 0.32, 0.030, 0.014, np.array([0.74, 0.66, 0.54])),
        (0.16, 0.60, 0.042, 0.018, np.array([0.30, 0.26, 0.22])),
    ]:
        du = ((u_g - su + 0.5) % 1.0 - 0.5) / rx
        dv = (v_g - sv) / ry
        r2 = du * du + dv * dv
        eye = np.exp(-r2 * 1.9) * (0.72 + 0.28 * np.sin(np.sqrt(r2 + 1e-4) * 10.0 + fine_eddy * 3.5))
        for c in range(3):
            img[:, :, c] = img[:, :, c] * (1.0 - 0.62 * eye) + scol[c] * (0.62 * eye)

    # Crisp wispy cloud turbulence texture
    img *= (0.88 + 0.22 * fine_eddy)[:, :, None]
    out_img = Image.fromarray(np.clip(img * 255.0, 0, 255).astype(np.uint8), mode="RGB").resize(
        (4096, 2048), Image.Resampling.BICUBIC
    )
    out_path = os.path.join(OUT_DIR, "env_planet_gas_giant_4k.png")
    out_img.save(out_path, optimize=False)
    print(f"Saved Saturn {out_path} ({time.time()-t0:.2f}s)")


def gen_planet_rings():
    """2048x64 authentic Cassini Saturnian icy champagne-silver radial rings with sharp Cassini & Encke gaps (RGBA)."""
    t0 = time.time()
    W, H = 2048, 64
    r = np.linspace(0.0, 1.0, W, dtype=np.float32)

    rng = np.random.default_rng(4209)
    alpha = np.zeros(W, dtype=np.float32)
    # C-ring (faint smoky inner crepe ring 0.05..0.24)
    c_mask = np.clip((r - 0.04) / 0.03, 0, 1) * np.clip((0.24 - r) / 0.02, 0, 1)
    alpha += c_mask * (0.20 + 0.09 * np.sin(r * 240.0) + 0.06 * np.cos(r * 580.0))
    # B-ring (dense bright icy-champagne main ring 0.24..0.60)
    b_mask = np.clip((r - 0.235) / 0.018, 0, 1) * np.clip((0.605 - r) / 0.012, 0, 1)
    alpha += b_mask * (0.76 + 0.14 * np.sin(r * 165.0) + 0.11 * np.cos(r * 440.0) + 0.09 * np.sin(r * 1050.0))
    # Cassini Division (0.605..0.678 -> sharp dark gap!)
    # A-ring (clean luminous silver-tan outer ring 0.678..0.93)
    a_mask = np.clip((r - 0.675) / 0.012, 0, 1) * np.clip((0.935 - r) / 0.018, 0, 1)
    alpha += a_mask * (0.56 + 0.15 * np.cos(r * 210.0) + 0.10 * np.sin(r * 660.0))
    # Encke gap sharp slit at 0.875 + Keeler gap near 0.922
    alpha *= (1.0 - 0.95 * np.exp(-((r - 0.875) / 0.007) ** 2))
    alpha *= (1.0 - 0.85 * np.exp(-((r - 0.922) / 0.004) ** 2))
    # Thin outer F-ring filament at 0.968
    alpha += 0.42 * np.exp(-((r - 0.968) / 0.0045) ** 2)

    # Fine stochastic micro-ringlet variation
    micro = np.convolve(rng.uniform(-0.14, 0.14, W + 4), np.ones(5) / 5.0, mode="valid")
    alpha = np.clip(alpha + micro * (alpha > 0.05), 0.0, 0.94)

    # Authentic Saturn ring tint: warm icy champagne in B-ring, cooler silver-beige in A-ring, smoky slate in C-ring
    warm = 0.5 + 0.5 * np.sin(r * 44.0 + 0.8)
    cr = (0.58 + 0.24 * b_mask + 0.12 * a_mask + 0.10 * warm - 0.18 * c_mask).clip(0, 1)
    cg = (0.54 + 0.22 * b_mask + 0.13 * a_mask + 0.08 * warm - 0.16 * c_mask).clip(0, 1)
    cb = (0.48 + 0.16 * b_mask + 0.16 * a_mask + 0.04 * (1.0 - warm) - 0.10 * c_mask).clip(0, 1)

    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    rgba[:, :, 0] = (cr * 255.0).astype(np.uint8)[None, :]
    rgba[:, :, 1] = (cg * 255.0).astype(np.uint8)[None, :]
    rgba[:, :, 2] = (cb * 255.0).astype(np.uint8)[None, :]
    rgba[:, :, 3] = (alpha * 255.0).astype(np.uint8)[None, :]

    out_path = os.path.join(OUT_DIR, "env_planet_rings_2k.png")
    Image.fromarray(rgba, mode="RGBA").save(out_path, optimize=False)
    print(f"Saved Saturn rings {out_path} ({time.time()-t0:.2f}s)")


def gen_storm_sky():
    """4096x2048 high-altitude alien gas-giant twilight stratosphere with wispy cirrus streaks."""
    t0 = time.time()
    sw, sh = 1024, 512
    dx, dy, dz = sphere_dirs(sw, sh)

    # Vertical atmospheric profile: abyss below (-1) -> glowing teal-slate horizon band (0..+0.08) -> deep indigo zenith (+1)
    h_glow = np.exp(-(((dz - 0.02) / 0.16) ** 2))
    upper_sky = np.clip(dz, 0.0, 1.0)
    lower_abyss = np.clip(-dz, 0.0, 1.0)

    # Directional distant sun-break glow in upper-left/far azimuth
    sun_dir = np.array([-0.75, 0.55, 0.16], dtype=np.float32)
    sun_dir /= np.linalg.norm(sun_dir)
    s_dot = np.clip(dx * sun_dir[0] + dy * sun_dir[1] + dz * sun_dir[2], 0.0, 1.0)
    sun_haze = (s_dot ** 5.0) * np.exp(-(((dz - 0.06) / 0.25) ** 2))

    # High-altitude stretched cirrus streaks (stretched horizontally, non-repetitive)
    w1 = fbm_3d(dx * 2.2, dy * 2.2, dz * 6.5, octaves=4, seed=901)
    cirrus = fbm_3d(dx * 4.5 + w1 * 1.5, dy * 4.5 - w1 * 1.5, dz * 18.0, octaves=5, seed=902)
    cirrus_mask = np.clip((cirrus - 0.46) * 2.6, 0.0, 1.0) * np.exp(-(((dz - 0.14) / 0.24) ** 2))

    r = 0.010 + h_glow * 0.055 + sun_haze * 0.18 + cirrus_mask * 0.050 - lower_abyss * 0.008
    g = 0.024 + h_glow * 0.115 + sun_haze * 0.22 + cirrus_mask * 0.085 - lower_abyss * 0.018
    b = 0.045 + h_glow * 0.165 + sun_haze * 0.24 + cirrus_mask * 0.110 - lower_abyss * 0.032

    img = np.stack([np.clip(r, 0.002, 1.0), np.clip(g, 0.005, 1.0), np.clip(b, 0.010, 1.0)], axis=-1)
    out_img = Image.fromarray((img * 255.0).astype(np.uint8), mode="RGB").resize(
        (4096, 2048), Image.Resampling.BICUBIC
    )
    out_path = os.path.join(OUT_DIR, "env_storm_sky_4k.png")
    out_img.save(out_path, optimize=False)
    print(f"Saved {out_path} ({time.time()-t0:.2f}s)")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    gen_space_starfield()
    gen_gas_giant_planet()
    gen_planet_rings()
    gen_storm_sky()
    print("ALL ENV TEXTURES GENERATED OK")


if __name__ == "__main__":
    main()
