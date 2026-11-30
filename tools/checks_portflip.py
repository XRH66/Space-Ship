# -*- coding: utf-8 -*-
"""tools/checks_portflip.py —— F2 左舷文字翻正验收（V1–V7，单行 DSH_RESULT）。

用法（补丁副本）：
  blender.exe -b --factory-startup build/samples/ship_v11_epoch3_final_portfix.blend \
    --python tools/checks_portflip.py

脚本会自动另起一个无头 Blender 打开未打补丁的终版，跑 V3 对照组（必须得到相反结论）。
只读：build/epochs、build/export 全程 mtime/size 不变（V6）。
"""
import bpy
import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
import time

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import portflip_lib as pf

DATA = pf.load_box_data()
ALL_IMAGES = list(DATA['images'].keys())
OFFLINE = ['mid08_tech_decal.png', 'mid08_damage_col.png', 'mid08_damage_data.png',
           'side_fwd_pod_decal.png', 'side_cargo_decal.png', 'side_eng_decal.png']
EXPECTED = {
    'MID08_M_Orange.001': 3,
    'MID08_M_LabelGrey.001': 1,
    'MID08_M_Gunmetal.001': 2,
    'MID08_M_White.001': 2,
    'M_Orange_POD_A1A': 2,
    'M_Orange_FwdTop': 1,
    'M_Cargo_Container': 1,
    'M_Orange_EngUpper': 1,
    'M_Dark_Armor_EngSide': 1,
    'M_Gunmetal_ENG_A1A': 2,
}
BASELINE = os.path.join(ROOT, 'build', 'epochs', 'ship_v11_epoch3_final.blend')
PORT_FILES = {k: (k[:-4] + '_port.png' if k.lower().endswith('.png') else k + '_port.png') for k in DATA['images']}


def parse_args():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    opt = {'mode': 'patched', 'json_out': None, 'baseline': BASELINE}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a.startswith('--mode='):
            opt['mode'] = a.split('=', 1)[1]
        elif a == '--mode' and i + 1 < len(argv):
            opt['mode'] = argv[i + 1]; i += 1
        elif a.startswith('--json-out='):
            opt['json_out'] = a.split('=', 1)[1]
        elif a == '--json-out' and i + 1 < len(argv):
            opt['json_out'] = argv[i + 1]; i += 1
        elif a.startswith('--baseline='):
            opt['baseline'] = a.split('=', 1)[1]
        i += 1
    return opt


def emit(res, json_out=None):
    if json_out:
        with open(json_out, 'w', encoding='utf-8') as f:
            json.dump(res, f, ensure_ascii=False)
    print('DSH_RESULT ' + json.dumps(res, ensure_ascii=False))


def md5_np(arr):
    return hashlib.md5(arr.tobytes()).hexdigest()


def norm_key(name):
    return pf.strip_dup_suffix(os.path.basename(name or ''))


# ================================================================ V1 贴图
def run_v1():
    alpha = {}
    for name in ALL_IMAGES:
        p = os.path.join(ROOT, 'build', 'textures', name)
        with Image.open(p) as im:
            im = im.convert('RGBA')
            alpha[name] = np.array(im)[:, :, 3]
    resolved, clusters, errs = pf.resolve_centers(DATA, None, alpha_by_image=alpha)
    res = {'ok': True, 'images': {}, 'clusters': clusters, 'errors': list(errs)}
    for name in ALL_IMAGES:
        recs = [r for r in resolved if r['image'] == name]
        meta = DATA['images'][name]
        src = os.path.join(ROOT, 'build', 'textures', name)
        dst = os.path.join(ROOT, 'build', 'textures', pf.port_name(name))
        if not os.path.isfile(dst):
            res['ok'] = False
            res['images'][name] = {'ok': False, 'error': 'missing_port'}
            continue
        orig, omode = pf.load_rgba(src)
        port, pmode = pf.load_rgba(dst)
        rep = pf.verify_port_texture(orig, port, recs)
        item = {'ok': rep['ok'], 'errors': rep['errors'], 'n_boxes': rep['n_boxes'],
                'size': [orig.shape[1], orig.shape[0]], 'orig_mode': omode, 'port_mode': pmode,
                'shape_match': list(orig.shape) == list(port.shape)}
        if list(orig.shape) != list(port.shape):
            item['ok'] = False
            item['errors'].append('shape_mismatch')
        if name == 'mid08_damage_data.png':
            item['r_channel_unchanged'] = bool(np.array_equal(orig[:, :, 0], port[:, :, 0]))
            if not item['r_channel_unchanged']:
                item['ok'] = False
                item['errors'].append('damage_data_R_changed')
        # 共用中心的采样结果单独记录（目标位置逐字节等于源框翻转）
        item['shared_center'] = [(r['label'], r.get('flip_center_u')) for r in recs if r.get('flip_center_u') is not None]
        res['images'][name] = item
        res['ok'] = res['ok'] and item['ok']
    return res


# ================================================================ V2 拓扑
def _socket_src(sock):
    return sock.links[0].from_socket if sock.is_linked else None


def _same_src(a, b):
    return a is not None and b is not None and a.node.name == b.node.name and a.name == b.name


def _mat_ts(mat, key):
    out = []
    nt = mat.node_tree
    if not nt:
        return out
    for n in nt.nodes:
        if n.type == 'TEX_IMAGE' and n.image is not None and n.label != 'PORTFLIP_TEX':
            if norm_key(n.image.name) == key:
                out.append(n)
    return out


def _find_factor(nt):
    for n in nt.nodes:
        if n.label == 'PORTFLIP_FACTOR':
            return n
    return None


