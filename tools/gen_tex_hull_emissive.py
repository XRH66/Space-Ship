# -*- coding: utf-8 -*-
"""tools/gen_tex_hull_emissive.py —— 轨道 B：与现有 4K 45° SDF 硬折线像素级重合的克制自发光微光层（重工暖金系）

严禁无脑直条光棒！仅在以下 3 处已有 45° 凹槽/斜孔内嵌入极克制的 3-5 cm 暖琥珀自发光：
1. top_fwd_emissive.png (4096x2048)：前顶甲 45° 折弯导引细槽 + 深凹切角口袋内缘 + 外翼缘 45° 梯形缺口细光
2. top_spd_emissive.png (4096x1024)：背脊 Z2/Z4 局部 45° 阶梯短导引细槽
3. side_fwd_pod_emissive.png (4096x2816)：前翼肩 4 道 45° 斜向进气百叶内腔透出的柔和暖金微光
"""
import os
import time
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

T0 = time.perf_counter()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = os.path.join(ROOT, "build", "textures")
os.makedirs(TEX, exist_ok=True)

AMBER_CORE = (255, 195, 78)
AMBER_HALO = (255, 130, 22)


def _save_emissive(mask_core, mask_halo, out_path, core_rgb=AMBER_CORE, halo_rgb=AMBER_HALO):
    c = np.asarray(mask_core.filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255.0
    h = np.asarray(mask_halo.filter(ImageFilter.GaussianBlur(4.2)), np.float32) / 255.0
    rgb = np.zeros((c.shape[0], c.shape[1], 3), np.float32)
    for k in range(3):
        rgb[..., k] = np.clip(h * halo_rgb[k] * 0.65 + c * core_rgb[k], 0, 255)
    Image.fromarray(rgb.astype(np.uint8), "RGB").save(out_path, compress_level=3)
    print(f"  {out_path}  {os.path.getsize(out_path)/1024.0:.1f} KB")


def build_top_fwd_emissive():
    W, H = 4096, 2048
    Y0, Y1, X0, X1 = -23.0, 8.4, -6.8, 6.8

    def px(pts, mirror_x=False):
        return [((y - Y0) / (Y1 - Y0) * W, (((-x if mirror_x else x) - X0) / (X1 - X0)) * H) for x, y in pts]

    mc = Image.new("L", (W, H), 0)
    mh = Image.new("L", (W, H), 0)
    dc, dh = ImageDraw.Draw(mc), ImageDraw.Draw(mh)

    def sym_line(pts, wc, wh, val=235):
        for m in (False, True):
            p = px(pts, m)
            dc.line(p, fill=val, width=wc, joint="curve")
            dh.line(p, fill=val, width=wh, joint="curve")

    # 1. 前甲板顺收窄 45° 折弯细槽（像素级精准嵌入 top_fwd_relief 主凹缝内，宽仅 4px ≈ 3cm）
    sym_line([
        (-1.72, -15.80), (-2.15, -14.20), (-2.65, -13.70), (-2.65, -12.60),
    ], wc=4, wh=9, val=220)

    # 2. 前甲板深凹 45° 切角口袋内缘微光（宛如内部机电槽透光）
    pocket = [
        (-1.86, -14.88), (-2.34, -14.88), (-2.46, -14.75),
        (-2.46, -14.00), (-2.34, -13.87), (-1.86, -13.87),
        (-1.74, -14.00), (-1.74, -14.75), (-1.86, -14.88),
    ]
    sym_line(pocket, wc=4, wh=10, val=240)

    # 3. 外翼缘 45° 切角梯形缺口折线（严格重合用户图一外缘白折线，仅局部 3m 精干段）
    sym_line([
        (-5.02, -7.72), (-4.55, -7.25), (-4.55, -4.65), (-5.20, -4.00),
    ], wc=4, wh=9, val=215)

    # 4. 对接环前 4 道短竖向排风微缝极微弱内透光
    for k in range(4):
        yk = -11.35 + k * 0.24
        sym_line([(-0.98, yk), (-1.92, yk)], wc=3, wh=7, val=155)

    _save_emissive(mc, mh, os.path.join(TEX, "top_fwd_emissive.png"))


def build_top_spd_emissive():
    W, H = 4096, 1024
    Y0, Y1, X0, X1 = -11.5, 22.0, -4.2, 4.2

    def px(pts, mirror_x=False):
        return [((y - Y0) / (Y1 - Y0) * W, (((-x if mirror_x else x) - X0) / (X1 - X0)) * H) for x, y in pts]

    mc = Image.new("L", (W, H), 0)
    mh = Image.new("L", (W, H), 0)
    dc, dh = ImageDraw.Draw(mc), ImageDraw.Draw(mh)

    def sym_line(pts, wc, wh, val=210):
        for m in (False, True):
            p = px(pts, m)
            dc.line(p, fill=val, width=wc, joint="curve")
            dh.line(p, fill=val, width=wh, joint="curve")

    # Z2 前背脊 45° 短导引角线（克制呼应 04 区域，不抢戏）
    sym_line([(-2.22, -4.15), (-1.82, -3.75), (-1.82, -2.55)], wc=4, wh=9, val=190)
    # Z4 中后背脊跨中轴六角板两侧 45° 阶梯短导引细槽
    sym_line([(-1.75, 5.20), (-1.35, 5.60), (-1.35, 7.60), (-1.75, 8.00)], wc=4, wh=9, val=205)

    _save_emissive(mc, mh, os.path.join(TEX, "top_spd_emissive.png"))


def build_side_fwd_pod_emissive():
    W, H = 4096, 2816
    Y0, Y1, Z0, Z1 = -17.5, -5.0, -3.5, 5.2

    def px(y, z):
        return ((y - Y0) / (Y1 - Y0) * W, (1.0 - (z - Z0) / (Z1 - Z0)) * H)

    mc = Image.new("L", (W, H), 0)
    mh = Image.new("L", (W, H), 0)
    dc, dh = ImageDraw.Draw(mc), ImageDraw.Draw(mh)

    # 前翼肩 4 个平行 45° 斜向进气百叶孔深槽内透暖金微光（精确对齐 gen_tex_side_fwd_pod.py LOUVER_Y）
    for yc in (-13.18, -12.88, -12.58, -12.28):
        p0 = px(yc - 0.11, 3.54)
        p1 = px(yc + 0.11, 3.76)
        dc.line([p0, p1], fill=245, width=9)
        dh.line([p0, p1], fill=245, width=18)

    # 翼肩后段 45° 折转凹缝极微弱局部转折亮点（仅前折角 1.1m，不做长直杠）
    p_corner = [px(-11.35, 3.95), px(-10.92, 3.52), px(-10.10, 3.52)]
    dc.line(p_corner, fill=185, width=4, joint="curve")
    dh.line(p_corner, fill=185, width=9, joint="curve")

    _save_emissive(mc, mh, os.path.join(TEX, "side_fwd_pod_emissive.png"))


def main():
    build_top_fwd_emissive()
    build_top_spd_emissive()
    build_side_fwd_pod_emissive()
    print(f"HULL_EMISSIVE_MAPS_DONE in {time.perf_counter()-T0:.2f}s")


if __name__ == "__main__":
    main()
