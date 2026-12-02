# -*- coding: utf-8 -*-
'''decalsafe.py -- box gate and byte-exact flip for one-sided decals.
Mirrored geometry puts readable marks on the wrong side.  The safe fix is to
treat each text box as a rectangle, find a common flip centre across every
image that shares a material, flip only inside those boxes, then prove the
result byte by byte.  This module works on numpy arrays only; file IO and the
project box table stay outside.
Terms: the *mirror side* is the copy produced by the mirror modifier; the
*source side* is the authored image.  ``image`` / ``label`` are record keys,
not sides.
Run ``python -B decalsafe.py --selftest``.
'''
import sys
import numpy as np
ALPHA_MIN = 8
PAD_DEFAULT = 4
def components(mask):
    '''8-connected labels; returns (labels int32, [{id, n, bbox}]).'''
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
def padded_box(rec, meta, pad_default=PAD_DEFAULT):
    w, h = meta['size']
    pad = int(rec.get('pad', pad_default))
    x0, v0, x1, v1 = [int(x) for x in rec['box']]
    return max(0, x0 - pad), max(0, v0 - pad), min(w, x1 + pad), min(h, v1 + pad)
def _ring(u0, v0, u1, v1):
    ring = np.zeros((v1 - v0, u1 - u0), dtype=bool)
    ring[0, :] = True
    ring[-1, :] = True
    ring[:, 0] = True
    ring[:, -1] = True
    return ring
def gate_box(arr, rec, meta, labels=None, comps=None, alpha_min=ALPHA_MIN, pad_default=PAD_DEFAULT):
    '''A source box passes when its 1 px ring is clear and whole blobs fit.'''
    if labels is None or comps is None:
        labels, comps = components(arr[:, :, 3] > alpha_min)
    u0, v0, u1, v1 = padded_box(rec, meta, pad_default)
    alpha = arr[:, :, 3]
    ring = _ring(u0, v0, u1, v1)
    ring_max = int(alpha[v0:v1, u0:u1][ring].max()) if ring.size else 0
    ids = set(int(x) for x in np.unique(labels[v0:v1, u0:u1])) - {0}
    outside = []
    for cid in ids:
        bb = comps[cid - 1]['bbox']
        if not (bb[0] >= u0 and bb[1] >= v0 and bb[2] <= u1 and bb[3] <= v1):
            outside.append({'id': cid, 'n': comps[cid - 1]['n'], 'bbox': bb})
    ok = True
    if rec.get('mode', 'rect') != 'rect_opaque':
        ok = ok and ring_max < alpha_min and not outside
    return {'ok': bool(ok), 'box': [u0, v0, u1, v1], 'ring_max': ring_max,
            'n_components': len(ids), 'outside': outside, 'mode': rec.get('mode', 'rect')}
def gate_rect(arr, rect, mode='rect', labels=None, comps=None, alpha_min=ALPHA_MIN):
    '''Same gate on an arbitrary rectangle (target-position re-check).'''
    if mode == 'rect_opaque':
        return {'ok': True, 'box': [int(x) for x in rect], 'ring_max': None, 'outside': [], 'mode': mode}
    labels, comps = (labels, comps) if labels is not None else components(arr[:, :, 3] > alpha_min)
    u0, v0, u1, v1 = [int(x) for x in rect]
    alpha = arr[:, :, 3]
    ring = _ring(u0, v0, u1, v1)
    ring_max = int(alpha[v0:v1, u0:u1][ring].max()) if ring.size else 0
    ids = set(int(x) for x in np.unique(labels[v0:v1, u0:u1])) - {0}
    outside = []
    for cid in ids:
        bb = comps[cid - 1]['bbox']
        if not (bb[0] >= u0 and bb[1] >= v0 and bb[2] <= u1 and bb[3] <= v1):
            outside.append({'id': cid, 'bbox': bb})
    ok = True
    if mode != 'rect_opaque':
        ok = ok and ring_max < alpha_min and not outside
    return {'ok': bool(ok), 'box': [u0, v0, u1, v1], 'ring_max': ring_max, 'outside': outside, 'mode': mode}
def gate_image(arr, image_name, recs, meta, alpha_min=ALPHA_MIN, pad_default=PAD_DEFAULT):
    '''Gate every box in one image; also returns overlapping box pairs.'''
    if recs and all(r.get('mode', 'rect') == 'rect_opaque' for r in recs):
        return ({r['label']: {'ok': True, 'box': padded_box(r, meta, pad_default), 'ring_max': None,
                               'n_components': None, 'outside': [], 'mode': 'rect_opaque'} for r in recs}, [])
    labels, comps = components(arr[:, :, 3] > alpha_min)
    out = {}
    for rec in recs:
        out[rec['label']] = gate_box(arr, rec, meta, labels, comps, alpha_min, pad_default)
    pairs = []
    boxes = [(r['label'], padded_box(r, meta, pad_default)) for r in recs]
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i][1], boxes[j][1]
            if min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1]):
                pairs.append([boxes[i][0], boxes[j][0]])
    return out, pairs