def run_v2():
    res = {'ok': True, 'materials': {}, 'errors': []}
    total_t = 0
    seen_mats = set()
    for mat in bpy.data.materials:
        if not mat.use_nodes or not mat.node_tree:
            continue
        nt = mat.node_tree
        ts = []
        for n in nt.nodes:
            if n.type == 'TEX_IMAGE' and n.image is not None and n.label != 'PORTFLIP_TEX':
                key = norm_key(n.image.name)
                if key in DATA['images']:
                    ts.append((n, key))
        if not ts:
            continue
        seen_mats.add(mat.name)
        total_t += len(ts)
        mrec = {'n_t': len(ts), 'errors': []}
        factor = _find_factor(nt)
        if factor is None:
            mrec['errors'].append('missing_factor')
        else:
            if factor.type != 'MATH' or factor.operation != 'LESS_THAN':
                mrec['errors'].append('factor_not_math_less_than')
            s0, s1 = factor.inputs[0], factor.inputs[1]
            if not s0.is_linked or s0.links[0].from_socket.name != 'X' or s0.links[0].from_node.type != 'SEPXYZ':
                mrec['errors'].append('factor_input0_not_sepxyz_x')
            else:
                sep = s0.links[0].from_node
                if not sep.inputs[0].is_linked or sep.inputs[0].links[0].from_socket.name != 'Normal' or sep.inputs[0].links[0].from_node.type != 'TEX_COORD':
                    mrec['errors'].append('factor_sepxyz_not_texcoord_normal')
            if s1.is_linked or abs(float(s1.default_value)) > 1e-9:
                mrec['errors'].append('factor_input1_not_default_zero')
        # T2 按 port 图索引
        t2_by_key = {}
        for n in nt.nodes:
            if n.type == 'TEX_IMAGE' and n.label == 'PORTFLIP_TEX' and n.image is not None:
                t2_by_key.setdefault(norm_key(n.image.name), []).append(n)
        for T, key in ts:
            port_name = PORT_FILES[key]
            t2s = t2_by_key.get(port_name, [])
            if not t2s:
                mrec['errors'].append('missing_T2:' + key)
                continue
            T2 = t2s.pop(0)
            if T2.interpolation != T.interpolation or T2.extension != T.extension:
                mrec['errors'].append('T2_interp_ext:' + key)
            if T.inputs['Vector'].is_linked and not _same_src(T.inputs['Vector'].links[0].from_socket, T2.inputs['Vector'].links[0].from_socket if T2.inputs['Vector'].is_linked else None):
                mrec['errors'].append('T2_vector_source:' + key)
            # 出线只许到 PORTFLIP_MIX
            for s in T.outputs:
                if s.is_linked:
                    for lk in s.links:
                        if lk.to_node.label != 'PORTFLIP_MIX':
                            mrec['errors'].append('T_output_to_non_portmix:' + key)
            # 颜色 mix
            if T.outputs['Color'].is_linked:
                mix = T.outputs['Color'].links[0].to_node
                if mix.label != 'PORTFLIP_MIX' or mix.type != 'MIX' or mix.data_type != 'RGBA':
                    mrec['errors'].append('color_mix_type:' + key)
                else:
                    if not _same_src(_socket_src(_sock_by_id(mix, 'A_Color')), T.outputs['Color']):
                        mrec['errors'].append('color_mix_A:' + key)
                    if not _same_src(_socket_src(_sock_by_id(mix, 'B_Color')), T2.outputs['Color']):
                        mrec['errors'].append('color_mix_B:' + key)
                    if not _same_src(_socket_src(_sock_by_id(mix, 'Factor_Float')), factor.outputs[0] if factor else None):
                        mrec['errors'].append('color_mix_factor:' + key)
            if T.outputs['Alpha'].is_linked:
                mixf = T.outputs['Alpha'].links[0].to_node
                if mixf.label != 'PORTFLIP_MIX' or mixf.type != 'MIX' or mixf.data_type != 'FLOAT':
                    mrec['errors'].append('alpha_mix_type:' + key)
                else:
                    if not _same_src(_socket_src(_sock_by_id(mixf, 'A_Float')), T.outputs['Alpha']):
                        mrec['errors'].append('alpha_mix_A:' + key)
                    if not _same_src(_socket_src(_sock_by_id(mixf, 'B_Float')), T2.outputs['Alpha']):
                        mrec['errors'].append('alpha_mix_B:' + key)
        res['materials'][mat.name] = mrec
    if total_t != 16:
        res['errors'].append('total_T_%d' % total_t)
    if seen_mats != set(EXPECTED):
        res['errors'].append('materials_mismatch:' + json.dumps(sorted(seen_mats)))
    for name, n in EXPECTED.items():
        got = res['materials'].get(name, {}).get('n_t', 0) or 0
        if got != n:
            res['errors'].append('per_material_%s_%d' % (name, got))
    for m, rec in res['materials'].items():
        if rec['errors']:
            res['errors'].append(m + ':' + ','.join(rec['errors']))
    # 8 张 port 图 packed / 色彩空间
    imgs = {}
    for key, fname in PORT_FILES.items():
        img = bpy.data.images.get(fname)
        cs = DATA['images'][key]['colorspace']
        rec = {'found': img is not None, 'packed': bool(img.packed_file) if img else False,
               'colorspace': img.colorspace_settings.name if img else None,
               'expected_colorspace': cs,
               'size': list(img.size) if img else None,
               'expected_size': DATA['images'][key]['size']}
        if not rec['found'] or not rec['packed'] or rec['colorspace'] != cs or rec['size'] != rec['expected_size']:
            res['errors'].append('port_image:' + fname)
        imgs[fname] = rec
    res['port_images'] = imgs
    res['total_T'] = total_t
    res['ok'] = not res['errors']
    return res


