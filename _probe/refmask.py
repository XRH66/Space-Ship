"""把参考图三视图做成剪影 mask（用实测轮廓填充），与渲染剪影同尺寸。"""
import cv2, json, numpy as np, os

MEAS = r"X:\General-Project\Space-Ship\ref\measured_v2.json"
OUT = r"X:\General-Project\Space-Ship\renders\blockout"
m = json.load(open(MEAS, encoding="utf-8"))

TARGET = {"side": (1668, 474), "top": (1668, 639), "front": (1668, 1149)}

for name, (tw, th) in TARGET.items():
    d = m[name]
    x0, x1 = d["x0"], d["x1"]
    y0, y1 = d["y0"], d["y1"]
    cols = {c[0]: (c[1], c[2]) for c in d["cols"]}
    w = x1 - x0 + 1
    h = y1 - y0 + 1
    mask = np.zeros((h, w), np.uint8)
    for c in d["cols"]:
        cx = c[0] - x0
        if 0 <= cx < w:
            mask[max(0, c[1]-y0):min(h, c[2]-y0+1), cx] = 255
    out = cv2.resize(mask, (tw, th), interpolation=cv2.INTER_NEAREST)
    p = os.path.join(OUT, "refmask_" + name + ".png")
    cv2.imwrite(p, 255 - out)
    print(name, "->", p, out.shape)