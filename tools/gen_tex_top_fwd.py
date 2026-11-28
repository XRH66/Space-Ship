# -*- coding: utf-8 -*-
"""tools/gen_tex_top_fwd.py —— 前船体顶甲板 4K 2.5D 硬表面工程细节贴图生成器 v2

核心规范（严格遵循用户手绘白线 + 反网格 + 零中轴劈开 + 单侧不对称 Logo）：
- 零 X=0 中轴分割线：所有中央主甲板均完整跨过 X=0；
- 零直角田字格/+ 字十字交点：全图统一 45° 硬转折连续折线，顺船首收窄与翼肩外扩走势；
- 70% 大面留素，局部集中 45° 切角凹槽、排风微缝、沉头铆钉；
- 2 处单侧不对称重工 Logo（仅单侧绘制，绝不镜像）：
  * Logo 1（左舷 -X 独有）：六边形双折箭头徽标 + HHL-08 // HEAVY TUG
  * Logo 2（右舷 +X 独有）：斜菱形翼徽 + SEC-08 / HAULAGE
"""
import os
import time
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

T0 = time.perf_counter()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = os.path.join(ROOT, "build", "textures")
GUIDE = os.path.join(TEX, "guide_top_fwd.png")
os.makedirs(TEX, exist_ok=True)

W, H = 4096, 2048
Y_MIN, Y_MAX = -23.0, 8.4
X_MIN, X_MAX = -6.8, 6.8


def xy_to_px(x, y, w=W, h=H):
    """右手系俯视：船头 -Y 在左 (u=0)，左舷 -X 在上 (v=0)，右舷 +X 在下 (v=h)。"""
    u = (y - Y_MIN) / (Y_MAX - Y_MIN) * w
    v = (x - X_MIN) / (X_MAX - X_MIN) * h
    return u, v


def pts_px(pts, mirror_x=False):
    out = []
    for x, y in pts:
        xx = -x if mirror_x else x
        out.append(xy_to_px(xx, y))
    return out