def _sock_by_id(node, ident):
    for s in node.inputs:
        if s.identifier == ident:
            return s
    raise KeyError(ident)

# ================================================================ V3 按图求值
class Ev:
    def __init__(self, cache):
        self.cache = cache

    def img(self, name):
        a = self.cache.get(name)
        if a is None:
            p = os.path.join(ROOT, 'build', 'textures', name)
            arr, _ = pf.load_rgba(p)
            a = arr.astype(np.float32) / 255.0
            self.cache[name] = a
        return a

    def sample(self, name, u, v, ext, interp):
        a = self.img(name)
        h, w = a.shape[:2]
        if ext == 'CLIP' and (u < 0.0 or u > 1.0 or v < 0.0 or v > 1.0):
            return (0.0, 0.0, 0.0, 0.0)
        x = u * w - 0.5
        y = (1.0 - v) * h - 0.5
        if interp == 'Closest':
            xi = int(math.floor(x + 0.5))
            yi = int(math.floor(y + 0.5))
            xi = xi % w if ext == 'REPEAT' else max(0, min(w - 1, xi))
            yi = yi % h if ext == 'REPEAT' else max(0, min(h - 1, yi))
            return tuple(float(c) for c in a[yi, xi])
        x0 = int(math.floor(x)); y0 = int(math.floor(y))
        fx = x - x0; fy = y - y0
        def idx(i, n):
            return i % n if ext == 'REPEAT' else max(0, min(n - 1, i))
        x1 = idx(x0 + 1, w); y1 = idx(y0 + 1, h)
        x0 = idx(x0, w); y0 = idx(y0, h)
        c00 = a[y0, x0]; c10 = a[y0, x1]; c01 = a[y1, x0]; c11 = a[y1, x1]
        out = (c00 * (1 - fx) * (1 - fy) + c10 * fx * (1 - fy) +
               c01 * (1 - fx) * fy + c11 * fx * fy)
        return tuple(float(c) for c in out)

    def val(self, sock, ctx, depth=0):
        if depth > 40:
            raise RuntimeError('node graph too deep')
        if not sock.is_linked:
            v = sock.default_value
            return tuple(v) if hasattr(v, '__len__') else float(v)
        lk = sock.links[0]
        return self.node(lk.from_node, lk.from_socket.identifier, ctx, depth + 1)

    def f(self, sock, ctx, depth=0):
        v = self.val(sock, ctx, depth)
        return float(v[0]) if isinstance(v, tuple) else float(v)

    def node(self, n, out_name, ctx, depth=0):
        t = n.type
        if t == 'TEX_COORD':
            if out_name == 'Object':
                return tuple(ctx['pos'])
            if out_name == 'Normal':
                return tuple(ctx['normal'])
            return (0.0, 0.0, 0.0)
        if t == 'SEPXYZ':
            v = self.val(n.inputs[0], ctx, depth)
            return float(v['XYZ'.index(out_name)])
        if t == 'COMBXYZ':
            return (self.f(n.inputs['X'], ctx, depth), self.f(n.inputs['Y'], ctx, depth), self.f(n.inputs['Z'], ctx, depth))
        if t == 'MAP_RANGE':
            v = self.f(n.inputs['Value'], ctx, depth)
            f0 = self.f(n.inputs['From Min'], ctx, depth)
            f1 = self.f(n.inputs['From Max'], ctx, depth)
            t0 = self.f(n.inputs['To Min'], ctx, depth)
            t1 = self.f(n.inputs['To Max'], ctx, depth)
            if abs(f1 - f0) < 1e-12:
                u = 0.0
            else:
                u = (v - f0) / (f1 - f0)
            if n.clamp:
                u = max(0.0, min(1.0, u))
            it = n.interpolation_type
            if it == 'SMOOTHSTEP':
                u = u * u * (3.0 - 2.0 * u)
            elif it == 'STEPPED':
                u = 0.0 if u < 0.0 else 1.0
            return t0 + (t1 - t0) * u
        if t == 'MATH':
            a = self.f(n.inputs[0], ctx, depth)
            b = self.f(n.inputs[1], ctx, depth) if len(n.inputs) > 1 else 0.0
            op = n.operation
            if op == 'ADD': r = a + b
            elif op == 'SUBTRACT': r = a - b
            elif op == 'MULTIPLY': r = a * b
            elif op == 'DIVIDE': r = a / b if abs(b) > 1e-12 else 0.0
            elif op == 'ABSOLUTE': r = abs(a)
            elif op == 'MAXIMUM': r = max(a, b)
            elif op == 'MINIMUM': r = min(a, b)
            elif op == 'LESS_THAN': r = 1.0 if a < b else 0.0
            elif op == 'GREATER_THAN': r = 1.0 if a > b else 0.0
            elif op == 'SIGN': r = 0.0 if a == 0.0 else (1.0 if a > 0 else -1.0)
            elif op == 'FRACT': r = a - math.floor(a)
            elif op == 'POWER': r = a ** b
            elif op == 'SQRT': r = math.sqrt(max(0.0, a))
            elif op == 'ROUND': r = float(round(a))
            elif op == 'FLOOR': r = math.floor(a)
            elif op == 'CEIL': r = math.ceil(a)
            elif op == 'MODULO': r = math.fmod(a, b) if abs(b) > 1e-12 else 0.0
            elif op == 'SINE': r = math.sin(a)
            elif op == 'COSINE': r = math.cos(a)
            elif op == 'TANGENT': r = math.tan(a)
            elif op == 'ARCTAN2': r = math.atan2(a, b)
            elif op == 'LOGARITHM': r = math.log(a, b) if a > 0 and b > 0 and b != 1 else 0.0
            elif op == 'EXPONENT': r = math.exp(a)
            elif op == 'COMPARE': r = 1.0 if abs(a - b) < 1e-6 else 0.0
            else:
                raise RuntimeError('unsupported MATH op ' + op)
            if n.use_clamp:
                r = max(0.0, min(1.0, r))
            return float(r)
        if t == 'MIX':
            dt = n.data_type
            fac = self.f(_by_id(n, 'Factor_Float'), ctx, depth)
            if n.clamp_factor:
                fac = max(0.0, min(1.0, fac))
            if dt == 'RGBA':
                a = self.val(_by_id(n, 'A_Color'), ctx, depth)
                b = self.val(_by_id(n, 'B_Color'), ctx, depth)
                a = a if isinstance(a, tuple) else (a, a, a, 1.0)
                b = b if isinstance(b, tuple) else (b, b, b, 1.0)
                return tuple(a[i] * (1 - fac) + b[i] * fac for i in range(4))
            a = self.f(_by_id(n, 'A_Float'), ctx, depth)
            b = self.f(_by_id(n, 'B_Float'), ctx, depth)
            return a * (1 - fac) + b * fac
        if t == 'SEPARATE_COLOR':
            c = self.val(n.inputs['Color'], ctx, depth)
            c = c if isinstance(c, tuple) else (c, c, c, 1.0)
            return {'Red': c[0], 'Green': c[1], 'Blue': c[2], 'Alpha': c[3]}[out_name]
        if t == 'VECTOR_MATH':
            a = self.val(n.inputs[0], ctx, depth)
            a = a if isinstance(a, tuple) else (a, a, a)
            op = n.operation
            if op == 'SCALE':
                s = self.f(n.inputs['Scale'], ctx, depth)
                return tuple(x * s for x in a[:3])
            b = self.val(n.inputs[1], ctx, depth)
            b = b if isinstance(b, tuple) else (b, b, b)
            if op == 'ADD': return tuple(a[i] + b[i] for i in range(3))
            if op == 'MULTIPLY': return tuple(a[i] * b[i] for i in range(3))
            if op == 'SUBTRACT': return tuple(a[i] - b[i] for i in range(3))
            if op == 'ABSOLUTE': return tuple(abs(x) for x in a[:3])
            if op == 'DOT_PRODUCT': return sum(a[i] * b[i] for i in range(3))
            raise RuntimeError('unsupported VECTOR_MATH op ' + op)
        if t == 'TEX_IMAGE':
            if not n.inputs['Vector'].is_linked:
                return (0.0, 0.0, 0.0, 0.0)
            v = self.val(n.inputs['Vector'], ctx, depth)
            c = self.sample(n.image.name, float(v[0]), float(v[1]), n.extension, n.interpolation)
            if out_name == 'Alpha':
                return float(c[3])
            return (c[0], c[1], c[2], c[3])
        if t == 'VALTORGB':
            fac = self.f(n.inputs['Fac'], ctx, depth)
            cr = n.color_ramp
            els = list(cr.elements)
            if not els:
                return (0.0, 0.0, 0.0, 1.0)
            if fac <= els[0].position:
                return tuple(els[0].color)
            for i in range(1, len(els)):
                if fac <= els[i].position:
                    a, b = els[i - 1], els[i]
                    t = (fac - a.position) / max(1e-12, b.position - a.position)
                    return tuple(a.color[j] * (1 - t) + b.color[j] * t for j in range(4))
            return tuple(els[-1].color)
        raise RuntimeError('unsupported node type ' + t)


