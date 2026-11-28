# -*- coding: utf-8 -*-
"""评审方案核对图（v2.1，已并入 3 路对抗复核修正与 D040 拍板）：把建议的保角外廓 / 甲板分层 / TRS / 脊柱分区 / 管线 / 下颌画回参考图，供老大逐条否决。
用法：python tools/review_plan_overlay.py -> gate/crops/review_plan_top.png、review_plan_side_front.png
Z 一律按 spec 基准标注（spec.z_of_px）；画图时内部换回像素（gate 映射 = spec + 0.104 m）。
标注类别：[实测]=工具量得；[沿用]=已测且复核通过；[目测]=只给位置；[推断]=待老大核"""
import os
from PIL import Image, ImageDraw, ImageFont
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M=0.055156; L=46.0; DZ=0.104   # gate 映射比 spec 高 0.104 m
im=Image.open(os.path.join(ROOT,"spaceship_3view.jpg")).convert("RGB")
fn=lambda s,b=False: ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc" if b else "C:/Windows/Fonts/msyh.ttc",s)
f=fn(15); fb=fn(17,True); K=2
C_DECK=(0,235,255); C_TRS=(80,255,120); C_SP=(255,220,0); C_PIPE=(255,90,200); C_STEP=(255,140,40); C_ENG=(255,120,120)
def txt(d,xy,t,c): d.text(xy,t,font=f,fill=c,stroke_width=3,stroke_fill=(20,20,20))
# ---------------- TOP ----------------
x0,y0,x1,y1=40,40,915,385
top=im.crop((x0,y0,x1,y1)).resize(((x1-x0)*K,(y1-y0)*K),Image.LANCZOS); d=ImageDraw.Draw(top)
def T(Y,X,s=-1): return ((62+(Y/L+0.5)*833-x0)*K,(211+s*X/M-y0)*K)
# 保角外廓（俯视主橙甲外缘），顶点 = 转折
deck=[(-17.55,3.50),(-17.1,3.80),(-17.0,4.08),(-16.7,4.17),(-3.73,6.40),(-2.40,6.12),(-1.02,5.57),(1.46,4.80),(3.0,4.74),(7.26,4.74),(7.9,3.34)]
SP=[(-10.2,2.65),(-4.69,2.65),(-4.69,2.30),(0.83,2.30),(0.83,2.25),(11.42,2.25),(11.42,2.10),(16.6,2.10),(20.35,1.75)]   # 脊柱外墙半宽（含护轨，不含管）
S1=[(-5.5,2.55),(-1.2,2.55),(-0.3,3.55),(5.2,3.55),(6.0,2.55),(16.5,2.55)]
S2=[(-5.5,2.95),(4.6,2.95),(4.9,2.80)]
S3=[(-5.5,3.35),(-1.0,3.35)]; S3b=[(7.0,2.95),(15.8,2.95)]
for s in (-1,1):
    d.line([T(Y,X,s) for Y,X in deck],fill=C_DECK,width=3)
    for Y,X in deck: u,v=T(Y,X,s); d.ellipse((u-5,v-5,u+5,v+5),outline=C_DECK,width=2)
    d.line([T(-14.0,2.9,s),T(-14.0,4.55,s)],fill=C_STEP,width=2)                 # D1/D2 软折脊
    d.line([T(-6.2,2.7,s),T(-6.2,6.0,s)],fill=C_STEP,width=4)                    # 甲板台阶
    d.polygon([T(-3.7,6.95,s),T(-3.7,4.35,s),T(10.2,4.35,s),T(10.2,6.95,s)],outline=C_TRS)
    for Yf in (-2.0,0.9,3.4,6.5,7.7):
        d.line([T(Yf,4.35,s),T(Yf,6.95,s)],fill=C_TRS,width=6 if Yf==3.4 else 3)
    d.line([T(8.6,2.25,s),T(9.4,4.35,s),T(9.4,6.95,s)],fill=C_TRS,width=4)      # 端盖悬臂（经芯壁）
    d.line([T(Y,X,s) for Y,X in SP],fill=C_SP,width=2)
    d.line([T(Y,X,s) for Y,X in S1],fill=C_PIPE,width=4)
    for seg in (S2,S3,S3b): d.line([T(Y,X,s) for Y,X in seg],fill=C_PIPE,width=2)
for (Y,X),t,c in [((-21.5,4.6),"[实测] 鼻檐→宽肩：一段斜坡 + 0.22m 跳台（非 R=1.69m 弧）；甲板起点 Y≥-17.55（驾驶舱檐冻结）",C_DECK),
                  ((-13.6,5.2),"[实测] D1/D2 软折脊 Y=-14.0（2.4°→4.9°，非 R=44m 弧）",C_STEP),
                  ((-9.2,6.75),"[实测] 甲板台阶 Y≈-6.2，Δz≈0.47–0.50m（前高甲板→后低肩带）",C_STEP),
                  ((-3.6,7.3),"[实测±0.1m] 肩峰 (-3.73,6.40)→12°→22°→17° 三折收到 (1.46,4.80)（非 R=14.5m 弧）",C_DECK),
                  ((2.6,7.75),"[实测] T4 平行带 X=4.74；后颈 ~65° 切到 (7.9,3.34)",C_DECK)]:
    u,v=T(Y,X,-1); txt(d,(u,v-22),t,c)
