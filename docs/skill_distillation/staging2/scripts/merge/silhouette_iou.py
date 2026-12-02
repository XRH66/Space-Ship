"""剪影对比：两张同机位图 → IoU、各自多出的面积、最差的列 / 行、叠加图。普通 Python（Pillow + numpy）。

    python silhouette_iou.py A.png B.png [--out overlay.png] [--align none|bbox] [--fill] [--json out.json]

A = 渲染，B = 参考（或改动前的渲染）。

掩膜：
- 有 alpha 通道（渲染开了 Film → Transparent）时直接用 alpha > 0.5；
- 没有时用四角像素的中位色当背景，与背景色差 > 阈值（--th，默认 0.12）即前景。
- 参考图背景杂乱时，先在图像软件里抠成透明或纯色底，再来比。

--align none（默认）：不对齐。同一台相机渲出来的图要这样比，尺寸和位置的误差都会算进去。
--align bbox：两张掩膜各自裁到外框，缩放到同一尺寸再比。只比"形"，不比大小和位置；
             参考图机位未知时用。注意：整体缩放 10% 在这种模式下 IoU 仍有 0.994（不对齐时 0.69）。
--fill：把内部的洞填实再比（只比外包络）。默认不填：门洞、内凹是大形的一部分。

输出（stdout 一行 JSON，可选写文件）：iou、a_only / b_only（占并集的比例）、
worst_cols / worst_rows（按该列 / 行不一致像素占并集高度 / 宽度的比例排序）、两张图的外框与宽高比。
叠加图：白 = 都有，红 = 只有 A，蓝 = 只有 B。
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image


def mask_of(path, th):
    im = Image.open(path)
    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
        a = np.asarray(im.convert("RGBA"), dtype=np.float32)[..., 3] / 255.0
        if a.min() < 0.5 < a.max():
            return a > 0.5, "alpha"
    rgb = np.asarray(im.convert("RGB"), dtype=np.float32) / 255.0
    h, w, _ = rgb.shape
    k = max(2, min(h, w) // 50)
    corners = np.concatenate([rgb[:k, :k].reshape(-1, 3), rgb[:k, -k:].reshape(-1, 3),
                              rgb[-k:, :k].reshape(-1, 3), rgb[-k:, -k:].reshape(-1, 3)])
    bg = np.median(corners, axis=0)
    return np.linalg.norm(rgb - bg, axis=2) > th, "bg_color"


def fill_holes(m):
    """从图像边缘泛洪（4 邻接），没被泛洪到的背景 = 洞，填实。
    有 scipy 用 ndimage.binary_fill_holes（C 实现，1080p 约 0.02 s，结果与下面逐像素等价）；
    没有就退回纯 Python BFS（1080p 约 1 s）。注意 PIL 的 ImageDraw.floodfill 也是 Python 循环，不更快。"""
    try:
        from scipy.ndimage import binary_fill_holes
        return binary_fill_holes(m)
    except Exception:
        pass
    from collections import deque
    h, w = m.shape
    seen = np.zeros_like(m, dtype=bool)
    q = deque()
    for y in range(h):
        for x in (0, w - 1):
            if not m[y, x] and not seen[y, x]:
                seen[y, x] = True
                q.append((y, x))
    for x in range(w):
        for y in (0, h - 1):
            if not m[y, x] and not seen[y, x]:
                seen[y, x] = True
                q.append((y, x))
    while q:
        y, x = q.popleft()
        for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= yy < h and 0 <= xx < w and not m[yy, xx] and not seen[yy, xx]:
                seen[yy, xx] = True
                q.append((yy, xx))
    return ~seen


def bbox(m):
    ys, xs = np.nonzero(m)
    if len(xs) == 0:
        return None
    return [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]


def crop_resize(m, bb, size):
    x0, y0, x1, y1 = bb
    im = Image.fromarray((m[y0:y1, x0:x1] * 255).astype(np.uint8))
    return np.asarray(im.resize(size, Image.NEAREST)) > 127



# ---------------------------------------------------------------- 特征点（同机位几何对位用）
def extremes(m):
    """掩膜的四极与最宽列：`{left, right, top, bottom, widest}`，坐标 [x, y]。

    每极给该行 / 列的**中点**而不是某个角——尖端、端面这类读数取的就是中点。
    最宽列给半宽（像素），对应「最宽处的一半」这种口径。
    空掩膜返回 None。
    """
    ys, xs = np.nonzero(m)
    if len(xs) == 0:
        return None
    x0, x1 = int(xs.min()), int(xs.max())
    y0, y1 = int(ys.min()), int(ys.max())
    # 最宽列：按列计数取最大；并列取最左
    counts = m.sum(axis=0)
    wx = int(np.argmax(counts))
    wcol = np.nonzero(m[:, wx])[0]
    # 最左列 / 最右列上，该列前景的上下界中点
    lcol = np.nonzero(m[:, x0])[0]
    rcol = np.nonzero(m[:, x1])[0]
    trow = np.nonzero(m[y0, :])[0]
    brow = np.nonzero(m[y1, :])[0]
    return dict(
        left=dict(x=x0, y=float((lcol.min() + lcol.max()) / 2.0)),
        right=dict(x=x1, y=float((rcol.min() + rcol.max()) / 2.0)),
        top=dict(x=float((trow.min() + trow.max()) / 2.0), y=y0),
        bottom=dict(x=float((brow.min() + brow.max()) / 2.0), y=y1),
        widest=dict(x=wx, half=float(max(1, int(counts[wx])) / 2.0),
                    y0=int(wcol.min()), y1=int(wcol.max())),
    )


def largest_component(m):
    """8 邻接的最大连通块（掩膜），用于「画面里最深的那块形状」。"""
    h, w = m.shape
    seen = np.zeros_like(m, dtype=bool)
    best = np.zeros_like(m, dtype=bool)
    best_n = 0
    ys, xs = np.nonzero(m)
    for y0, x0 in zip(ys.tolist(), xs.tolist()):
        if seen[y0, x0]:
            continue
        stack = [(y0, x0)]
        seen[y0, x0] = True
        pts = []
        while stack:
            y, x = stack.pop()
            pts.append((y, x))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dy == 0 and dx == 0:
                        continue
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < h and 0 <= xx < w and m[yy, xx] and not seen[yy, xx]:
                        seen[yy, xx] = True
                        stack.append((yy, xx))
        if len(pts) > best_n:
            best_n = len(pts)
            best = np.zeros_like(m, dtype=bool)
            for y, x in pts:
                best[y, x] = True
    return best


def dark_blob(source, roi=None, v_max=115, s_max=150):
    """画面里最深的低饱和块（玻璃、暗腔、深色盖板）的位置。

    `source` 可以是路径、PIL 图或 HxWx3 数组；`roi=(x0, y0, x1, y1)` 只在框内找。
    返回 `{bbox:[x0,y0,x1,y1], center:[cx,cy], area:n}`（坐标是整图坐标），没有则 None。

    判据是 V < v_max 且 S < s_max：只压暗、不着色的区域。别用它推语义
    （「这块暗的是驾驶舱里的人」这类结论就是把像素当语义）。
    """
    if isinstance(source, str):
        im = Image.open(source).convert("RGB")
    elif isinstance(source, Image.Image):
        im = source.convert("RGB")
    else:
        a = np.asarray(source)
        if a.ndim != 3 or a.shape[2] < 3:
            raise ValueError("dark_blob 需要 RGB 图")
        im = Image.fromarray(a[:, :, :3].astype(np.uint8), "RGB")
    hsv = np.asarray(im.convert("HSV"))
    v = hsv[..., 2]
    s = hsv[..., 1]
    m = (v < v_max) & (s < s_max)
    if roi is not None:
        x0, y0, x1, y1 = [int(c) for c in roi]
        sub = np.zeros_like(m)
        sub[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = m[max(0, y0):max(0, y1), max(0, x0):max(0, x1)]
        m = sub            # 保持整图坐标，返回值不用再加偏移
    comp = largest_component(m)
    ys, xs = np.nonzero(comp)
    if len(xs) == 0:
        return None
    bx0, bx1 = int(xs.min()), int(xs.max()) + 1
    by0, by1 = int(ys.min()), int(ys.max()) + 1
    return dict(bbox=[bx0, by0, bx1, by1],
                center=[(bx0 + bx1) / 2.0, (by0 + by1) / 2.0], area=int(len(xs)))


def g2_compare(ref, model, tol):
    """按特征点比参考与模型：每个点给逐轴 delta、欧氏距离、是否 ≤ tol。

    `ref` / `model` 都是 `{点名: {轴: 值}}`（轴名自定，如 X / Y / Z）。
    只比两边都有的轴；缺一个轴就只算有的那些。返回 `{verdict, rows, worst}`。
    """
    rows = {}
    worst = 0.0
    for name, rv in ref.items():
        mv = model.get(name) or {}
        axes = {}
        for ax, rval in rv.items():
            mval = mv.get(ax)
            if rval is None or mval is None:
                continue
            axes[ax] = round(float(mval) - float(rval), 3)
        d = None
        if axes:
            d = round(float(np.sqrt(sum(v * v for v in axes.values()))), 3)
            worst = max(worst, d)
        rows[name] = dict(ref=rv, model=mv, delta=axes, dist=d, pass_=(d is not None and d <= tol))
    ok = bool(rows) and all(r["pass_"] for r in rows.values())
    return dict(verdict="pass" if ok else "fail", tolerance=tol, worst=round(worst, 3), rows=rows)


def selftest():
    """合成数据自检：[自检] 四极 / 最大暗块 / 特征点比对 / IoU 仍然成立。"""
    import tempfile
    ok, bad = 0, []

    def check(name, cond, detail=""):
        nonlocal ok
        if cond:
            ok += 1
            print("  ok   %s %s" % (name, detail))
        else:
            bad.append(name)
            print("  FAIL %s %s" % (name, detail))

    m = np.zeros((20, 30), dtype=bool)
    m[4:16, 2:12] = True          # 左块
    m[6:10, 18:22] = True         # 右侧小尾巴
    e = extremes(m)
    check("extremes left", e["left"]["x"] == 2 and abs(e["left"]["y"] - 9.5) < 1e-9, str(e["left"]))
    check("extremes right", e["right"]["x"] == 21 and abs(e["right"]["y"] - 7.5) < 1e-9, str(e["right"]))
    check("extremes widest", e["widest"]["x"] == 2 and abs(e["widest"]["half"] - 6.0) < 1e-9,
          str(e["widest"]))
    check("extremes empty", extremes(np.zeros((4, 4), dtype=bool)) is None)

    mm = np.zeros((10, 10), dtype=bool)
    mm[1:3, 1:3] = True
    mm[5:9, 5:9] = True
    lc = largest_component(mm)
    check("largest component", int(lc.sum()) == 16, str(int(lc.sum())))

    img = np.full((40, 40, 3), 200, dtype=np.uint8)
    img[10:20, 5:15] = (20, 20, 22)      # 大暗块
    img[30:33, 30:33] = (30, 30, 30)     # 小暗块
    b = dark_blob(img)
    check("dark blob biggest", b is not None and b["bbox"] == [5, 10, 15, 20], str(b))
    check("dark blob center", abs(b["center"][0] - 10.0) < 1e-9 and abs(b["center"][1] - 15.0) < 1e-9)
    b2 = dark_blob(img, roi=(25, 25, 40, 40))
    check("dark blob roi", b2 is not None and b2["bbox"] == [30, 30, 33, 33], str(b2))
    check("dark blob none", dark_blob(np.full((8, 8, 3), 220, dtype=np.uint8)) is None)

    g = g2_compare({"a": {"X": 0.0, "Y": 0.0}, "b": {"X": 5.0}},
                   {"a": {"X": 0.1, "Y": -0.2}, "b": {"X": 5.5}}, 0.5)
    check("g2 pass", g["verdict"] == "pass", str(g["worst"]))
    check("g2 rows", abs(g["rows"]["a"]["dist"] - 0.224) < 1e-3, str(g["rows"]["a"]))
    g2 = g2_compare({"a": {"X": 0.0}}, {"a": {"X": 1.0}}, 0.5)
    check("g2 fail", g2["verdict"] == "fail" and g2["rows"]["a"]["dist"] == 1.0)

    tmp = tempfile.mkdtemp(prefix="iou_selftest_")
    a_path = os.path.join(tmp, "a.png")
    b_path = os.path.join(tmp, "b.png")
    a = np.zeros((40, 40, 3), dtype=np.uint8)
    bb = a.copy()
    a[5:35, 5:35] = (255, 255, 255)
    bb[5:35, 5:35] = (255, 255, 255)
    bb[5:15, 5:15] = (0, 0, 0)          # B 缺一角
    Image.fromarray(a).save(a_path)
    Image.fromarray(bb).save(b_path)
    r = compare(a_path, b_path)
    check("compare iou", 0.0 < r["iou"] < 1.0, str(r["iou"]))
    check("compare split", abs(r["a_only"] + r["b_only"] + r["iou"] - 1.0) < 1e-3,
          str((r["a_only"], r["b_only"], r["iou"])))

    print("[self-test] silhouette_iou features: %d/%d pass" % (ok, ok + len(bad)))
    return ok, len(bad)

def compare(a_path, b_path, align="none", fill=False, th=0.12, out=None, top=5):
    a, sa = mask_of(a_path, th)
    b, sb = mask_of(b_path, th)
    if fill:
        a, b = fill_holes(a), fill_holes(b)
    ba, bb_ = bbox(a), bbox(b)
    if ba is None or bb_ is None:
        raise SystemExit("silhouette_iou: 有一张图没有前景（检查背景 / 阈值）")
    if align == "bbox":
        size = (max(ba[2] - ba[0], bb_[2] - bb_[0]), max(ba[3] - ba[1], bb_[3] - bb_[1]))
        a, b = crop_resize(a, ba, size), crop_resize(b, bb_, size)
    elif a.shape != b.shape:
        raise SystemExit("silhouette_iou: 尺寸不同 %s vs %s；同机位图应同分辨率，或用 --align bbox" % (a.shape, b.shape))
    inter, union = a & b, a | b
    nu = int(union.sum())
    diff = a ^ b
    hu = max(1, int(union.any(axis=1).sum()))
    wu = max(1, int(union.any(axis=0).sum()))
    cols = diff.sum(axis=0) / hu
    rows = diff.sum(axis=1) / wu
    res = dict(
        iou=round(float(inter.sum()) / max(1, nu), 4),
        a_only=round(float((a & ~b).sum()) / max(1, nu), 4),
        b_only=round(float((b & ~a).sum()) / max(1, nu), 4),
        worst_cols=[dict(x=int(i), frac=round(float(cols[i]), 4)) for i in np.argsort(-cols)[:top] if cols[i] > 0],
        worst_rows=[dict(y=int(i), frac=round(float(rows[i]), 4)) for i in np.argsort(-rows)[:top] if rows[i] > 0],
        bbox_a=ba, bbox_b=bb_,
        aspect_a=round((ba[2] - ba[0]) / (ba[3] - ba[1]), 4), aspect_b=round((bb_[2] - bb_[0]) / (bb_[3] - bb_[1]), 4),
        mask_source=[sa, sb], align=align, filled=fill, size=[int(a.shape[1]), int(a.shape[0])])
    if out:
        ov = np.zeros(a.shape + (3,), dtype=np.uint8)
        ov[inter] = (235, 235, 235)
        ov[a & ~b] = (230, 40, 40)
        ov[b & ~a] = (40, 90, 230)
        Image.fromarray(ov).save(out)
        res["overlay"] = out
    return res


def main(argv):
    if "--selftest" in argv:
        _ok, _bad = selftest()
        return 0 if _bad == 0 else 1
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    p = argparse.ArgumentParser()
    p.add_argument("a")
    p.add_argument("b")
    p.add_argument("--out")
    p.add_argument("--json")
    p.add_argument("--align", choices=("none", "bbox"), default="none")
    p.add_argument("--fill", action="store_true")
    p.add_argument("--th", type=float, default=0.12)
    o = p.parse_args(argv)
    r = compare(o.a, o.b, o.align, o.fill, o.th, o.out)
    if o.json:
        with open(o.json, "w", encoding="utf-8") as f:
            json.dump(r, f, ensure_ascii=False, indent=1)
    print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]) or 0)
