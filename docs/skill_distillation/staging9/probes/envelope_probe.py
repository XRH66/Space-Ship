# -*- coding: utf-8 -*-
'''外包络探针：把「各轮的圆 → 外公切线段 + 圆弧」拼成闭合折线 B，量它的几何性质；
并与「偏移轮心折线」这种错做法对照。纯 Python（numpy），不进 Blender。

用法：python -B probes/envelope_probe.py
产物：_out/envelope.txt / _out/envelope.json
'''
import json, math, os, sys
import numpy as np

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = 'X:/Document/deepseek-harness/skills/blender-reference-modeling/scripts'
sys.path.insert(0, SKILL)
import arrange
import polyline


def _unit(v):
    return v / np.linalg.norm(v)


def _perp(v):
    return np.array([-v[1], v[0]])


def external_tangent(c1, r1, c2, r2, away_from=None):
    '''两圆的一条外公切线：返回两个切点。away_from 给定时选远离它的那一条（外包络用）。'''
    d = float(np.linalg.norm(c2 - c1))
    if d <= abs(r1 - r2):
        raise ValueError('两圆互相包含（d=%.3f ≤ |r1−r2|=%.3f），没有外公切线' % (d, abs(r1 - r2)))
    u = _unit(c2 - c1)
    b = (r1 - r2) / d                      # = sin β
    s = math.sqrt(max(0.0, 1.0 - b * b))   # = cos β
    cands = []
    for sign in (+1.0, -1.0):
        n = b * u + sign * s * _perp(u)    # u·n = sinβ ⇒ 连线 (p2−p1) ⊥ n
        cands.append((c1 + r1 * n, c2 + r2 * n))
    if away_from is None:
        return cands[0]
    return max(cands, key=lambda pr: np.linalg.norm((pr[0] + pr[1]) / 2 - away_from))


def arc_pts(c, r, p_from, p_to, step, away_from):
    '''圆 c 上从 p_from 到 p_to 的圆弧，走远离 away_from 的那一侧。'''
    a0 = math.atan2(*(p_from - c)[::-1])
    a1 = math.atan2(*(p_to - c)[::-1])
    best = None
    for ccw in (True, False):
        dlt = (a1 - a0) % (2 * math.pi) if ccw else -((a0 - a1) % (2 * math.pi))
        n = max(2, int(math.ceil(abs(dlt) * r / step)))
        ang = a0 + np.linspace(0.0, dlt, n + 1)
        pts = np.stack([c[0] + r * np.cos(ang), c[1] + r * np.sin(ang)], axis=1)
        mid = pts[len(pts) // 2]
        key = np.linalg.norm(mid - away_from)
        if best is None or key > best[0]:
            best = (key, pts)
    return best[1]


def envelope(centers, radii, step):
    '''外包络：外公切线段 + 各圆外侧圆弧，首尾相接的闭合折线。'''
    C = [np.asarray(c, float) for c in centers]
    R = [float(r) for r in radii]
    n = len(C)
    ctr = np.mean(np.stack(C), axis=0)
    tans = [external_tangent(C[i], R[i], C[(i + 1) % n], R[(i + 1) % n], away_from=ctr) for i in range(n)]
    pts = []
    for i in range(n):
        p_in = tans[i - 1][1]              # 上一段切线的终点 = 本圆的入切点
        p_out = tans[i][0]                 # 本圆的出切点
        arc = arc_pts(C[i], R[i], p_in, p_out, step, ctr)
        if pts and np.linalg.norm(arc[0] - pts[-1]) < 1e-9:
            arc = arc[1:]
        pts.extend(arc)
    pts.append(pts[0])                     # 闭合
    return np.array(pts)


def min_dist_to_poly(centroid, B):
    d = np.linalg.norm(B - centroid, axis=1)
    return float(d.min())


def self_intersects(B):
    n = len(B) - 1
    def seg(i):
        return B[i], B[i + 1]
    def hit(p1, p2, p3, p4):
        def cross(o, a, b):
            return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
        d1, d2 = cross(p3, p4, p1), cross(p3, p4, p2)
        d3, d4 = cross(p1, p2, p3), cross(p1, p2, p4)
        return ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0))
    bad = []
    for i in range(n):
        for j in range(i + 1, n):
            if j == i or (j + 1) % n == i or (i + 1) % n == j:
                continue
            if hit(*seg(i), *seg(j)):
                bad.append((i, j))
    return bad