def _by_id(node, ident):
    for s in node.inputs:
        if s.identifier == ident:
            return s
    raise KeyError(ident)


def _out_by_id(node, ident):
    for s in node.outputs:
        if s.identifier == ident:
            return s
    raise KeyError(ident)


def _find_T(mat, key):
    for n in mat.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image is not None and n.label != 'PORTFLIP_TEX' and norm_key(n.image.name) == key:
            return n
    return None


def eval_decal(mat, key, ctx, ev, patched):
    T = _find_T(mat, key)
    if T is None:
        return None
    if patched:
        lk = T.outputs['Color'].links[0] if T.outputs['Color'].is_linked else None
        if lk is not None and lk.to_node.label == 'PORTFLIP_MIX':
            col = ev.val(_out_by_id(lk.to_node, 'Result_Color'), ctx)
        else:
            col = ev.val(T.outputs['Color'], ctx)
    else:
        col = ev.val(T.outputs['Color'], ctx)
    col = tuple(col) if isinstance(col, tuple) else (col, col, col, 1.0)
    alpha = None
    if T.outputs['Alpha'].is_linked:
        lk = T.outputs['Alpha'].links[0]
        if patched and lk.to_node.label == 'PORTFLIP_MIX':
            alpha = ev.f(_out_by_id(lk.to_node, 'Result_Float'), ctx)
        else:
            alpha = ev.f(T.outputs['Alpha'], ctx)
    return col, alpha


def _lum(c):
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def _ncc(a, b, mask):
    aa = np.asarray(a)[mask].astype(np.float64)
    bb = np.asarray(b)[mask].astype(np.float64)
    if aa.size < 8:
        return None
    sa, sb = aa.std(), bb.std()
    if sa < 1e-9 and sb < 1e-9:
        return None  # 两侧都恒定：该框从侧面不可判读，交给 V1 逐字节核对
    if sa < 1e-9 or sb < 1e-9:
        return 0.0
    return float(np.corrcoef(aa, bb)[0, 1])


