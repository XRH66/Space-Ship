# -*- coding: utf-8 -*-
'''新旧名等价探针：同一组参数下，正式版 roofkit 与本单改动版 roofkit 的输出逐元素相等；
  并且在改动版对象上，旧名与新名指向同一份数据 / 同一个函数。
用法：python -B probes/alias_equivalence.py   （需要 numpy；preview 从正式 scripts 目录取）
'''
import importlib.util, json, os, sys
import numpy as np

SKILL = 'X:/Document/deepseek-harness/skills/blender-reference-modeling/scripts'
HERE = os.path.dirname(os.path.abspath(__file__))
STAGED = os.path.join(os.path.dirname(HERE), 'scripts')
sys.path.insert(0, SKILL)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


def fixture():
    import math
    half, z0 = 8400.0, 10500.0
    xs = np.linspace(0, half, 1051)
    z = z0 + 1800.0 * np.clip((xs - 4000.0) / (half - 4000.0), 0, 1) ** 2
    th = np.arctan(np.gradient(z, xs))
    U = [(float(a), float(b), float(c)) for a, b, c in zip(xs, z, th)]
    zu = lambda x: float(np.interp(abs(x), xs, z))
    zt = lambda x: zu(x) + 1500.0 - 0.0 * x
    dims = dict(band_w=280.0, raft_pitch=215.0, yc_set=280.0, yc_l=1100.0, yc_r=60.0, fc_h=100.0, fc_w=100.0,
                fc_l=720.0, fc_recess=12.0, raft_embed=6.0, raft_min_y=80.0, ridge_bw=380.0, ridge_embed=220.0,
                slope_n=12, section_f=lambda s: 0.6 * s + 0.4 * s * s)
    w = dims['band_w']
    st = [(float(x), zu(x), float(x) - math.sin(t) * w, zu(x) + math.cos(t) * w, float(t))
          for x, t in zip(xs[::20], th[::20])]
    body = dict(U=U, U_ext=(half + 200, zu(half) + 150), E_ext_x=half - 300, z_under=zu,
                z_eave=lambda x: zu(x) + w, z_top=zt,
                plan_y=lambda x: -2400.0 * (1 - 0.85 * np.clip((abs(x) - 5300) / 3100, 0, 1)),
                stations=st, Hu=[(float(x), zt(x) + 600) for x in xs[::30]],
                Hl=[(float(x), zt(x)) for x in xs[::30]], eave_d=2400.0, x_cut=5000.0)
    base = dict(jl_w=240.0, jl_h=360.0, zjl_h=240.0, ts_size=(260.0, 260.0, 320.0), fan_gamma=1.0,
                fan_alpha_last=14.0, clear_min=20.0, yc_min_frac=0.15, fc_min_frac=0.25, x_cut=5000.0,
                lao_end=1200.0, zai_out=250.0)
    tr = dict(base, family='true', chong=360.0, side_blend=700.0, slope_n=12, soffit_n=8, ext_n=6,
              end_depth=2400.0, blend_tilt=500.0, drain_min=60.0, zjl_tail=1400.0,
              tail_auto=(300.0, 2000.0, 150.0), station_stride=10)
    return body, dims, base, tr


def flat(polys):
    return [(np.asarray(p, float), t) for p, t in polys]


def same_item(a, b, probe=(1000.0, 0.0)):
    """椽件的元组里有 numpy 数组、数字、字符串，还有一个高度函数 zf；逐项比，函数比在同一采样点的值。"""
    if len(a) != len(b):
        return False
    for x, y in zip(a, b):
        if callable(x) or callable(y):
            if not (callable(x) and callable(y)):
                return False
            if not np.array_equal(np.asarray(x(probe), float), np.asarray(y(probe), float)):
                return False
        elif isinstance(x, str) or isinstance(y, str):
            if x != y:
                return False
        elif not np.array_equal(np.asarray(x, float), np.asarray(y, float)):
            return False
    return True


def same_polys(a, b):
    if len(a) != len(b):
        return False, 'polys 数不同：%d vs %d' % (len(a), len(b))
    for k, ((pa, ta), (pb, tb)) in enumerate(zip(a, b)):
        if ta != tb or np.asarray(pa).shape != np.asarray(pb).shape or not np.array_equal(pa, pb):
            return False, '第 %d 个多边形不同（tag=%r/%r）' % (k, ta, tb)
    return True, '%d 个多边形逐元素相等' % len(a)


def main():
    off = load('roofkit_official', os.path.join(SKILL, 'roofkit.py'))
    new = load('roofkit_staged', os.path.join(STAGED, 'roofkit.py'))
    body, dims, base, tr = fixture()
    cases = [('true sag=1.0', dict(tr, sag=1.0), None),
             ('true sag=0.4', dict(tr, sag=0.4), None),
             ('true sag=0.0', dict(tr, sag=0.0), None),
             ('blade axis_beam=False', dict(base, family='blade', axis_beam=False, zjl_tail=2600.0), None),
             ('blade axis_beam=True', dict(base, family='blade', axis_beam=True, zjl_tail=2600.0), None)]
    rows, ok_all = [], True
    for name, par, cam in cases:
        A = off.build(body, dims, par, cam=cam)
        B = new.build(body, dims, par, cam=cam)
        ok, msg = same_polys(flat(A['polys']), flat(B['polys']))
        s_ok = A['summary'] == B['summary']
        rows.append(dict(case=name, polys_equal=bool(ok), detail=msg, summary_equal=bool(s_ok)))
        ok_all = ok_all and ok and s_ok
    # 别名：同一个对象上，旧名与新名指向同一份数据 / 同一个函数
    Kt = new.build(body, dims, dict(tr, sag=0.4))['K']                 # TrueCorner：属性别名
    Kb = new.build(body, dims, dict(base, family='blade', axis_beam=False,
                                   zjl_tail=2600.0))['K']              # BladeCorner：方法别名
    it_new = Kb.midaxis_rafter_items()
    it_old = Kb.e1_items()
    alias = dict(
        hasattr_E1=hasattr(Kt, 'E1'), hasattr_E1th=hasattr(Kt, 'E1th'),
        hasattr_e1_items=hasattr(Kb, 'e1_items'), hasattr_midaxis=hasattr(Kb, 'midaxis_rafter_items'),
        E1_array_equal=bool(np.array_equal(Kt.E1, Kt.eave_pts)),
        E1th_array_equal=bool(np.array_equal(Kt.E1th, Kt.eave_th)),
        e1_items_func_same=bool(getattr(Kb.e1_items, '__func__', None) is type(Kb).midaxis_rafter_items),
        items_equal=bool(len(it_old) == len(it_new) and len(it_old) > 0
                         and all(same_item(a, b) for a, b in zip(it_old, it_new))),
        items_count=len(it_old),
    )
    v = np.array(Kt.eave_pts).copy() * 0
    Kt.E1 = v                                    # 旧名赋值也要能用（setter）
    alias['E1_setter_ok'] = bool(np.array_equal(Kt.eave_pts, v))
    Kt.eave_pts = np.array(Kt.E1) + 1.0
    alias['E1_getter_follows'] = bool(np.array_equal(Kt.E1, Kt.eave_pts))
    ok_all = ok_all and all(v_ for v_ in alias.values())
    print(json.dumps(dict(cases=rows, alias=alias, all_ok=ok_all), ensure_ascii=False, indent=1))
    return 0 if ok_all else 1


if __name__ == '__main__':
    sys.exit(main())