def main():
    # 四个轮：半径各不同（驱动轮 / 引导轮 / 两个支重轮），摆成一个跑道形（顺序 = 绕行顺序）
    centers = [(0.0, 0.0), (2400.0, 200.0), (3000.0, 900.0), (300.0, 700.0)]
    radii = [320.0, 260.0, 210.0, 180.0]      # 轮半径 + 板厚/2 之后的半径
    step = 12.0
    B = envelope(centers, radii, step)
    lines, rec = [], {}
    lines.append('外包络探针（SK4-fix-rework1）')
    lines.append('圆：' + ', '.join('c%d=%s R=%g' % (i, tuple(c), r) for i, (c, r) in enumerate(zip(centers, radii))))
    lines.append('采样步长 %.1f mm；B 点数 %d，闭合 %s' % (step, len(B), bool(np.allclose(B[0], B[-1]))))
    lines.append('')
    errs = []
    lines.append('## 1 每个圆到 B 的最近距离 = R（B 上有该圆的圆弧）')
    for i, (c, r) in enumerate(zip(centers, radii)):
        m = min_dist_to_poly(np.asarray(c, float), B)
        errs.append(abs(m - r))
        lines.append('    c%d  R=%.3f  最近距离=%.6f  误差=%.2e' % (i, r, m, abs(m - r)))
    rec['max_dist_err'] = max(errs)
    lines.append('    最大误差 %.3e（判据 < 1e-6 × 尺度 = %.1e）' % (max(errs), 1e-6 * 3000))
    lines.append('')
    si = self_intersects(B)
    rec['self_intersections'] = len(si)
    lines.append('## 2 不自交：%d 处（%s）' % (len(si), si[:3]))
    lines.append('')
    span = float(np.linalg.norm(np.diff(B, axis=0), axis=1).sum())
    lines.append('## 3 B 的周长 %.1f mm' % span)
    lines.append('')
    # 对照：offset_path 偏移轮心折线（错做法）
    ring = np.array([list(c) for c in centers] + [list(centers[0])], float)
    off = np.array(polyline.offset_path([tuple(p) for p in ring], float(np.mean(radii))))
    lines.append('## 4 对照：offset_path(轮心折线, 平均半径 %.1f)——半径不同时它不是外包络' % np.mean(radii))
    oerr = []
    for i, (c, r) in enumerate(zip(centers, radii)):
        m = min_dist_to_poly(np.asarray(c, float), off)
        oerr.append(m - r)
        lines.append('    c%d  R=%.3f  偏移线最近距离=%.3f  偏差=%+.1f mm' % (i, r, m, m - r))
    rec['offset_path_err_unequal_radii'] = max(abs(e) for e in oerr)
    lines.append('    最大偏差 %.1f mm（半径最大差 %.0f mm）' % (max(abs(e) for e in oerr), max(radii) - min(radii)))
    lines.append('')
    # 接 loop_stations
    st, pitch, n = arrange.loop_stations(B, 120.0)
    seam = float(np.linalg.norm(st[-1][0] - st[0][0]))
    rec['stations'] = n
    rec['pitch'] = pitch
    rec['seam_gap'] = seam
    lines.append('## 5 接 arrange.loop_stations(B, 120)')
    lines.append('    n=%d 节距=%.3f 首尾弦长=%.3f（与节距差 %.3f%%）' % (n, pitch, seam, abs(seam / pitch - 1) * 100))
    open(os.path.join(BASE, '_out', 'envelope.txt'), 'w', encoding='utf-8').write(chr(10).join(lines) + chr(10))
    json.dump(rec, open(os.path.join(BASE, '_out', 'envelope.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('DSH_RESULT ' + json.dumps(rec, ensure_ascii=True))
    ok = rec['max_dist_err'] < 1e-6 * 3000 and rec['self_intersections'] == 0 and rec['offset_path_err_unequal_radii'] > 50
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())