def _mat_index():
    idx = {}
    for mat in bpy.data.materials:
        if not mat.use_nodes or not mat.node_tree:
            continue
        for n in mat.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image is not None and n.label != 'PORTFLIP_TEX':
                k = norm_key(n.image.name)
                if k in DATA['images']:
                    idx.setdefault(k, set()).add(mat.name)
    return idx


def _objs_for(mats):
    out = []
    seen = set()
    for ob in bpy.data.objects:
        if ob.type != 'MESH' or ob.name in seen:
            continue
        for slot in ob.material_slots:
            if slot.material and slot.material.name in mats:
                out.append(ob)
                seen.add(ob.name)
                break
    return out


def _sample_side(ob, me, matname, ys, zs, side, dg, ev, key, patched):
    M, N = len(zs), len(ys)
    col = np.full((M, N, 3), np.nan)
    alp = np.full((M, N), np.nan)
    raw_diff = 0.0
    raw_n = 0
    for k, z in enumerate(zs):
        for j, y in enumerate(ys):
            if side == 'L':
                origin = (-40.0, float(y), float(z))
                direction = (1.0, 0.0, 0.0)
            else:
                origin = (40.0, float(y), float(z))
                direction = (-1.0, 0.0, 0.0)
            hit, loc, nor, idx = ob.ray_cast(origin, direction, distance=80.0, depsgraph=dg)
            if not hit:
                continue
            if side == 'L' and nor.x > -0.1:
                continue
            if side == 'R' and nor.x < 0.1:
                continue
            if idx < 0 or idx >= len(me.polygons):
                continue
            mi = me.polygons[idx].material_index
            if mi >= len(ob.material_slots) or ob.material_slots[mi].material is None:
                continue
            if ob.material_slots[mi].material.name != matname:
                continue
            ctx = {'pos': tuple(loc), 'normal': tuple(nor)}
            got = eval_decal(ob.material_slots[mi].material, key, ctx, ev, patched)
            if got is None:
                continue
            c, a = got
            col[k, j, 0:3] = c[0:3]
            if a is not None:
                alp[k, j] = a
            if patched and side == 'R':
                T = _find_T(ob.material_slots[mi].material, key)
                if T is not None:
                    # 直接求 TEX_IMAGE 节点本身（不走 T.Color 现在接到的 PORTFLIP Mix），
                    # 才是「右舷 factor=0 时输出等于原值」的真实对照。
                    raw = ev.node(T, 'Color', ctx)
                    raw = raw if isinstance(raw, tuple) else (raw, raw, raw, 1.0)
                    d = max(abs(c[i] - raw[i]) for i in range(3))
                    if a is not None and T.outputs['Alpha'].is_linked:
                        raw_a = ev.node(T, 'Alpha', ctx)
                        d = max(d, abs(a - float(raw_a)))
                    raw_diff = max(raw_diff, d)
                    raw_n += 1
    return col, alp, raw_diff, raw_n


def _resolve_for_eval():
    alpha = {}
    for name in ALL_IMAGES:
        with Image.open(os.path.join(ROOT, 'build', 'textures', name)) as im:
            alpha[name] = np.array(im.convert('RGBA'))[:, :, 3]
    return pf.resolve_centers(DATA, None, alpha_by_image=alpha)