def load_font(size):
    for fp in (
        r"C:\Windows\Fonts\bahnschrift.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\consolab.ttf",
    ):
        if os.path.isfile(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def draw_polyline_sym(dr, pts, width, fill, both=True):
    dr.line(pts_px(pts, False), fill=fill, width=width, joint="curve")
    if both:
        dr.line(pts_px(pts, True), fill=fill, width=width, joint="curve")


def draw_poly_sym(dr, pts, fill, both=True):
    dr.polygon(pts_px(pts, False), fill=fill)
    if both:
        dr.polygon(pts_px(pts, True), fill=fill)


def draw_rivet_sym(dr, x, y, r_px, fill, both=True):
    for m in ((False, True) if both else (False,)):
        u, v = xy_to_px(-x if m else x, y)
        dr.ellipse([u - r_px, v - r_px, u + r_px, v + r_px], fill=fill)


def main():
    seam_im = Image.new("L", (W, H), 0)
    fine_im = Image.new("L", (W, H), 0)
    pocket_im = Image.new("L", (W, H), 0)
    pad_im = Image.new("L", (W, H), 0)
    rivet_im = Image.new("L", (W, H), 0)
    col_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dec_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    ds = ImageDraw.Draw(seam_im)
    df = ImageDraw.Draw(fine_im)
    dp = ImageDraw.Draw(pocket_im)
    du = ImageDraw.Draw(pad_im)
    driv = ImageDraw.Draw(rivet_im)
    dcol = ImageDraw.Draw(col_im)
    ddec = ImageDraw.Draw(dec_im)

    # 1. 逐块大面微色差（全部跨 X=0 或沿 45° 折线大块分区，绝不横竖切豆腐）
    bow_center = [
        (-2.10, -22.25), (-2.42, -21.75), (-2.42, -19.80), (-2.05, -19.42),
        (-2.05, -17.35), (2.05, -17.35), (2.05, -19.42), (2.42, -19.80),
        (2.42, -21.75), (2.10, -22.25),
    ]
    dcol.polygon(pts_px(bow_center), fill=(238, 122, 44, 34))

    fwd_center = [
        (-1.45, -16.70), (-2.35, -12.60), (-3.05, -11.90), (-3.05, -8.80),
        (3.05, -8.80), (3.05, -11.90), (2.35, -12.60), (1.45, -16.70),
    ]
    dcol.polygon(pts_px(fwd_center), fill=(156, 58, 20, 30))

    wing_pad = [
        (-3.65, -15.60), (-4.45, -14.80), (-5.20, -10.00), (-4.70, -9.50),
        (-3.65, -9.50),
    ]
    draw_poly_sym(dcol, wing_pad, (240, 124, 46, 36), both=True)
    draw_poly_sym(du, wing_pad, 150, both=True)

    aft_wing_pad = [
        (-3.45, -4.60), (-4.95, -3.10), (-5.55, -0.50), (-4.55, 2.60),
        (-3.45, 2.60),
    ]
    draw_poly_sym(dcol, aft_wing_pad, (235, 118, 42, 34), both=True)
    draw_poly_sym(du, aft_wing_pad, 145, both=True)

    aft_tail_blk = [(-3.30, 3.10), (-4.50, 3.10), (-4.35, 6.20), (-3.30, 6.20)]
    draw_poly_sym(dcol, aft_tail_blk, (152, 54, 18, 32), both=True)

    # 2. 主 45° 硬转折工业折线（严格按用户图一白线手绘，无 X=0 线、无田字格）
    draw_polyline_sym(ds, [
        (-1.85, -22.45), (-2.38, -21.92), (-2.38, -20.05),
        (-2.05, -19.72), (-2.05, -18.55), (-2.55, -18.05), (-2.55, -17.15),
    ], width=8, fill=255)
    ds.line(pts_px([(-1.75, -21.85), (-1.20, -21.30), (1.20, -21.30), (1.75, -21.85)]), fill=220, width=6, joint="curve")

    draw_polyline_sym(ds, [
        (-1.45, -16.85), (-2.15, -14.20), (-2.65, -13.70),
        (-2.65, -12.40), (-3.15, -11.90), (-3.15, -8.70),
    ], width=9, fill=255)
    ds.line(pts_px([
        (-2.15, -14.20), (-1.55, -13.60), (1.55, -13.60), (2.15, -14.20),
    ]), fill=210, width=6, joint="curve")

    draw_polyline_sym(ds, [
        (-3.65, -16.40), (-4.18, -15.87), (-4.18, -12.50),
        (-4.65, -12.03), (-4.65, -9.15),
    ], width=8, fill=255)

    draw_polyline_sym(ds, [
        (-5.15, -7.85), (-4.55, -7.25), (-4.55, -4.65), (-5.35, -3.85),
    ], width=9, fill=255)
    draw_polyline_sym(ds, [
        (-3.25, -6.20), (-3.85, -5.60), (-3.85, -1.65),
        (-4.60, -0.90), (-4.60, 2.40), (-3.95, 3.05), (-3.95, 5.80),
    ], width=8, fill=255)
    draw_polyline_sym(df, [
        (-3.05, -2.80), (-3.35, -2.50), (-3.35, 1.40), (-3.05, 1.70),
    ], width=5, fill=220)

    # 3. 局部功能凹槽与百叶微缝
    pocket_poly = [
        (-1.82, -14.95), (-2.38, -14.95), (-2.54, -14.79),
        (-2.54, -13.96), (-2.38, -13.80), (-1.82, -13.80),
        (-1.66, -13.96), (-1.66, -14.79),
    ]
    draw_poly_sym(dp, pocket_poly, 245, both=True)
    draw_poly_sym(dcol, pocket_poly, (22, 24, 28, 225), both=True)
    draw_polyline_sym(df, pocket_poly + [pocket_poly[0]], width=5, fill=230)

    for k in range(4):
        yk = -11.35 + k * 0.24
        slot_p = [(-0.85, yk - 0.042), (-2.05, yk - 0.042), (-2.05, yk + 0.042), (-0.85, yk + 0.042)]
        draw_poly_sym(dp, slot_p, 215, both=True)
        draw_poly_sym(dcol, slot_p, (28, 30, 35, 200), both=True)

    sens_p = [(-1.80, -21.00), (-1.94, -21.00), (-1.94, -20.15), (-1.80, -20.15)]
    draw_poly_sym(dp, sens_p, 210, both=True)
    draw_poly_sym(dcol, sens_p, (28, 30, 34, 195), both=True)

    for k in range(5):
        yk = 6.38 + k * 0.22
        lv = [(-3.38, yk - 0.04), (-4.18, yk - 0.04), (-4.18, yk + 0.04), (-3.38, yk + 0.04)]
        draw_poly_sym(dp, lv, 225, both=True)
        draw_poly_sym(dcol, lv, (24, 26, 30, 210), both=True)

    rivets = [
        (-2.22, -21.65), (-2.22, -20.25), (-2.38, -17.80),
        (-3.95, -15.60), (-3.95, -13.20), (-4.42, -11.60), (-4.42, -9.60),
        (-2.95, -11.55), (-2.95, -9.10),
        (-4.20, -6.90), (-4.20, -4.95), (-4.38, -0.60), (-4.38, 2.15),
        (-3.72, 3.40), (-3.72, 5.45),
    ]
    for rx, ry in rivets:
        draw_rivet_sym(driv, rx, ry, r_px=5.5, fill=235, both=True)

    # 4. 工业丝印 + 2 处单侧不对称重工 Logo
    INK = (24, 25, 28, 228)
    INK_SUB = (34, 35, 38, 195)
    f_lg = load_font(44)
    f_md = load_font(28)
    f_sm = load_font(21)

    for sgn in (-1.0, 1.0):
        u, v = xy_to_px(sgn * 1.15, -20.85)
        ddec.text((u, v), "NO STEP", fill=INK_SUB, font=f_sm, anchor="mm")
        u, v = xy_to_px(sgn * 3.85, -6.95)
        ddec.text((u, v), "NO STEP", fill=INK_SUB, font=f_md, anchor="mm")
        for k in range(5):
            yk = -0.35 + k * 0.28
            p0 = xy_to_px(sgn * 5.20, yk)
            p1 = xy_to_px(sgn * 4.65, yk + 0.20)
            p2 = xy_to_px(sgn * 4.65, yk + 0.32)
            p3 = xy_to_px(sgn * 5.20, yk + 0.12)
            ddec.polygon([p0, p1, p2, p3], fill=INK)
        for k in range(4):
            yk = 3.15 + k * 0.24
            p0 = xy_to_px(sgn * 4.12, yk)
            p1 = xy_to_px(sgn * 3.68, yk + 0.16)
            p2 = xy_to_px(sgn * 3.68, yk + 0.26)
            p3 = xy_to_px(sgn * 4.12, yk + 0.10)
            ddec.polygon([p0, p1, p2, p3], fill=INK)
        u, v = xy_to_px(sgn * 3.45, 4.10)
        ddec.text((u, v), "NO STEP", fill=INK_SUB, font=f_sm, anchor="mm")

    u, v = xy_to_px(-1.10, -15.95)
    ddec.text((u, v), "FWD DECK // 01", fill=INK_SUB, font=f_sm, anchor="mm")
    u, v = xy_to_px(-1.55, -20.05)
    ddec.text((u, v), "001", fill=INK, font=f_md, anchor="mm")

    # 单侧 Logo 1（仅左舷 -X）
    lx, ly = -3.35, -14.70
    hex_r_y, hex_r_x = 0.44, 0.38
    hex_pts = [
        (lx - hex_r_x, ly - hex_r_y * 0.45), (lx - hex_r_x * 0.45, ly - hex_r_y),
        (lx + hex_r_x * 0.45, ly - hex_r_y), (lx + hex_r_x, ly - hex_r_y * 0.45),
        (lx + hex_r_x, ly + hex_r_y * 0.45), (lx + hex_r_x * 0.45, ly + hex_r_y),
        (lx - hex_r_x * 0.45, ly + hex_r_y), (lx - hex_r_x, ly + hex_r_y * 0.45),
    ]
    ddec.polygon(pts_px(hex_pts), outline=INK, width=6)
    for dy in (-0.13, 0.12):
        ch = [(lx - 0.22, ly + dy + 0.08), (lx, ly + dy - 0.10), (lx + 0.22, ly + dy + 0.08)]
        ddec.line(pts_px(ch), fill=INK, width=7, joint="curve")
    u, v = xy_to_px(lx - 0.08, ly + 0.62)
    ddec.text((u, v), "HHL-08", fill=INK, font=f_lg, anchor="lm")
    u, v = xy_to_px(lx + 0.22, ly + 0.62)
    ddec.text((u, v), "HEAVY TUG // DIV-A", fill=INK_SUB, font=f_sm, anchor="lm")

    # 单侧 Logo 2（仅右舷 +X）
    rx, ry = 4.75, -3.55
    dia = [(rx - 0.30, ry), (rx, ry - 0.46), (rx + 0.30, ry), (rx, ry + 0.46)]
    ddec.polygon(pts_px(dia), outline=INK, width=6)
    ddec.polygon(pts_px([(rx - 0.14, ry), (rx, ry - 0.22), (rx + 0.14, ry), (rx, ry + 0.22)]), fill=INK)
    ddec.line(pts_px([(rx - 0.36, ry + 0.52), (rx - 0.36, ry + 2.15)]), fill=INK, width=5)
    u, v = xy_to_px(rx - 0.10, ry + 0.62)
    ddec.text((u, v), "SEC-08", fill=INK, font=f_lg, anchor="lm")
    u, v = xy_to_px(rx + 0.22, ry + 0.62)
    ddec.text((u, v), "ORBITAL HAULAGE", fill=INK_SUB, font=f_sm, anchor="lm")

    # 5. 高斯 SDF 45° 倒角合成 Relief (R=Height, G=AO, B=Curvature)
    s_soft = np.asarray(seam_im.filter(ImageFilter.GaussianBlur(2.6)), np.float32) / 255.0
    f_soft = np.asarray(fine_im.filter(ImageFilter.GaussianBlur(1.8)), np.float32) / 255.0
    p_soft = np.asarray(pocket_im.filter(ImageFilter.GaussianBlur(2.2)), np.float32) / 255.0
    u_soft = np.asarray(pad_im.filter(ImageFilter.GaussianBlur(3.2)), np.float32) / 255.0
    rv_soft = np.asarray(rivet_im.filter(ImageFilter.GaussianBlur(1.4)), np.float32) / 255.0

    h_arr = 128.0 + 36.0 * u_soft - 68.0 * s_soft - 42.0 * f_soft - 84.0 * p_soft - 34.0 * rv_soft
    R = np.clip(h_arr, 34, 212).astype(np.uint8)

    ao_arr = 255.0 - 155.0 * s_soft - 95.0 * f_soft - 185.0 * p_soft - 90.0 * rv_soft
    G = np.clip(ao_arr, 55, 255).astype(np.uint8)

    s_wide = np.asarray(seam_im.filter(ImageFilter.GaussianBlur(5.8)), np.float32) / 255.0
    u_wide = np.asarray(pad_im.filter(ImageFilter.GaussianBlur(6.5)), np.float32) / 255.0
    p_wide = np.asarray(pocket_im.filter(ImageFilter.GaussianBlur(5.0)), np.float32) / 255.0
    lip = np.clip((s_wide - s_soft) * 2.6 + (p_wide - p_soft) * 2.2 + np.abs(u_soft - u_wide) * 2.0, 0.0, 1.0)
    B = np.clip(lip * 195.0, 0, 210).astype(np.uint8)

    rel_path = os.path.join(TEX, "top_fwd_relief.png")
    col_path = os.path.join(TEX, "top_fwd_col.png")
    dec_path = os.path.join(TEX, "top_fwd_decal.png")
    prev_path = os.path.join(TEX, "top_fwd_preview.png")

    Image.fromarray(np.dstack([R, G, B]), "RGB").save(rel_path, compress_level=3)
    col_im.save(col_path, compress_level=3)
    dec_im.save(dec_path, compress_level=3)

    if os.path.isfile(GUIDE):
        bg = Image.open(GUIDE).convert("RGBA").resize((2048, 1024), Image.Resampling.LANCZOS)
    else:
        bg = Image.new("RGBA", (2048, 1024), (24, 26, 30, 255))
    bg = Image.alpha_composite(bg, col_im.resize((2048, 1024), Image.Resampling.LANCZOS))
    line_vis = np.clip(s_soft * 0.95 + f_soft * 0.7 + p_soft * 0.9 + rv_soft * 0.8 + np.abs(u_soft - u_wide) * 1.2, 0, 1)
    lv_rgba = np.zeros((H, W, 4), np.uint8)
    lv_rgba[..., :3] = 245
    lv_rgba[..., 3] = (line_vis * 220).astype(np.uint8)
    bg = Image.alpha_composite(bg, Image.fromarray(lv_rgba, "RGBA").resize((2048, 1024), Image.Resampling.LANCZOS))
    bg = Image.alpha_composite(bg, dec_im.resize((2048, 1024), Image.Resampling.LANCZOS))
    bg.convert("RGB").save(prev_path, compress_level=3)

    for p in (rel_path, col_path, dec_path, prev_path):
        print(f"  {p}  {os.path.getsize(p)/1024.0:.1f} KB")
    print(f"TOP_FWD_V2_DONE in {time.perf_counter()-T0:.2f}s")


if __name__ == "__main__":
    main()
