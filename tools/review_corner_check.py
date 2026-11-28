# -*- coding: utf-8 -*-
"""评审核对：拟合跨越方形构件顶点、丢失转折的位置（只读参考图，不碰 .blend）。
用法：python tools/review_corner_check.py  -> gate/crops/review_corner_loss.png
绿=原始轮廓像素  红=反重力同区段直线/圆弧拟合  青点=保角折线(RDP, eps=1px)顶点  黄框=被拟合抹掉的转折
与原脚本差别（如实说明）：俯视只取上半侧外缘（原脚本取两侧较小值，上侧最多偏宽 0.22 m，中位 0.06–0.11 m）；
Y>-3.5 钳位由 6.2 放到 6.5（6.2 钳位在 T3 命中 16/99 列，会造出假台阶）；偏离量用法向距离。"""
import os, math, numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M=0.055156; L=46.0
TOP_X0,TOP_LEN,AX=62.0,833.0,211.0
SX0,SLEN,STY,STZ=64.0,834.0,458.0,6.812
im=Image.open(os.path.join(ROOT,"spaceship_3view.jpg")).convert("RGB")
a=np.array(im,dtype=np.int16); R,G,B=a[...,0],a[...,1],a[...,2]; lum=0.299*R+0.587*G+0.114*B
bg=(abs(R-G)<12)&(abs(G-B)<12)&(lum>138)&(lum<178); org=(R>130)&((R-B)>45)&((R-G)>22)
# side top silhouette (pixel coords)
side=[]
for px in range(int(SX0+8),int(SX0+SLEN-10)):
    idx=np.where(~bg[450:610,px])[0]
    if len(idx): side.append((px,450+idx[0]))
side=np.array(side,float)
# top hull edge, upper half (same clamps as compute_curvature_spec.py)
top=[]
for px in range(int(TOP_X0+8),int(TOP_X0+625)):
    ym=((px-TOP_X0)/TOP_LEN-0.5)*L; mx=6.5
    if -17.5<=ym<=-12.5: mx=5.35
    elif -12.5<ym<=-8.5: mx=5.75
    elif ym>-3.5: mx=6.5
    md=int(round(mx/M))
    for d in range(md,22,-1):
        if org[int(AX-d),px]: top.append((px,AX-d,d==md)); break
top=np.array(top,float); TOPHIT=top[:,2]; top=top[:,:2]
def rdp(p,eps):
    if len(p)<3: return p
    s,e=p[0],p[-1]; v=e-s; n=np.hypot(*v) or 1
    d=np.abs(v[0]*(p[:,1]-s[1])-v[1]*(p[:,0]-s[0]))/n; i=int(np.argmax(d))
    if d[i]>eps: return np.vstack([rdp(p[:i+1],eps)[:-1],rdp(p[i:],eps)])
    return np.vstack([s,e])
def yv_side(Y): return SX0+(Y/L+0.5)*SLEN
def yv_top(Y): return TOP_X0+(Y/L+0.5)*TOP_LEN
def fit(p,kind):
    x,y=p[:,0],p[:,1]
    if kind=="line":
        c=np.polyfit(x,y,1); return np.c_[x,np.polyval(c,x)]
    A=np.c_[x,y,np.ones_like(x)]; D,E,F=np.linalg.lstsq(A,-(x**2+y**2),rcond=None)[0]
    xc,yc=-D/2,-E/2; r=math.sqrt(xc*xc+yc*yc-F); sgn=1 if np.mean(y)<yc else -1
    return np.c_[x,yc-sgn*np.sqrt(np.maximum(0,r*r-(x-xc)**2))]
SEGS=[("side","S1 R=44m 弧",-18.5,-10.2,"arc"),("side","S3 R=14m 弧",0.2,5.4,"arc"),("side","S4 水平13.2m",5.6,18.8,"line"),
      ("top","T1b R=1.69m 弧",-17.4,-15.2,"arc"),("top","T3 R=14.5m 弧",-4.0,1.5,"arc"),("top","T5 -48°",6.6,7.9,"line")]
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",15); fb=ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc",17)
K=3; panels=[]
for view,name,lo,hi,kind in SEGS:
    P=side if view=="side" else top; f=yv_side if view=="side" else yv_top
    m=(P[:,0]>=f(lo))&(P[:,0]<=f(hi)); p=P[m]
    x0,x1=int(p[:,0].min())-12,int(p[:,0].max())+12; y0,y1=int(p[:,1].min())-14,int(p[:,1].max())+14
    if y1-y0<40: y0-=20; y1+=20
    cr=im.crop((x0,y0,x1,y1)).resize(((x1-x0)*K,(y1-y0)*K),Image.LANCZOS); d=ImageDraw.Draw(cr)
    T=lambda q:[((u-x0)*K,(v-y0)*K) for u,v in q]
    d.line(T(p),fill=(60,255,90),width=2)
    fp=fit(p,kind); d.line(T(fp),fill=(255,60,60),width=3)
    poly=rdp(p,1.0)
    for u,v in T(poly): d.ellipse((u-4,v-4,u+4,v+4),outline=(0,230,255),width=2)
    # mark vertices where fitted curve deviates >=1.5px from the raw corner
    for q in poly[1:-1]:
        j=int(np.argmin(abs(fp[:,0]-q[0])))
        if abs(fp[j,1]-q[1])>=1.5:
            u,v=T([q])[0]; d.rectangle((u-10,v-10,u+10,v+10),outline=(255,220,0),width=2)
    # 法向距离：原始点到拟合折线的最近距离
    dev=max(min(np.hypot(*(fp-q).T)) for q in p)
    hit=f"；钳位命中 {int(TOPHIT[m].sum())}/{int(m.sum())} 列" if view=="top" else ""
    panels.append((cr,f"{name}（{view}）  RDP 顶点 {len(poly)} 个；拟合最大法向偏离 {dev:.1f}px = {dev*M*100:.0f} cm{hit}"))
W=max(c.width for c,_ in panels)+40; H=sum(c.height+40 for c,_ in panels)+70
out=Image.new("RGB",(W,H),(22,24,30)); d=ImageDraw.Draw(out)
d.text((20,14),"拟合跨越方形构件顶点核对｜绿=原始轮廓 红=原拟合 青圈=保角折线顶点 黄框=被拟合抹掉的转折（≥1.5px）",font=fb,fill=(255,235,120))
yy=54
for c,t in panels:
    d.text((20,yy),t,font=font,fill=(220,220,220)); out.paste(c,(20,yy+22)); yy+=c.height+40
os.makedirs(os.path.join(ROOT,"gate","crops"),exist_ok=True)
fn=os.path.join(ROOT,"gate","crops","review_corner_loss.png"); out.save(fn); print(fn,out.size)