for (Y,X),t,c in [((-9.8,1.0),"黄=脊柱外墙半宽 2.65/2.30/2.25/2.10/1.75（含护轨不含管）",C_SP),
                  ((-2.0,4.15),"品红=S1 主管（粗）/S2/S3：平面折 + Z 同步落差 [推断]；管全在外墙以外",C_PIPE),
                  ((0.0,7.45),"绿=TRS：芯壁外 X4.35 → 08 内框；粗线=实测立柱 Y≈3.4 主框，其余 -2.0/0.9/6.5/7.7 [实测-核验]",C_TRS)]:
    u,v=T(Y,X,1); txt(d,(u,v),t,c)
cv=Image.new("RGB",(top.width,top.height+46),(22,24,30)); cv.paste(top,(0,46))
ImageDraw.Draw(cv).text((14,12),"评审方案·俯视 v2.1｜青=保角外廓（顶点=转折）  橙=甲板折线/台阶  绿=TRS  黄=脊柱分区  品红=背脊管",font=fb,fill=(255,235,120))
cv.save(os.path.join(ROOT,"gate","crops","review_plan_top.png"))
# ---------------- SIDE + FRONT ----------------
x0,y0,x1,y1=50,405,1376,705
sf=im.crop((x0,y0,x1,y1)).resize(((x1-x0)*K,(y1-y0)*K),Image.LANCZOS); d=ImageDraw.Draw(sf)
def S(Y,Z): return ((64+(Y/L+0.5)*834-x0)*K,(458-(Z+DZ-6.812)/M-y0)*K)
def F(X,Z): return ((1137+X/M-x0)*K,(459-(Z+DZ-6.812)/M-y0)*K)
prof=[((-18.0,5.00),(-14.0,5.17),"D1 2.4°"),((-14.0,5.17),(-10.2,5.44),"D2 4.9°"),((-10.2,5.44),(-6.4,5.28),"前高甲板"),
      ((-6.0,4.81),(-2.0,4.78),"后低肩带 4.78"),((-2.0,4.78),(3.5,4.67),""),((5.5,4.84),(7.26,4.89),"")]
for i,(a,b,t) in enumerate(prof):
    d.line([S(*a),S(*b)],fill=C_DECK,width=4)
    if t: u,v=S(*a); txt(d,(u+4,v+8+(i%2)*18),t,C_DECK)
d.line([S(-6.2,5.28),S(-6.2,4.81)],fill=C_STEP,width=5)
spn=[((-4.25,5.61),(0.3,5.61),"脊柱腰 5.61（深色）"),((0.3,5.66),(3.15,6.54),"16.3° 坡"),((3.15,6.54),(4.37,6.77),"10.9° 过渡"),
     ((4.37,6.77),(11.42,6.77),"脊柱高台 6.77"),((11.42,6.77),(13.95,6.77),"ENG 暗领口 6.77（D040）"),((13.95,6.77),(15.35,6.49),"V 口"),((15.45,6.55),(16.05,6.71),"橙罩前倒角"),
     ((16.05,6.71),(20.85,6.71),"ENG_upper 橙罩 6.71（D040 目标）"),((20.85,6.71),(21.46,6.27),"35°")]
DY=[-30,-50,-70,-30,-104,-52,-30,-76,-52]   # 逐条纵向偏移，避免领口/橙罩标签重叠
for i,(a,b,t) in enumerate(spn):
    c=C_SP if i<4 else C_ENG
    d.line([S(*a),S(*b)],fill=c,width=4); u,v=S(*a); txt(d,(u,v+DY[i]),t,c)
txt(d,S(-14.5,9.2),"层次：L3 橙外蒙皮(悬挑) → 一级暗缝 0.15–0.45m → L1 深炭承力芯/桁架 → L2 货舱篮·A1.A·管线    （Z 均为 spec 基准）",(230,230,230))
# 正视：包络按段，来源站位不同
segs=[((0,5.55),(2.9,5.55),C_DECK,"冠 X0–2.9 Z≈5.5–5.6 [来源站位待核]"),((2.9,5.55),(3.6,5.20),(80,255,120),"X2.9–3.6 ~27° 边切"),
      ((3.6,5.20),(3.95,5.20),(80,255,120),"X3.6–3.95 平台"),((5.13,4.75),(6.67,4.17),C_STEP,"X5.1–6.7 ~20° 外坡（X4.0–5.1 被引擎挡）")]
for i,(a,b,c,t) in enumerate(segs):
    for s in (1,-1): d.line([F(s*a[0],a[1]),F(s*b[0],b[1])],fill=c,width=4)
    u,v=F(-12.6,7.9-0.42*i); txt(d,(u,v),t,c)
for s in (1,-1):
    xa,xb=sorted((s*2.2,s*4.25)); d.rectangle([F(xa,0.1),F(xb,-2.8)],outline=(255,220,0),width=3)
    xa,xb=sorted((s*3.35,s*4.15)); d.rectangle([F(xa,0.0),F(xb,-2.6)],outline=C_PIPE,width=3)
u,v=F(-12.6,-1.0); txt(d,(u,v),"黄=前辅助推进舱 05「001」[目测]  品红=其前脸横向百叶 ~11 片 [实测位置]",(255,220,0))
cv=Image.new("RGB",(sf.width,sf.height+46),(22,24,30)); cv.paste(sf,(0,46))
ImageDraw.Draw(cv).text((14,12),"评审方案·侧视/正视 v2.1｜青=橙甲板顶线  黄=深色脊柱顶线  红=ENG_upper  正视各色=包络来自不同 Y 站（不可当恒定截面）",font=fb,fill=(255,235,120))
cv.save(os.path.join(ROOT,"gate","crops","review_plan_side_front.png"))
print("ok")