def run_v3(patched=True, frames=(1, 20, 40)):
    resolved, clusters, cerrs = _resolve_for_eval()
    midx = _mat_index()
    objs_cache = {}
    scene = bpy.context.scene
    out = {'ok': True, 'patched': patched, 'frames': {}, 'errors': [], 'boxes': {}}
    N, M = 16, 8
    for f in frames:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        mesh_cache = {}
        eval_objs = {}
        for ob in bpy.data.objects:
            if ob.type == 'MESH':
                eo = ob.evaluated_get(dg)
                eval_objs[ob.name] = eo
                mesh_cache[ob.name] = eo.to_mesh()
        frame_boxes = []
        for key in ALL_IMAGES:
            meta = DATA['images'][key]
            W, H = meta['size']
            y0, y1, z0, z1 = meta['bounds']
            cache = {}
            ev = Ev(cache)
            for rec in [r for r in resolved if r['image'] == key]:
                u0, v0, u1, v1 = pf._padded_box(rec, meta)
                if patched and rec.get('_target_u0') is not None:
                    t0 = int(rec['_target_u0'])
                else:
                    t0 = u0
                w = u1 - u0
                ysR = [y0 + ((u0 + (j + 0.5) * w / N) / W) * (y1 - y0) for j in range(N)]
                ysL = [y0 + ((t0 + w - (j + 0.5) * w / N) / W) * (y1 - y0) for j in range(N)]
                zs = [z1 - ((v0 + (k + 0.5) * (v1 - v0) / M) / H) * (z1 - z0) for k in range(M)]
                mats = midx.get(key, set())
                colL = np.full((M, N, 3), np.nan); alpL = np.full((M, N), np.nan)
                colR = np.full((M, N, 3), np.nan); alpR = np.full((M, N), np.nan)
                raw_diff = 0.0; raw_n = 0
                for matname in mats:
                    objs = objs_cache.get(matname)
                    if objs is None:
                        objs = _objs_for({matname})
                        objs_cache[matname] = objs
                    for ob in objs:
                        me = mesh_cache.get(ob.name)
                        if me is None:
                            continue
                        cl, al, rd, rn = _sample_side(ob, me, matname, ysL, zs, 'L', dg, ev, key, patched)
                        cr, ar, rd2, rn2 = _sample_side(ob, me, matname, ysR, zs, 'R', dg, ev, key, patched)
                        m = ~np.isnan(cl[:, :, 0]) & np.isnan(colL[:, :, 0])
                        colL[m] = cl[m]; alpL[m] = al[m]
                        m = ~np.isnan(cr[:, :, 0]) & np.isnan(colR[:, :, 0])
                        colR[m] = cr[m]; alpR[m] = ar[m]
                        raw_diff = max(raw_diff, rd, rd2); raw_n += rn + rn2
                valid = (~np.isnan(colL[:, :, 0])) & (~np.isnan(colR[:, :, 0]))
                nvalid = int(valid.sum())
                if nvalid < 24:
                    frame_boxes.append({'image': key, 'label': rec['label'], 'valid': nvalid, 'skipped': True})
                    continue
                lumL = np.zeros((M, N)); lumR = np.zeros((M, N))
                for k in range(M):
                    for j in range(N):
                        al = alpL[k, j] if not np.isnan(alpL[k, j]) else 1.0
                        ar = alpR[k, j] if not np.isnan(alpR[k, j]) else 1.0
                        lumL[k, j] = _lum(colL[k, j]) * al
                        lumR[k, j] = _lum(colR[k, j]) * ar
                lr = _ncc(lumL, lumR, valid)
                valid_f = valid & valid[:, ::-1]
                lfr = _ncc(lumL, lumR[:, ::-1], valid_f)
                amask = valid & (~np.isnan(alpL)) & (~np.isnan(alpR))
                amask_f = amask & amask[:, ::-1]
                a_lr = _ncc(alpL, alpR, amask)
                a_lfr = _ncc(alpL, alpR[:, ::-1], amask_f)
                item = {'image': key, 'label': rec['label'], 'valid': nvalid,
                        'color_lr': lr, 'color_lfr': lfr, 'alpha_lr': a_lr, 'alpha_lfr': a_lfr,
                        'raw_right_max_diff': raw_diff, 'raw_right_samples': raw_n}
                frame_boxes.append(item)
                if patched:
                    if lr is None:
                        item['constant'] = True
                    elif lr < 0.99 or lfr is None or lr - lfr < 0.1:
                        out['errors'].append('F%d color fail %s:%s %s/%s' % (f, key, rec['label'], lr, lfr))
                    if a_lr is not None and not item.get('constant') and (a_lr < 0.99 or a_lfr is None or a_lr - a_lfr < 0.1):
                        out['errors'].append('F%d alpha fail %s:%s %s/%s' % (f, key, rec['label'], a_lr, a_lfr))
                else:
                    if lfr is None:
                        item['constant'] = True
                    elif lfr < 0.99 or lr is None or lfr - lr < 0.1:
                        out['errors'].append('F%d baseline fail %s:%s %s/%s' % (f, key, rec['label'], lfr, lr))
        out['frames'][f] = frame_boxes
        for eo in eval_objs.values():
            eo.to_mesh_clear()
    for f, boxes in out['frames'].items():
        for b in boxes:
            out['boxes'].setdefault('%s:%s' % (b['image'], b['label']), {})[f] = b
    out['evaluable'] = {f: sum(1 for b in bs if not b.get('skipped') and not b.get('constant')) for f, bs in out['frames'].items()}
    out['constant_boxes'] = sorted({k for k, v in out['boxes'].items() if all(b.get('constant') for b in v.values())})
    out['ok'] = not out['errors']
    return out

# ================================================================ V4 「08」几何
def _mesh_islands(me):
    n = len(me.vertices)
    adj = [[] for _ in range(n)]
    for e in me.edges:
        a, b = e.vertices
        adj[a].append(b)
        adj[b].append(a)
    seen = [False] * n
    out = []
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
        out.append(comp)
    return out


