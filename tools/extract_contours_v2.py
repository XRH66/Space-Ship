"""v2 轮廓提取：连通域 + 形态学，替代之前不可靠的「最长连续段」。"""
import cv2, json, numpy as np, os

SRC = r"X:\General-Project\Space-Ship\spaceship_3view.jpg"
OUT_JSON = r"X:\General-Project\Space-Ship\ref\measured_v2.json"
OUT_VIS = r"X:\General-Project\Space-Ship\ref\views\contour_check.png"

img = cv2.imread(SRC)
H, W = img.shape[:2]
REGIONS = {
    "top":   (62, 55, 895, 374),
    "side":  (64, 458, 898, 695),
    "front": (960, 454, 1314, 698),
}
bg = img[3, 3].astype(np.float32)

res = {}
vis = img.copy()

for name, (x0, y0, x1, y1) in REGIONS.items():
    roi = img[y0:y1, x0:x1].astype(np.float32)
    d = np.linalg.norm(roi - bg, axis=2)
    m = (d > 26).astype(np.uint8)
    k = np.ones((5, 5), np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, k)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    keep = np.zeros_like(m)
    kept = []
    for i in range(1, n):
        area = int(stats[i, cv2.CC_STAT_AREA])
        if area > 900:
            keep[lab == i] = 1
            kept.append(area)
    keep = cv2.morphologyEx(keep, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    cols = []
    for x in range(keep.shape[1]):
        ys = np.where(keep[:, x] > 0)[0]
        if len(ys) >= 3:
            cols.append([int(x0 + x), int(y0 + ys.min()), int(y0 + ys.max())])
    if not cols:
        res[name] = {"error": "empty"}
        continue
    xs = [c[0] for c in cols]
    res[name] = {
        "x0": min(xs), "x1": max(xs),
        "y0": min(c[1] for c in cols), "y1": max(c[2] for c in cols),
        "w": max(xs) - min(xs) + 1, "h": max(c[2] for c in cols) - min(c[1] for c in cols) + 1,
        "cols": cols, "components": kept,
    }
    # 可视化：轮廓线画回原图
    for (cx, ct, cb) in cols:
        vis[ct, cx] = (0, 0, 255)
        vis[cb, cx] = (255, 0, 0)

cv2.imwrite(OUT_VIS, vis)
with open(OUT_JSON, "w", encoding="utf-8") as f:
    json.dump(res, f)

summary = {k: {kk: v.get(kk) for kk in ("x0", "x1", "y0", "y1", "w", "h")} for k, v in res.items()}
summary["_components"] = {k: len(v.get("components", [])) for k, v in res.items()}
print("DSH_RESULT " + json.dumps(summary))