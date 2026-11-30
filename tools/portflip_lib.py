# -*- coding: utf-8 -*-
"""tools/portflip_lib.py —— 左舷文字翻正核心（纯 numpy/PIL；模块顶层不 import bpy）。

职责：
  1. 字框门禁：框外圈 alpha、连通块是否整体落在框内、框间不重叠；
  2. 跨图共用翻转中心：同一材质上两张贴花图的字框在世界 YZ 重叠时，按并集中心翻；
  3. 生成左舷 port 贴图（翻转 + 源区清透明 + 逐字节复核）；
  4. bake_port_readable(ob)：把 MID_number_01 的左舷镜像改成绕竖轴 180° 的旋转拷贝。

坐标约定：PIL 像素坐标左上角原点；u 向右、v 向下；世界 Y 随 u 增大，世界 Z 随 v 增大而减小。
"""
import json
import math
import os

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOX_JSON = os.path.join(ROOT, 'tools', 'port_text_boxes.json')
ALPHA_MIN = 8
PAD_DEFAULT = 4


# ------------------------------------------------------------------ 基础 IO
def load_box_data(path=None):
    with open(path or BOX_JSON, encoding='utf-8') as f:
        return json.load(f)


def save_box_data(data, path=None):
    p = path or BOX_JSON
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def load_rgba(path):
    im = Image.open(path)
    mode = im.mode
    arr = np.array(im.convert('RGBA'), dtype=np.uint8)
    return arr, mode


def save_rgba(arr, path, mode=None):
    im = Image.fromarray(arr, 'RGBA')
    if mode == 'RGB':
        im = im.convert('RGB')
    elif mode == 'L':
        im = im.convert('L')
    im.save(path, format='PNG')


def strip_dup_suffix(name):
    b = name
    while len(b) > 4 and b[-4] == '.' and b[-3:].isdigit():
        b = b[:-4]
    return b


def port_name(name):
    stem = strip_dup_suffix(os.path.basename(name))
    if stem.lower().endswith('.png'):
        return stem[:-4] + '_port.png'
    return stem + '_port.png'


# ------------------------------------------------------------------ 连通标记与门禁
def _components(mask):
    """8 连通标记；返回 (labels int32, comps[{id,n,bbox}])."""
    h, w = mask.shape
    labels = np.zeros((h, w), dtype=np.int32)
    comps = []
    ys, xs = np.nonzero(mask)
    cur = 0
    for y0, x0 in zip(ys.tolist(), xs.tolist()):
        if labels[y0, x0]:
            continue
        cur += 1
        stack = [(y0, x0)]
        labels[y0, x0] = cur
        pts = []
        while stack:
            y, x = stack.pop()
            pts.append((y, x))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dy == 0 and dx == 0:
                        continue
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < h and 0 <= xx < w and mask[yy, xx] and not labels[yy, xx]:
                        labels[yy, xx] = cur
                        stack.append((yy, xx))
        a = np.asarray(pts)
        comps.append({
            'id': cur,
            'n': int(len(pts)),
            'bbox': [int(a[:, 1].min()), int(a[:, 0].min()), int(a[:, 1].max()) + 1, int(a[:, 0].max()) + 1],
        })
    return labels, comps


def _padded_box(rec, meta):
    w, h = meta['size']
    pad = int(rec.get('pad', PAD_DEFAULT))
    x0, v0, x1, v1 = [int(x) for x in rec['box']]
    return max(0, x0 - pad), max(0, v0 - pad), min(w, x1 + pad), min(h, v1 + pad)