class UnionFind:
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
def world_rect(rec, meta, pad_default=PAD_DEFAULT):
    '''Box in world (u, v) from the padded pixel box and image bounds.'''
    u0, v0, u1, v1 = padded_box(rec, meta, pad_default)
    w, h = meta['size']
    y0, y1, z0, z1 = meta['bounds']
    wy0 = y0 + (u0 / float(w)) * (y1 - y0)
    wy1 = y0 + (u1 / float(w)) * (y1 - y0)
    wz1 = z1 - (v0 / float(h)) * (z1 - z0)
    wz0 = z1 - (v1 / float(h)) * (z1 - z0)
    return [wy0, wy1, wz0, wz1]
def gate_target_alpha(alpha, rec, meta, alpha_min=ALPHA_MIN, pad_default=PAD_DEFAULT):
    '''The target rectangle must be transparent, except where it is the source.'''
    if rec.get('_target_u0') is None:
        return {'ok': True, 'reason': None}
    u0, v0, u1, v1 = padded_box(rec, meta, pad_default)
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
    bad = int((a[outside] >= alpha_min).sum()) if outside.any() else 0
    return {'ok': bad == 0, 'reason': None if bad == 0 else 'target_alpha_%d_px' % bad}
def resolve_centers(data, image_names=None, alpha_by_image=None, alpha_min=ALPHA_MIN, pad_default=PAD_DEFAULT):
    '''One flip centre per cluster of world-overlapping boxes across images.'''
    metas = data['images']
    all_recs = []
    for rec in data['boxes']:
        meta = metas[rec['image']]
        rr = dict(rec)
        rr['flip_center_u'] = None
        rr['_meta'] = meta
        rr['_world'] = world_rect(rr, meta, pad_default)
        all_recs.append(rr)
    uf = UnionFind(len(all_recs))
    for group in data.get('groups', []):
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
        plans = []
        fail = None
        for i in idxs:
            rec = all_recs[i]
            meta = rec['_meta']
            u0, v0, u1, v1 = padded_box(rec, meta, pad_default)
            w = meta['size'][0]
            y0, y1 = meta['bounds'][0], meta['bounds'][1]
            uc = (yc - y0) / (y1 - y0) * w
            t0 = int(round(2.0 * uc - u1))
            if t0 < 0 or t0 + (u1 - u0) > w:
                fail = 'target_out_of_bounds:%s:%s' % (rec['image'], rec['label'])
                break
            plans.append((i, t0))
        if fail is None and alpha_by_image is not None:
            for i, t0 in plans:
                rec = all_recs[i]
                alpha = alpha_by_image.get(rec['image'])
                if alpha is None:
                    continue
                tmp = dict(rec)
                tmp['_target_u0'] = t0
                gt = gate_target_alpha(alpha, tmp, rec['_meta'], alpha_min, pad_default)
                if not gt['ok']:
                    fail = 'target_alpha:%s:%s:%s' % (rec['image'], rec['label'], gt['reason'])
                    break
        if fail is None:
            for i, t0 in plans:
                rec = all_recs[i]
                u0, v0, u1, v1 = padded_box(rec, rec['_meta'], pad_default)
                c_eff = 0.5 * (t0 + u1)
                own = 0.5 * (u0 + u1)
                rec['flip_center_u'] = None if abs(c_eff - own) < 1e-9 else c_eff
                rec['_target_u0'] = t0
        else:
            for i in idxs:
                all_recs[i]['flip_center_u'] = None
                all_recs[i]['_target_u0'] = None
            errors.append({'cluster': [all_recs[i]['image'] + ':' + all_recs[i]['label'] for i in idxs],
                           'fallback': 'own_center', 'reason': fail})
        clusters_out.append({'images': sorted(imgs),
                             'labels': [all_recs[i]['image'] + ':' + all_recs[i]['label'] for i in idxs],
                             'world_y_center': round(yc, 6), 'fallback': bool(fail), 'reason': fail})
    if image_names is not None:
        wanted = set(image_names)
        all_recs = [r for r in all_recs if r['image'] in wanted]
    return all_recs, clusters_out, errors
