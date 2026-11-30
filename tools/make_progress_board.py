# -*- coding: utf-8 -*-
"""生成项目阶段进度流程图 renders/progress/progress_board.png（纯 Pillow，不碰 .blend）。
用法：python tools/make_progress_board.py
阶段表 STAGES 按时间顺序；新阶段直接往表里追加一行再跑。"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from tools.asset_paths import resolve_asset
OUT = os.path.join(ROOT, "renders", "progress", "progress_board.png")

# (日期时间, 阶段名, 一行说明, 图路径, 负责)
STAGES = [
    ("11-26 08:40", "立项 · 参考三视图", "spaceship_3view 1376×768，定尺寸链 L=46 m", "spaceship_3view.jpg", "Claude + DeepSeek"),
    ("11-26 13:15", "G1–G2 识别与白模对位", "49 节点构件树划分总成，三视剪影对位通过", "renders/blockout2/assemblies_overlay_side.png", "Claude + DeepSeek"),
    ("11-26 14:00", "B0 · 08 小样 v3", "截面八边形（D012），首个可看小样", "renders/sample/mid08_v3_oblique.png", "Claude + DeepSeek"),
    ("11-26 18:22", "B0 · 08 v7", "切角减量、警示纹裁回", "renders/sample/mid08_v7_oblique.png", "Claude + DeepSeek"),
    ("11-26 21:02", "B0 · v12 新架构", "Section 恒定截面 + 面上件（D020）", "renders/sample/mid08_v12_oblique.png", "Claude + DeepSeek"),
    ("11-26 23:31", "B0 · v13f 白模封版", "51 对象 / 13,398 tris / 非流形 0", "renders/sample/mid08_v13f_oblique.png", "Claude + DeepSeek"),
    ("11-27 01:52", "08 标准服役材质", "程序化底材 + 4K 几何对齐贴图（D029–D031）", "renders/sample/mid08_m6_std_oblique.png", "Antigravity + DeepSeek"),
    ("11-27 01:52", "08 战损变体", "单向掠射 / 弹片 / 焊补，75% 干净面", "renders/sample/mid08_m6_damaged_oblique.png", "Antigravity + DeepSeek"),
    ("11-27 06:32", "B1 首件合龙", "SPD_keel v3 镜像合龙 ship_assembly_v3", "renders/assembly/ship_assembly_v3_oblique.png", "Antigravity + DeepSeek"),
    ("11-27 09:45", "核心 6 总成 · 白模", "116 网格 / 252,228 tris / 非流形 0", "renders/assembly/ship_core6_epoch1_clay_done_oblique.png", "Antigravity + DeepSeek"),
    ("11-27 09:51", "核心 6 · 标准材质", "8 贴图全打包 + 可开关喷焰", "renders/final/ship_core6_epoch2_textured_hero_front34.png", "Antigravity + DeepSeek"),
    ("11-27 09:51", "核心 6 · 战损版", "10 贴图全打包，迎流剥漆 / 烟熏", "renders/final/ship_core6_epoch2_damaged_hero_front34.png", "Antigravity + DeepSeek"),
]

COLS, TW, TH = 4, 520, 293          # 每卡缩略图 16:9
PAD, GAP, CAP = 48, 64, 118         # 外边距、卡间距（放箭头）、文字区高
HEAD = 150
BG, CARD, FG, SUB, ACC, LINE = (18, 20, 24), (30, 33, 39), (236, 236, 236), (150, 156, 166), (232, 120, 52), (70, 74, 82)
WHO = {"Claude": (110, 160, 255), "Antigravity": (120, 210, 140)}

F = lambda n, s: ImageFont.truetype(os.path.join("C:/Windows/Fonts", n), s)
f_title, f_sub, f_name, f_note, f_num = F("msyhbd.ttc", 44), F("msyh.ttc", 22), F("msyhbd.ttc", 25), F("msyh.ttc", 19), F("msyhbd.ttc", 22)

rows = (len(STAGES) + COLS - 1) // COLS
W = PAD * 2 + COLS * TW + (COLS - 1) * GAP
H = HEAD + rows * (TH + CAP) + (rows - 1) * GAP + PAD
img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)
d.text((PAD, 36), "Space-Ship 项目进度", font=f_title, fill=FG)
d.text((PAD, 96), "2026-11-26 → 11-27　参考图 → 08 样件 → 材质标杆 → 全船核心 6 总成　（按时间蛇形排列）", font=f_sub, fill=SUB)
lx = W - PAD
for name, col in list(WHO.items())[::-1]:
    w = d.textlength(name, font=f_sub)
    lx -= w; d.text((lx, 96), name, font=f_sub, fill=col); lx -= 20
    d.rounded_rectangle((lx, 102, lx + 14, 116), 3, fill=col); lx -= 36

def pos(i):
    r, c = divmod(i, COLS)
    if r % 2: c = COLS - 1 - c                       # 蛇形：奇数行从右往左
    return PAD + c * (TW + GAP), HEAD + r * (TH + CAP + GAP), r, c

def arrow(x0, y0, x1, y1):
    d.line((x0, y0, x1, y1), fill=ACC, width=4)
    import math
    a = math.atan2(y1 - y0, x1 - x0)
    for s in (2.6, -2.6):
        d.line((x1, y1, x1 + 14 * math.cos(a + s), y1 + 14 * math.sin(a + s)), fill=ACC, width=4)

for i, (when, name, note, path, who) in enumerate(STAGES):
    x, y, r, c = pos(i)
    d.rounded_rectangle((x - 2, y - 2, x + TW + 2, y + TH + CAP + 2), 12, fill=CARD)
    p = resolve_asset(path, must_exist=False)
    if os.path.exists(p):
        src = Image.open(p).convert("RGB")
        if src.width / src.height > 2.0:            # 超宽图（参考图、叠框图）整幅缩放留边，不裁切
            th = Image.new("RGB", (TW, TH), (24, 26, 30))
            s = src.copy(); s.thumbnail((TW, TH), Image.LANCZOS)
            th.paste(s, ((TW - s.width) // 2, (TH - s.height) // 2))
        else:
            th = ImageOps.fit(src, (TW, TH), Image.LANCZOS)
    else:
        th = Image.new("RGB", (TW, TH), (50, 50, 50))
    m = Image.new("L", (TW, TH), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, TW, TH), 10, fill=255)
    img.paste(th, (x, y), m)
    d.ellipse((x + 12, y + 12, x + 52, y + 52), fill=ACC)
    n = str(i + 1); d.text((x + 32 - d.textlength(n, font=f_num) / 2, y + 17), n, font=f_num, fill=(20, 20, 20))
    col = next((v for k, v in WHO.items() if who.startswith(k)), SUB)
    d.rectangle((x, y + TH, x + TW, y + TH + 4), fill=col)
    d.text((x + 16, y + TH + 14), name, font=f_name, fill=FG)
    d.text((x + TW - 16 - d.textlength(when, font=f_note), y + TH + 18), when, font=f_note, fill=ACC)
    d.text((x + 16, y + TH + 52), note, font=f_note, fill=SUB)
    d.text((x + 16, y + TH + 80), who, font=f_note, fill=col)
    if i + 1 < len(STAGES):
        nx, ny, nr, nc = pos(i + 1)
        if nr == r:
            cy = y + TH // 2
            if nc > c: arrow(x + TW + 10, cy, nx - 10, cy)
            else: arrow(x - 10, cy, nx + TW + 10, cy)
        else:
            cx = x + TW // 2
            arrow(cx, y + TH + CAP + 10, cx, ny - 10)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
img.save(OUT, optimize=True)
print(OUT, img.size)