def gate_box(arr, rec, meta, labels=None, comps=None):
    """单字框门禁：外圈 alpha、相交连通块整体落在框内。rect_opaque 豁免前两条。"""
    if labels is None or comps is None:
        labels, comps = _components(arr[:, :, 3] > ALPHA_MIN)
    u0, v0, u1, v1 = _padded_box(rec, meta)
    alpha = arr[:, :, 3]
    ring = np.zeros((v1 - v0, u1 - u0), dtype=bool)
    ring[0, :] = True
    ring[-1, :] = True
    ring[:, 0] = True
    ring[:, -1] = True
    ring_max = int(alpha[v0:v1, u0:u1][ring].max()) if ring.size else 0
    ids = set(int(x) for x in np.unique(labels[v0:v1, u0:u1])) - {0}
    crossing = []
    outside = []
    for cid in ids:
        c = comps[cid - 1]
        bb = c['bbox']
        if bb[0] >= u0 and bb[1] >= v0 and bb[2] <= u1 and bb[3] <= v1:
            crossing.append(cid)
        else:
            outside.append({'id': cid, 'n': c['n'], 'bbox': bb})
    ok = True
    if rec.get('mode', 'rect') != 'rect_opaque':
        ok = ok and ring_max < ALPHA_MIN and not outside
    return {
        'ok': bool(ok),
        'box': [u0, v0, u1, v1],
        'ring_max': ring_max,
        'n_components': len(ids),
        'outside': outside,
        'mode': rec.get('mode', 'rect'),
    }


def gate_rect(arr, rect, mode='rect', labels=None, comps=None):
    """对任意矩形做 1px 外圈 + 连通块门禁（目标位置复核用）。"""
    if mode == 'rect_opaque':
        return {'ok': True, 'box': [int(x) for x in rect], 'ring_max': None, 'outside': [], 'mode': mode}
    labels, comps = (labels, comps) if labels is not None else _components(arr[:, :, 3] > ALPHA_MIN)
    u0, v0, u1, v1 = [int(x) for x in rect]
    alpha = arr[:, :, 3]
    ring = np.zeros((v1 - v0, u1 - u0), dtype=bool)
    ring[0, :] = True
    ring[-1, :] = True
    ring[:, 0] = True
    ring[:, -1] = True
    ring_max = int(alpha[v0:v1, u0:u1][ring].max()) if ring.size else 0
    ids = set(int(x) for x in np.unique(labels[v0:v1, u0:u1])) - {0}
    outside = []
    for cid in ids:
        bb = comps[cid - 1]['bbox']
        if not (bb[0] >= u0 and bb[1] >= v0 and bb[2] <= u1 and bb[3] <= v1):
            outside.append({'id': cid, 'bbox': bb})
    ok = True
    if mode != 'rect_opaque':
        ok = ok and ring_max < ALPHA_MIN and not outside
    return {'ok': bool(ok), 'box': [u0, v0, u1, v1], 'ring_max': ring_max, 'outside': outside, 'mode': mode}


def gate_image(arr, image_name, recs, meta):
    if recs and all(r.get('mode', 'rect') == 'rect_opaque' for r in recs):
        return ({r['label']: {'ok': True, 'box': _padded_box(r, meta), 'ring_max': None, 'n_components': None, 'outside': [], 'mode': 'rect_opaque'} for r in recs}, [])
    labels, comps = _components(arr[:, :, 3] > ALPHA_MIN)
    out = {}
    for rec in recs:
        out[rec['label']] = gate_box(arr, rec, meta, labels, comps)
    # 框之间两两不重叠（同一张图内）
    pairs = []
    boxes = [(r['label'], _padded_box(r, meta)) for r in recs]
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i][1], boxes[j][1]
            if min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1]):
                pairs.append([boxes[i][0], boxes[j][0]])
    return out, pairs