def placements(resolved_recs, pad_default=PAD_DEFAULT):
    out = []
    for rec in resolved_recs:
        meta = rec['_meta']
        u0, v0, u1, v1 = padded_box(rec, meta, pad_default)
        c = rec.get('flip_center_u')
        if c is None:
            t0 = u0
            c_eff = 0.5 * (u0 + u1)
        else:
            c_eff = float(c)
            t0 = int(round(2.0 * c_eff - u1))
        out.append({'rec': rec, 'meta': meta, 'u0': u0, 'v0': v0, 'u1': u1, 'v1': v1,
                    't0': t0, 'w': u1 - u0, 'c': c_eff})
    return out
def apply_flips(arr, resolved_recs, copy=True, pad_default=PAD_DEFAULT):
    '''Clear the source-only part, then mirror the source box into the target.'''
    out = arr.copy() if copy else arr
    pls = placements(resolved_recs, pad_default)
    errors = []
    for p in pls:
        w = p['meta']['size'][0]
        if p['t0'] < 0 or p['t0'] + p['w'] > w:
            errors.append('target_out_of_bounds:%s:%s' % (p['rec']['image'], p['rec']['label']))
    by_img = {}
    for p in pls:
        by_img.setdefault(p['rec']['image'], []).append(p)
    for img, ps in by_img.items():
        for i in range(len(ps)):
            for j in range(i + 1, len(ps)):
                a, b = ps[i], ps[j]
                if (min(a['t0'] + a['w'], b['t0'] + b['w']) > max(a['t0'], b['t0'])
                        and min(a['v1'], b['v1']) > max(a['v0'], b['v0'])):
                    errors.append('target_overlap:%s:%s:%s' % (img, a['rec']['label'], b['rec']['label']))
    if errors:
        return out, pls, errors
    for p in pls:
        u0, u1, t0, w = p['u0'], p['u1'], p['t0'], p['w']
        if t0 > u0:
            out[p['v0']:p['v1'], u0:t0, :] = 0
        if t0 + w < u1:
            out[p['v0']:p['v1'], t0 + w:u1, :] = 0
    for p in pls:
        out[p['v0']:p['v1'], p['t0']:p['t0'] + p['w'], :] = arr[p['v0']:p['v1'], p['u0']:p['u1'], :][:, ::-1, :]
    return out, pls, errors
def verify_texture(orig, out, resolved_recs, alpha_min=ALPHA_MIN, pad_default=PAD_DEFAULT):
    '''Byte-exact mirror, unchanged outside, source cleared, gates re-run.'''
    errors = []
    pls = placements(resolved_recs, pad_default)
    covered = np.zeros(orig.shape[:2], dtype=bool)
    for p in pls:
        src = orig[p['v0']:p['v1'], p['u0']:p['u1'], :]
        exp = src[:, ::-1, :]
        got = out[p['v0']:p['v1'], p['t0']:p['t0'] + p['w'], :]
        if not np.array_equal(got, exp):
            errors.append('box_mismatch:%s:%s:%d' % (p['rec']['image'], p['rec']['label'], int((got != exp).sum())))
        if p['t0'] > p['u0'] and int(out[p['v0']:p['v1'], p['u0']:p['t0'], 3].max()) >= alpha_min:
            errors.append('source_not_cleared:%s:%s' % (p['rec']['image'], p['rec']['label']))
        if p['t0'] + p['w'] < p['u1'] and int(out[p['v0']:p['v1'], p['t0'] + p['w']:p['u1'], 3].max()) >= alpha_min:
            errors.append('source_not_cleared:%s:%s' % (p['rec']['image'], p['rec']['label']))
        if np.array_equal(src, got):
            errors.append('box_unchanged:%s:%s' % (p['rec']['image'], p['rec']['label']))
        covered[p['v0']:p['v1'], p['u0']:p['u1']] = True
        covered[p['v0']:p['v1'], p['t0']:p['t0'] + p['w']] = True
    if not np.array_equal(out[~covered], orig[~covered]):
        errors.append('outside_box_bytes_changed')
    by_img = {}
    for rec in resolved_recs:
        by_img.setdefault(rec['image'], []).append(rec)
    for img, recs in by_img.items():
        if all(x['rec'].get('mode', 'rect') == 'rect_opaque' for x in pls if x['rec']['image'] == img):
            labels, comps = None, None
        else:
            labels, comps = components(out[:, :, 3] > alpha_min)
        for p in [x for x in pls if x['rec']['image'] == img]:
            src_rect = [p['u0'], p['v0'], p['u1'], p['v1']]
            dst_rect = [p['t0'], p['v0'], p['t0'] + p['w'], p['v1']]
            overlap = not (p['t0'] + p['w'] <= p['u0'] or p['t0'] >= p['u1'])
            checks = [('dst', dst_rect)]
            if not overlap:
                checks.append(('src', src_rect))
            for tag, rect in checks:
                g = gate_rect(out, rect, p['rec'].get('mode', 'rect'), labels, comps, alpha_min)
                if not g['ok']:
                    errors.append('gate_after_flip_%s:%s:%s' % (tag, img, p['rec']['label']))
    if float(np.median(orig[:, :, 3])) != float(np.median(out[:, :, 3])):
        errors.append('alpha_median_changed')
    return {'ok': not errors, 'errors': errors, 'n_boxes': len(pls)}