def _slash_slope(me, ids, side):
    """0 字形斜杠在屏幕 (s,t) 下的斜率；s：右舷 +Y，左舷 -Y。"""
    idset = set(ids)
    slopes = []
    for e in me.edges:
        a, b = e.vertices
        if a not in idset or b not in idset:
            continue
        ca, cb = me.vertices[a].co, me.vertices[b].co
        sa = cb.y - ca.y if side == 'R' else -(cb.y - ca.y)
        dt = cb.z - ca.z
        if abs(sa) > 0.15 and abs(dt) > 0.15:
            slopes.append(dt / sa)
    if not slopes:
        return None
    slopes.sort()
    return slopes[len(slopes) // 2]


def run_v4():
    ob = bpy.data.objects.get('MID_number_01')
    if ob is None:
        return {'ok': False, 'errors': ['missing_MID_number_01']}
    scene = bpy.context.scene
    out = {'ok': True, 'frames': {}, 'errors': []}
    for f in (1, 20, 40):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        try:
            co = np.array([(ob.matrix_world @ v.co)[:] for v in me.vertices], dtype=np.float64)
            isl = _mesh_islands(me)
            left = [x for x in isl if co[x, 0].mean() < 0]
            right = [x for x in isl if co[x, 0].mean() > 0]
            rec = {'n_verts': len(me.vertices), 'n_faces': len(me.polygons),
                   'n_islands': len(isl), 'left_verts': [len(x) for x in left], 'right_verts': [len(x) for x in right]}
            err = []
            if len(me.vertices) != 160 or len(me.polygons) != 256:
                err.append('topology_%d_%d' % (len(me.vertices), len(me.polygons)))
            if len(left) != 2 or len(right) != 2:
                err.append('island_count')
            else:
                l0 = next((x for x in left if len(x) == 32), None)
                l8 = next((x for x in left if len(x) == 48), None)
                r0 = next((x for x in right if len(x) == 32), None)
                r8 = next((x for x in right if len(x) == 48), None)
                if None in (l0, l8, r0, r8):
                    err.append('glyph_identify')
                else:
                    sL0 = float((-co[l0, 1]).mean())
                    sL8 = float((-co[l8, 1]).mean())
                    sR0 = float(co[r0, 1].mean())
                    sR8 = float(co[r8, 1].mean())
                    rec['s_left_0_8'] = [sL0, sL8]
                    rec['s_right_0_8'] = [sR0, sR8]
                    if not sL0 < sL8:
                        err.append('left_reads_80')
                    if not sR0 < sR8:
                        err.append('right_reads_80')
                    # 斜杠：object local 屏幕坐标（帧旋转不影响字形本身）
                    sl = _slash_slope(me, l0, 'L')
                    sr = _slash_slope(me, r0, 'R')
                    rec['slash_slope'] = [sl, sr]
                    if sl is None or sr is None or (sl > 0) != (sr > 0):
                        err.append('slash_slope_mismatch')
            # 世界 bbox 镜像（两岛合并）
            if len(left) == 2 and len(right) == 2:
                lall = np.concatenate([co[x] for x in left], axis=0)
                rall = np.concatenate([co[x] for x in right], axis=0)
                lb = [lall.min(0), lall.max(0)]
                rb = [rall.min(0), rall.max(0)]
                errs = [abs(lb[0][0] + rb[1][0]), abs(lb[1][0] + rb[0][0]),
                        abs(lb[0][1] - rb[0][1]), abs(lb[1][1] - rb[1][1]),
                        abs(lb[0][2] - rb[0][2]), abs(lb[1][2] - rb[1][2])]
                rec['bbox_mirror_max_err_m'] = float(max(errs))
                rec['bbox_left'] = [lb[0].tolist(), lb[1].tolist()]
                rec['bbox_right'] = [rb[0].tolist(), rb[1].tolist()]
                if max(errs) >= 0.001:
                    err.append('bbox_mirror')
            rec['errors'] = err
            if err:
                out['errors'].extend('F%d:%s' % (f, e) for e in err)
            out['frames'][f] = rec
        finally:
            ev.to_mesh_clear()
    scene.frame_set(20)
    out['ok'] = not out['errors']
    return out


# ================================================================ V5 回归
def geom_hashes():
    dg = bpy.context.evaluated_depsgraph_get()
    out = {}
    for ob in bpy.data.objects:
        if ob.type != 'MESH':
            continue
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        try:
            co = np.array([v.co[:] for v in me.vertices], dtype=np.float64)
            out[ob.name] = {'md5': md5_np(np.round(co, 5)), 'verts': len(me.vertices), 'faces': len(me.polygons)}
        finally:
            ev.to_mesh_clear()
    return out


def run_v5(patched_geom, baseline, v3=None):
    res = {'ok': True, 'errors': [], 'factor': {}, 'geometry': {}, 'right_decal': {}}
    ev = Ev({})
    for mat in bpy.data.materials:
        if not mat.use_nodes or not mat.node_tree:
            continue
        f = _find_factor(mat.node_tree)
        if f is None:
            continue
        r = {}
        for nx in (1.0, -1.0):
            ctx = {'pos': (0.0, 0.0, 0.0), 'normal': (nx, 0.0, 0.0)}
            r[nx] = ev.val(f.outputs[0], ctx)
        res['factor'][mat.name] = r
        if abs(float(r[1.0])) > 1e-9 or abs(float(r[-1.0]) - 1.0) > 1e-9:
            res['errors'].append('factor:' + mat.name)
    # 除 MID_number_01 外几何哈希不变
    bg = baseline.get('geom', {})
    changed = []
    for name, h in bg.items():
        if name == 'MID_number_01':
            continue
        cur = patched_geom.get(name)
        if cur is None or cur['md5'] != h['md5']:
            changed.append(name)
    res['geometry'] = {'n_checked': len(bg), 'changed': changed}
    if changed:
        res['errors'].append('geometry_changed:' + ','.join(changed))
    mid = patched_geom.get('MID_number_01')
    res['geometry']['mid'] = mid
    if mid is None or mid['verts'] != 160 or mid['faces'] != 256:
        res['errors'].append('mid_topology')
    # 右舷 factor=0：V3 每个右舷采样点同时求了原 T 与 port mix，必须逐点相同
    maxd = 0.0
    ns = 0
    if v3:
        for f, boxes in v3.get('frames', {}).items():
            for b in boxes:
                if 'raw_right_max_diff' in b:
                    maxd = max(maxd, float(b['raw_right_max_diff']))
                    ns += int(b.get('raw_right_samples') or 0)
    res['right_decal'] = {'max_diff': maxd, 'n_samples': ns}
    if ns == 0 or maxd > 1e-6:
        res['errors'].append('right_decal_changed')
    res['ok'] = not res['errors']
    return res


# ================================================================ V6 只读
def snap_tree(rel):
    base = os.path.join(ROOT, *rel.split('/'))
    out = {}
    for root, dirs, files in os.walk(base):
        for fn in files:
            p = os.path.join(root, fn)
            relp = os.path.relpath(p, ROOT).replace('\\', '/')
            st = os.stat(p)
            out[relp] = [st.st_size, st.st_mtime_ns]
    return out


def run_v6(before):
    after = {'epochs': snap_tree('build/epochs'), 'export': snap_tree('build/export')}
    diff = []
    for k in before:
        if before[k] != after[k]:
            a = before[k]; b = after[k]
            for path in sorted(set(a) | set(b)):
                if a.get(path) != b.get(path):
                    diff.append(k + '/' + path)
    return {'ok': not diff, 'changed': diff, 'epochs_files': len(after['epochs']), 'export_files': len(after['export'])}


# ================================================================ V7 源码路径
def run_v7():
    import importlib
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import modules.mat_ship_core as ms
    importlib.reload(ms)
    paths = ms.generate_a1a_decals()
    res = {'ok': True, 'errors': [], 'paths': {}}
    for key in ('fwd_a1a_port', 'aft_a1a_port'):
        p = paths.get(key)
        ok = bool(p and os.path.isfile(p) and os.path.getsize(p) > 0)
        res['paths'][key] = {'path': p, 'exists': ok}
        if not ok:
            res['errors'].append('missing:' + key)
    res['n_port_images'] = len(ms.PORT_TEXT_IMAGES)
    if len(ms.PORT_TEXT_IMAGES) != 8:
        res['errors'].append('port_map_size')
    # 用同一套门禁复核两张 A1.A port 图（写到临时文件，不污染产物）
    alpha = {}
    sf = os.path.join(ROOT, 'build', 'textures', 'side_fwd_pod_decal.png')
    if os.path.isfile(sf):
        with Image.open(sf) as im:
            alpha['side_fwd_pod_decal.png'] = np.array(im.convert('RGBA'))[:, :, 3]
    for key, name in (('fwd_a1a_port', 'ship_pod_a1a_decal.png'), ('aft_a1a_port', 'ship_eng_a1a_decal.png')):
        src = paths.get('fwd_a1a' if name.startswith('ship_pod') else 'aft_a1a')
        if not src:
            res['errors'].append('missing_src:' + key)
            continue
        tmp = os.path.join(ROOT, 'build', 'tmp', '_v7_' + pf.port_name(name))
        info = pf.make_port_image(src, tmp, DATA, name, alpha_by_image=alpha)
        res[key + '_gate_ok'] = bool(info.get('ok'))
        res[key + '_errors'] = info.get('errors')
        if not info.get('ok'):
            res['errors'].append('gate:' + key)
        if os.path.isfile(tmp):
            os.remove(tmp)
    res['ok'] = not res['errors']
    return res


# ================================================================ 主流程
def run_baseline_subprocess(opt):
    tmp = os.path.join(ROOT, 'build', 'tmp', '_f2_baseline_%d.json' % int(time.time()))
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    cmd = [bpy.app.binary_path, '-b', '--factory-startup', opt['baseline'],
           '--python', os.path.abspath(__file__), '--', '--mode', 'baseline', '--json-out', tmp]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    except Exception as exc:
        return {'ok': False, 'error': 'subprocess:' + repr(exc)}
    if os.path.isfile(tmp):
        try:
            with open(tmp, encoding='utf-8') as f:
                return json.load(f)
        except Exception as exc:
            return {'ok': False, 'error': 'parse:' + repr(exc)}
    tail = (p.stdout or '')[-2000:] + (p.stderr or '')[-2000:]
    return {'ok': False, 'error': 'no_json', 'tail': tail, 'returncode': p.returncode}


def main():
    opt = parse_args()
    t0 = time.time()
    if opt['mode'] == 'baseline':
        v3 = run_v3(patched=False, frames=(1, 20, 40))
        bpy.context.scene.frame_set(20)
        res = {'brief': 'F2', 'mode': 'baseline', 'ok': v3['ok'], 'v3': v3,
               'geom': geom_hashes(), 'frame': bpy.context.scene.frame_current,
               'elapsed_s': round(time.time() - t0, 2)}
        emit(res, opt['json_out'])
        return 0 if res['ok'] else 3
    before = {'epochs': snap_tree('build/epochs'), 'export': snap_tree('build/export')}
    res = {'brief': 'F2', 'mode': 'patched', 'blend': bpy.data.filepath, 'ok': True, 'errors': []}
    res['v1'] = run_v1()
    res['v2'] = run_v2()
    res['v3'] = run_v3(patched=True, frames=(1, 20, 40))
    res['v4'] = run_v4()
    pg = geom_hashes()
    baseline = run_baseline_subprocess(opt)
    res['v3_baseline'] = baseline.get('v3') if isinstance(baseline, dict) else None
    res['baseline_meta'] = {k: baseline.get(k) for k in ('ok', 'mode', 'error', 'returncode', 'elapsed_s')} if isinstance(baseline, dict) else None
    res['v5'] = run_v5(pg, baseline if isinstance(baseline, dict) else {}, res['v3'])
    res['v6'] = run_v6(before)
    res['v6']['before_counts'] = {k: len(v) for k, v in before.items()}
    res['v7'] = run_v7()
    for key in ('v1', 'v2', 'v3', 'v4', 'v5', 'v6', 'v7'):
        if not res[key].get('ok'):
            res['errors'].append(key)
    if not baseline.get('ok'):
        res['errors'].append('baseline_control')
    # 对照组的核心结论：每个框 fliplr 更高
    base_v3 = res.get('v3_baseline') or {}
    res['control_ok'] = bool(base_v3.get('ok'))
    res['ok'] = not res['errors']
    res['elapsed_s'] = round(time.time() - t0, 2)
    emit(res, opt['json_out'])
    return 0 if res['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