# ------------------------------------------------------------------ 跨图共用中心
class _UF:
    def __init__(self, n):
        self.p = list(range(n))

    def find(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[rb] = ra


def _world_y_rect(rec, meta):
    u0, v0, u1, v1 = _padded_box(rec, meta)
    w, h = meta['size']
    y0, y1, z0, z1 = meta['bounds']
    wy0 = y0 + (u0 / float(w)) * (y1 - y0)
    wy1 = y0 + (u1 / float(w)) * (y1 - y0)
    wz1 = z1 - (v0 / float(h)) * (z1 - z0)
    wz0 = z1 - (v1 / float(h)) * (z1 - z0)
    return [wy0, wy1, wz0, wz1]


def resolve_centers(data, image_names=None, alpha_by_image=None):
    """计算共享翻转中心。返回 (resolved_records, clusters, errors)。

    image_names=None 时处理全部图；共享中心始终用全部图计算，保证 A1.A 与 side_fwd_pod 的
    共同中心不受本次只处理 6 张离线图的影响。
    alpha_by_image: {image: 2D uint8 alpha}；给了就做「目标区必须透明」门禁，不通过整簇回退。
    """
    metas = data['images']
    all_recs = []
    for rec in data['boxes']:
        meta = metas[rec['image']]
        rr = dict(rec)
        rr['flip_center_u'] = None
        rr['_meta'] = meta
        rr['_world'] = _world_y_rect(rr, meta)
        all_recs.append(rr)
    groups = data.get('groups', [])
    uf = _UF(len(all_recs))
    for group in groups:
        idxs = [i for i, r in enumerate(all_recs) if r['image'] in group]
        for ii in range(len(idxs)):
            for jj in range(ii + 1, len(idxs)):
                a, b = all_recs[idxs[ii]], all_recs[idxs[jj]]
                if a['image'] == b['image']:
                    continue
                ay0, ay1, az0, az1 = a['_world']
                by0, by1, bz0, bz1 = b['_world']
                if min(ay1, by1) - max(ay0, by0) > 1e-6 and min(az1, bz1) - max(az0, bz0) > 1e-6:
                    uf.union(idxs[ii], idxs[jj])
    clusters = {}
    for i in range(len(all_recs)):
        clusters.setdefault(uf.find(i), []).append(i)
    clusters_out = []
    errors = []
    for root, idxs in sorted(clusters.items()):
        imgs = {all_recs[i]['image'] for i in idxs}
        if len(imgs) < 2:
            continue
        ys0 = min(all_recs[i]['_world'][0] for i in idxs)
        ys1 = max(all_recs[i]['_world'][1] for i in idxs)
        yc = 0.5 * (ys0 + ys1)
        # 先按共同中心算每张图的像素目标位置（四舍五入到整像素）
        plans = []
        fail = None
        for i in idxs:
            rec = all_recs[i]
            meta = rec['_meta']
            u0, v0, u1, v1 = _padded_box(rec, meta)
            w, h = meta['size']
            y0, y1 = meta['bounds'][0], meta['bounds'][1]
            uc = (yc - y0) / (y1 - y0) * w
            t0 = int(round(2.0 * uc - u1))
            if t0 < 0 or t0 + (u1 - u0) > w:
                fail = 'target_out_of_bounds:%s:%s' % (rec['image'], rec['label'])
                break
            alpha = None
            plans.append((i, t0))
        if fail is None and alpha_by_image is not None:
            # 目标区域在原图中必须透明（源框自身除外）
            for i, t0 in plans:
                rec = all_recs[i]
                alpha = alpha_by_image.get(rec['image'])
                if alpha is None:
                    continue
                tmp = dict(rec)
                tmp['_target_u0'] = t0
                gt = gate_target_alpha(alpha, tmp, rec['_meta'])
                if not gt['ok']:
                    fail = 'target_alpha:%s:%s:%s' % (rec['image'], rec['label'], gt['reason'])
                    break
        if fail is None:
            for i, t0 in plans:
                rec = all_recs[i]
                u0, v0, u1, v1 = _padded_box(rec, rec['_meta'])
                c_eff = 0.5 * (t0 + u1)
                own = 0.5 * (u0 + u1)
                rec['flip_center_u'] = None if abs(c_eff - own) < 1e-9 else c_eff
                rec['_target_u0'] = t0
        else:
            for i in idxs:
                all_recs[i]['flip_center_u'] = None
                all_recs[i]['_target_u0'] = None
            errors.append({'cluster': [all_recs[i]['image'] + ':' + all_recs[i]['label'] for i in idxs], 'fallback': 'own_center', 'reason': fail})
        clusters_out.append({
            'images': sorted(imgs),
            'labels': [all_recs[i]['image'] + ':' + all_recs[i]['label'] for i in idxs],
            'world_y_center': round(yc, 6),
            'fallback': bool(fail),
            'reason': fail,
        })
    if image_names is not None:
        wanted = set(image_names)
        kept = []
        for r in all_recs:
            if r['image'] in wanted:
                kept.append(r)
        all_recs = kept
    return all_recs, clusters_out, errors


def gate_target_alpha(alpha, rec, meta):
    """共享中心目标区在原图中必须透明（源框自身除外）。alpha 是 2D 数组。"""
    if rec.get('_target_u0') is None:
        return {'ok': True, 'reason': None}
    u0, v0, u1, v1 = _padded_box(rec, meta)
    t0 = int(rec['_target_u0'])
    w = u1 - u0
    if t0 < 0 or t0 + w > meta['size'][0]:
        return {'ok': False, 'reason': 'target_out_of_bounds'}
    a = alpha[v0:v1, t0:t0 + w]
    if t0 <= u0 and t0 + w >= u1:
        outside = np.zeros_like(a, dtype=bool)
    else:
        sel = np.ones(a.shape, dtype=bool)
        lo = max(t0, u0)
        hi = min(t0 + w, u1)
        sel[:, max(0, lo - t0):max(0, hi - t0)] = False
        outside = sel
    bad = int((a[outside] >= ALPHA_MIN).sum()) if outside.any() else 0
    return {'ok': bad == 0, 'reason': None if bad == 0 else 'target_alpha_%d_px' % bad}


# ------------------------------------------------------------------ 翻转与复核
def _placements(resolved_recs):
    out = []
    for rec in resolved_recs:
        meta = rec['_meta']
        u0, v0, u1, v1 = _padded_box(rec, meta)
        c = rec.get('flip_center_u')
        if c is None:
            t0 = u0
            c_eff = 0.5 * (u0 + u1)
        else:
            c_eff = float(c)
            t0 = int(round(2.0 * c_eff - u1))
        out.append({'rec': rec, 'meta': meta, 'u0': u0, 'v0': v0, 'u1': u1, 'v1': v1, 't0': t0, 'w': u1 - u0, 'c': c_eff})
    return out


def apply_flips(arr, resolved_recs, copy=True):
    """按已解析的记录翻转；返回 (out, placements, errors)."""
    out = arr.copy() if copy else arr
    pls = _placements(resolved_recs)
    errors = []
    for p in pls:
        w, h = p['meta']['size']
        if p['t0'] < 0 or p['t0'] + p['w'] > w:
            errors.append('target_out_of_bounds:%s:%s' % (p['rec']['image'], p['rec']['label']))
    # 目标区两两不重叠（同一张图内）
    by_img = {}
    for p in pls:
        by_img.setdefault(p['rec']['image'], []).append(p)
    for img, ps in by_img.items():
        for i in range(len(ps)):
            for j in range(i + 1, len(ps)):
                a, b = ps[i], ps[j]
                if min(a['t0'] + a['w'], b['t0'] + b['w']) > max(a['t0'], b['t0']) and min(a['v1'], b['v1']) > max(a['v0'], b['v0']):
                    errors.append('target_overlap:%s:%s:%s' % (img, a['rec']['label'], b['rec']['label']))
    if errors:
        return out, pls, errors
    # 1) 源框里没有被目标覆盖的部分清成透明
    for p in pls:
        u0, u1, t0, w = p['u0'], p['u1'], p['t0'], p['w']
        if t0 > u0:
            out[p['v0']:p['v1'], u0:t0, :] = 0
        if t0 + w < u1:
            out[p['v0']:p['v1'], t0 + w:u1, :] = 0
    # 2) 镜像写回（始终从原图读）
    for p in pls:
        out[p['v0']:p['v1'], p['t0']:p['t0'] + p['w'], :] = arr[p['v0']:p['v1'], p['u0']:p['u1'], :][:, ::-1, :]
    return out, pls, errors


def verify_port_texture(orig, out, resolved_recs):
    """逐框核对 port 图：目标区逐字节等于源框翻转；框外逐字节相同；门禁复跑。"""
    errors = []
    pls = _placements(resolved_recs)
    covered = np.zeros(orig.shape[:2], dtype=bool)
    for p in pls:
        src = orig[p['v0']:p['v1'], p['u0']:p['u1'], :]
        exp = src[:, ::-1, :]
        got = out[p['v0']:p['v1'], p['t0']:p['t0'] + p['w'], :]
        if not np.array_equal(got, exp):
            diff = int((got != exp).sum())
            errors.append('box_mismatch:%s:%s:%d' % (p['rec']['image'], p['rec']['label'], diff))
        if p['t0'] > p['u0']:
            if int(out[p['v0']:p['v1'], p['u0']:p['t0'], 3].max()) >= ALPHA_MIN:
                errors.append('source_not_cleared:%s:%s' % (p['rec']['image'], p['rec']['label']))
        if p['t0'] + p['w'] < p['u1']:
            if int(out[p['v0']:p['v1'], p['t0'] + p['w']:p['u1'], 3].max()) >= ALPHA_MIN:
                errors.append('source_not_cleared:%s:%s' % (p['rec']['image'], p['rec']['label']))
        src_px = orig[p['v0']:p['v1'], p['u0']:p['u1'], :]
        out_px = out[p['v0']:p['v1'], p['t0']:p['t0'] + p['w'], :]
        if np.array_equal(src_px, out_px):
            errors.append('box_unchanged:%s:%s' % (p['rec']['image'], p['rec']['label']))
        covered[p['v0']:p['v1'], p['u0']:p['u1']] = True
        covered[p['v0']:p['v1'], p['t0']:p['t0'] + p['w']] = True
    if not np.array_equal(out[~covered], orig[~covered]):
        errors.append('outside_box_bytes_changed')
    # 门禁复跑：源位置（可能已清空）与目标位置各查一次
    by_img = {}
    for rec in resolved_recs:
        by_img.setdefault(rec['image'], []).append(rec)
    for img, recs in by_img.items():
        meta = recs[0]['_meta']
        if all(x['rec'].get('mode', 'rect') == 'rect_opaque' for x in pls if x['rec']['image'] == img):
            labels, comps = None, None
        else:
            labels, comps = _components(out[:, :, 3] > ALPHA_MIN)
        for p in [x for x in pls if x['rec']['image'] == img]:
            src_rect = [p['u0'], p['v0'], p['u1'], p['v1']]
            dst_rect = [p['t0'], p['v0'], p['t0'] + p['w'], p['v1']]
            overlap = not (p['t0'] + p['w'] <= p['u0'] or p['t0'] >= p['u1'])
            checks = [('dst', dst_rect)]
            if not overlap:
                checks.append(('src', src_rect))
            for tag, rect in checks:
                g = gate_rect(out, rect, p['rec'].get('mode', 'rect'), labels, comps)
                if not g['ok']:
                    errors.append('gate_after_flip_%s:%s:%s' % (tag, img, p['rec']['label']))
    if float(np.median(orig[:, :, 3])) != float(np.median(out[:, :, 3])):
        errors.append('alpha_median_changed')
    return {'ok': not errors, 'errors': errors, 'n_boxes': len(pls)}


def make_port_image(src_path, dst_path, data, image_name, alpha_by_image=None):
    """读原图、按共享中心生成 port 图、复核后落盘。返回信息 dict。"""
    resolved, clusters, cerrs = resolve_centers(data, [image_name], alpha_by_image=alpha_by_image)
    recs = [r for r in resolved if r['image'] == image_name]
    arr, mode = load_rgba(src_path)
    if alpha_by_image is not None and image_name not in alpha_by_image:
        alpha_by_image = dict(alpha_by_image)
        alpha_by_image[image_name] = arr[:, :, 3]
    meta = data['images'][image_name]
    gates, pairs = gate_image(arr, image_name, recs, meta)
    bad_gates = {k: v for k, v in gates.items() if not v['ok']}
    if pairs:
        return {'ok': False, 'errors': ['box_overlap:%s' % pairs], 'gates': gates}
    out, pls, ferrs = apply_flips(arr, recs)
    if ferrs:
        return {'ok': False, 'errors': ferrs, 'gates': gates}
    rep = verify_port_texture(arr, out, recs)
    rep['gates'] = gates
    rep['bad_gates'] = bad_gates
    rep['clusters'] = clusters
    rep['placements'] = [{'label': p['rec']['label'], 'src': [p['u0'], p['v0'], p['u1'], p['v1']], 'dst_u0': p['t0'], 'center_u': p['c']} for p in pls]
    if not rep['ok']:
        return rep
    save_rgba(out, dst_path, mode)
    rep['dst'] = dst_path
    rep['size'] = [arr.shape[1], arr.shape[0]]
    rep['mode'] = mode
    return rep


# ------------------------------------------------------------------ 「08」几何
def bake_port_readable(ob):
    """把 MID_number_01 的 Mirror_X 左舷镜像替换成绕竖轴 (X=0, Y=Yc) 旋转 180° 的真几何拷贝。

    前置：对象名 / 单个 MIRROR 修改器 / mirror_object=MIRROR_ORIGIN_X0 / data.users==1 /
    所有顶点 X 在 [8.800, 8.805]。后置：求值后 160 顶点 256 面；左舷两岛 X≈-8.80；左舷外表面 nx<0。
    注意：PIVOT_MID_08 只允许平移与绕 X 轴旋转；一旦出现绕 Y/Z 的旋转，烘进网格的左舷字牌
    会和镜像船体错开，必须重新评估。
    """
    import bmesh
    import bpy
    from mathutils import Matrix

    if ob is None or ob.name != 'MID_number_01' or ob.type != 'MESH':
        raise AssertionError('bake_port_readable 只接受 MID_number_01 网格')
    me = ob.data
    if me.users != 1:
        raise AssertionError('MID_number_01 data.users=%d，必须为 1' % me.users)
    mirrors = [m for m in ob.modifiers if m.type == 'MIRROR']
    if len(mirrors) != 1:
        raise AssertionError('MID_number_01 必须只有一个 MIRROR 修改器，实际 %d' % len(mirrors))
    md = mirrors[0]
    if md.mirror_object is None or md.mirror_object.name != 'MIRROR_ORIGIN_X0':
        raise AssertionError('MIRROR 修改器的 mirror_object 必须是 MIRROR_ORIGIN_X0')
    xs = [v.co.x for v in me.vertices]
    if min(xs) < 8.800 - 1e-6 or max(xs) > 8.805 + 1e-6:
        raise AssertionError('MID_number_01 顶点 X 不在 [8.800, 8.805]: %.6f..%.6f' % (min(xs), max(xs)))
    ys = [v.co.y for v in me.vertices]
    yc = 0.5 * (min(ys) + max(ys))
    if abs(yc - 4.5225) >= 0.01:
        raise AssertionError('MID_number_01 Y 中心 %.6f 偏离 4.5225' % yc)
    nv0, nf0 = len(me.vertices), len(me.polygons)

    bm = bmesh.new()
    bm.from_mesh(me)
    geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
    ret = bmesh.ops.duplicate(bm, geom=geom)
    dup_verts = [g for g in ret.get('geom', []) if isinstance(g, bmesh.types.BMVert)]
    if len(dup_verts) != nv0:
        bm.free()
        raise AssertionError('duplicate 顶点数 %d != %d' % (len(dup_verts), nv0))
    mat = Matrix.Translation((0.0, yc, 0.0)) @ Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Translation((0.0, -yc, 0.0))
    bmesh.ops.transform(bm, matrix=mat, verts=dup_verts)
    bm.to_mesh(me)
    bm.free()
    ob.modifiers.remove(md)
    me.validate()
    me.update()
    if len(me.vertices) != nv0 * 2 or len(me.polygons) != nf0 * 2:
        raise AssertionError('bake 后网格数不符: %d/%d' % (len(me.vertices), len(me.polygons)))

    # 求值后拓扑与左舷岛检查
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    em = ev.to_mesh()
    try:
        co = np.array([v.co[:] for v in em.vertices], dtype=np.float64)
        if len(em.vertices) != 160 or len(em.polygons) != 256:
            raise AssertionError('求值后 %d 顶点 / %d 面，期望 160 / 256' % (len(em.vertices), len(em.polygons)))
        # 连通岛
        n = len(em.vertices)
        adj = [[] for _ in range(n)]
        for e in em.edges:
            a, b = e.vertices
            adj[a].append(b)
            adj[b].append(a)
        seen = [False] * n
        islands = []
        for i in range(n):
            if seen[i]:
                continue
            st = [i]
            seen[i] = True
            comp = []
            while st:
                v = st.pop()
                comp.append(v)
                for w in adj[v]:
                    if not seen[w]:
                        seen[w] = True
                        st.append(w)
            islands.append(np.array([em.vertices[k].co[:] for k in comp]))
        left = [a for a in islands if a[:, 0].mean() < 0]
        if len(left) != 2:
            raise AssertionError('左舷岛数 %d != 2' % len(left))
        left.sort(key=lambda a: len(a))
        zero, eight = left[0], left[1]
        if len(zero) != 32 or len(eight) != 48:
            raise AssertionError('左舷岛顶点数 %d/%d，期望 32/48' % (len(zero), len(eight)))
        if not (4.611 - 1e-3 <= zero[:, 1].min() and zero[:, 1].max() <= 5.534 + 1e-3):
            raise AssertionError('左舷 0 岛 Y 不在 [4.611, 5.534]')
        if not (3.511 - 1e-3 <= eight[:, 1].min() and eight[:, 1].max() <= 4.434 + 1e-3):
            raise AssertionError('左舷 8 岛 Y 不在 [3.511, 4.434]')
        # 左舷外表面法线 nx<0（只看前平面 x≈-8.8045 的整面；侧壁法线本来就在 YZ 内）
        front = [p for p in em.polygons
                 if all(em.vertices[i].co.x <= -8.8044 for i in p.vertices)]
        if not front:
            raise AssertionError('左舷前平面没有多边形')
        outer_bad = sum(1 for p in front if p.normal.x > -0.9)
        if outer_bad:
            raise AssertionError('左舷外表面有 %d/%d 个前平面法线 nx>=-0.9' % (outer_bad, len(front)))
        bbox = co.min(0).tolist(), co.max(0).tolist()
    finally:
        ev.to_mesh_clear()
    return {
        'ok': True,
        'object': ob.name,
        'yc': round(yc, 6),
        'verts': len(me.vertices),
        'faces': len(me.polygons),
        'evaluated_verts': 160,
        'evaluated_faces': 256,
        'left_islands_verts': [int(len(zero)), int(len(eight))],
        'left_islands_y': [[round(float(zero[:, 1].min()), 4), round(float(zero[:, 1].max()), 4)], [round(float(eight[:, 1].min()), 4), round(float(eight[:, 1].max()), 4)]],
        'bbox_local': bbox,
        'modifiers': [m.name for m in ob.modifiers],
    }