def flip_image(arr, data, image_name, alpha_by_image=None):
    '''Gate, flip and verify one image; returns the new array and report.'''
    resolved, clusters, cerrs = resolve_centers(data, [image_name], alpha_by_image=alpha_by_image)
    recs = [r for r in resolved if r['image'] == image_name]
    meta = data['images'][image_name]
    gates, pairs = gate_image(arr, image_name, recs, meta)
    if pairs:
        return None, {'ok': False, 'errors': ['box_overlap:%s' % pairs], 'gates': gates, 'clusters': clusters}
    out, pls, ferrs = apply_flips(arr, recs)
    if ferrs:
        return None, {'ok': False, 'errors': ferrs, 'gates': gates, 'clusters': clusters}
    rep = verify_texture(arr, out, recs)
    rep['gates'] = gates
    rep['clusters'] = clusters
    rep['placements'] = [{'label': p['rec']['label'],
                          'src': [p['u0'], p['v0'], p['u1'], p['v1']],
                          'dst_u0': p['t0'], 'center_u': p['c']} for p in pls]
    rep['errors'].extend(cerrs)
    rep['ok'] = not rep['errors']
    return out, rep
def _selftest():
    checks = []
    def check(name, cond):
        checks.append((name, bool(cond)))
    mask = np.zeros((20, 20), bool)
    mask[2:5, 2:5] = True
    mask[2:5, 6:8] = True
    labels, comps = components(mask)
    check('blobs', len(comps) == 2 and comps[0]['n'] == 9)
    check('labels', int(labels.max()) == 2)
    meta = {'size': [80, 20], 'bounds': [0.0, 4.0, 0.0, 2.0]}
    arr = np.zeros((20, 80, 4), np.uint8)
    arr[5:15, 20:38, :3] = 200
    arr[5:15, 20:38, 3] = 255
    arr[5:8, 20:24, :3] = 50
    arr[12:15, 34:38, :3] = 80
    rec = {'image': 'a', 'label': 'T', 'box': [20, 5, 38, 15]}
    g = gate_box(arr, rec, meta)
    check('gate pass', g['ok'])
    arr2 = arr.copy()
    arr2[1, 16, 3] = 255
    check('ring fails', not gate_box(arr2, rec, meta)['ok'])
    meta_b = {'size': [80, 20], 'bounds': [0.0, 8.0, 0.0, 2.0]}
    arr_b = np.zeros((20, 80, 4), np.uint8)
    arr_b[5:15, 13:19, :3] = 180
    arr_b[5:15, 13:19, 3] = 255
    data = {'images': {'a': meta, 'b': meta_b},
            'boxes': [{'image': 'a', 'label': 'A', 'box': [20, 5, 38, 15]},
                      {'image': 'b', 'label': 'B', 'box': [13, 5, 19, 15]}],
            'groups': [['a', 'b']]}
    al = {'a': arr[:, :, 3], 'b': arr_b[:, :, 3]}
    resolved, clusters, errs = resolve_centers(data, alpha_by_image=al)
    check('cluster', len(clusters) == 1 and clusters[0]['fallback'] is False)
    check('center', resolved[0]['flip_center_u'] is not None)
    out, rep = flip_image(arr, data, 'a', alpha_by_image=al)
    check('flip report', rep['ok'] and out is not None)
    if out is not None:
        check('mirrored bytes', np.array_equal(out[5:15, 20:46], arr[5:15, 16:42][:, ::-1]))
        bad = out.copy()
        bad[6, 30, 0] ^= 1
        check('tamper caught', not verify_texture(arr, bad, [r for r in resolved if r['image'] == 'a'])['ok'])
    ok = sum(1 for _, v in checks if v)
    for name, v in checks:
        if not v:
            print('  FAIL', name)
    print('self-test: %d/%d pass' % (ok, len(checks)))
    return ok == len(checks)
if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    if '--selftest' in sys.argv:
        sys.exit(0 if _selftest() else 1)
    print(__doc__)