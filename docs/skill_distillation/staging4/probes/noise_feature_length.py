# -*- coding: utf-8 -*-
'''
noise_feature_length: 实测 Noise Texture 的特征长度与 Scale 的关系。

用途：给 references/materials.md 与 references/blender-api.md 第 28 条提供可复跑读数。

做法（空场景，不存 .blend）：
  1. 立一块长条平面，Emission 直接把 Noise 的 Fac 打进画面；正交相机沿 -Z 让每个像素恰好
     对应物体空间的一个采样点（横向 4096 点 = 一条直线，纵向 64 行并排）。
  2. 渲成 32 位线性 EXR 读回像素；先用一条线性斜坡走同一套流水线标定「像素 ↔ 物体空间」。
  3. 逐个位置量：一般位置（每行的 y、z 都按非整数错开）/ 格面（z ≡ 0）/ 半格（z = 0.5 / Scale）。
     梯度噪声在整数格面与半格面上的统计特性与一般位置不同，所以三个位置都要报。
  4. 逐行算自相关（协方差按 n - lag 无偏归一），再对行取平均与标准差。

特征长度定义：自相关第一次降到 1/e 的滞后距离；第一次过零点只作对照，同样按一般位置报。

用法：
    blender -b --factory-startup --python noise_feature_length.py
产物：
    staging4/_out/noise_feature_length.json   三个位置 x 5 个 Scale x 2 个 Detail 的读数
    staging4/_out/noise_feature_length.md     读数表
    staging4/_out/probe/*.exr                 中间渲染，跑完删除（脚本可重跑，随时重现）
'''
import sys
import os
import json
import math
import numpy as np
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.path.join(os.path.dirname(HERE), '_out')
PROBEDIR = os.path.join(OUTDIR, 'probe')

W = 4096                      # 横向像素 = 每条直线的采样点数
HGT = 64                      # 纵向像素 = 并排的独立直线条数（要求 >= 64）
L = 8.0                       # 物体空间采样线长度（米）
SHEAR = 200.0                 # 逐行 x 偏移（对象单位 / 物体空间 y）：让各行在 x 方向也互相独立
SCALES = [1.0, 2.0, 5.0, 10.0, 20.0]
DETAILS = [0.0, 2.0]          # 0 = 单倍频；2 = Blender 默认值
THR = 1.0 / math.e

# 三个采样位置。ay / cz / z0 都是物体空间量：
#   y' = (1 + ay) * y,  z' = z0 + cz * y
# 一般位置：y、z 每行都按非整数错开，用 3 组合成种子，取它们的均值当「一般位置」；
# 格面：全部落在整数格面 z = 0；半格：z = 0.5 / Scale（z * Scale = 0.5，仍是格对齐面）。
# 种子参数都是无理数附近的值，避免落回某个共同的格；y' 与 z' 的最大位移见报告（< 1000 个噪声单位）。
SEEDS = [
    dict(ay=500.0, cz=120.0, z0=0.314159, label='一般位置 #1'),
    dict(ay=700.0, cz=233.0, z0=0.707107, label='一般位置 #2'),
    dict(ay=353.0, cz=317.0, z0=0.193847, label='一般位置 #3'),
]
POSITIONS = [(('general', i), dict(group='general', **s)) for i, s in enumerate(SEEDS)]
POSITIONS += [
    (('lattice', 0), dict(group='lattice', ay=0.0, cz=0.0, z0=0.0, label='格面 z=0')),
    (('half', 0), dict(group='half', ay=0.0, cz=0.0, z0=None, label='半格 z=0.5/Scale')),
]


def reset_scene():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for me in list(bpy.data.meshes):
        bpy.data.meshes.remove(me)
    for ma in list(bpy.data.materials):
        bpy.data.materials.remove(ma)


def build_stage(z0=0.0, cz=0.0):
    '''一块沿 y 方向倾斜的平面：z = z0 + cz * y。每个像素行 = 一条 z 为常数的直线。'''
    sc = bpy.context.scene
    hy = (L * HGT / W) / 2.0
    z_lo, z_hi = z0 - cz * hy, z0 + cz * hy
    me = bpy.data.meshes.new('PROBE_Plane')
    me.from_pydata([(-L / 2, -hy, z_lo), (L / 2, -hy, z_lo), (L / 2, hy, z_hi), (-L / 2, hy, z_hi)], [], [(0, 1, 2, 3)])
    me.update()
    ob = bpy.data.objects.new('PROBE_Plane', me)
    sc.collection.objects.link(ob)
    cam = bpy.data.objects.new('PROBE_Cam', bpy.data.cameras.new('PROBE_Cam'))
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = L                # 横向像素更多，ortho_scale 就是横向视野宽度
    cam.data.clip_start = 0.001
    cam.data.clip_end = 100.0
    cam.location = (0.0, 0.0, 50.0)         # 远在倾斜面上方，仍沿 -Z 看
    cam.rotation_euler = (0.0, 0.0, 0.0)
    sc.collection.objects.link(cam)
    sc.camera = cam

    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 1
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.use_denoising = False
    sc.cycles.filter_width = 0.01           # 近似点采样：像素中心取值，不做邻域混合
    sc.cycles.max_bounces = 0
    sc.render.resolution_x = W
    sc.render.resolution_y = HGT
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.render.use_border = False
    sc.render.use_file_extension = False
    sc.render.image_settings.file_format = 'OPEN_EXR'
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.image_settings.color_depth = '32'
    sc.render.image_settings.exr_codec = 'ZIP'
    sc.view_settings.view_transform = 'Raw'  # 不叠显示用的 sRGB 传递曲线
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = 0.0
    sc.view_settings.gamma = 1.0
    return sc, ob


def new_material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Strength'].default_value = 1.0
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    tc = nt.nodes.new('ShaderNodeTexCoord')
    return m, nt, em, tc


def mapped_coord(nt, tc, ay):
    '''物体坐标 (x, y, z) -> (x + SHEAR*y, (1+ay)*y, z)：行内仍是沿 x 的等距直线。'''
    scale = nt.nodes.new('ShaderNodeVectorMath')
    scale.operation = 'MULTIPLY'
    nt.links.new(tc.outputs['Object'], scale.inputs[0])
    scale.inputs[1].default_value = (1.0, 1.0 + ay, 1.0)
    sh = nt.nodes.new('ShaderNodeVectorMath')
    sh.operation = 'MULTIPLY'
    nt.links.new(tc.outputs['Object'], sh.inputs[0])
    sh.inputs[1].default_value = (0.0, float(SHEAR), 0.0)
    add = nt.nodes.new('ShaderNodeVectorMath')
    add.operation = 'ADD'
    nt.links.new(scale.outputs[0], add.inputs[0])
    nt.links.new(sh.outputs[0], add.inputs[1])
    return add.outputs[0]


def mat_noise(name, scale, detail, ay=0.0):
    m, nt, em, tc = new_material(name)
    nd = nt.nodes.new('ShaderNodeTexNoise')
    nd.noise_dimensions = '3D'
    nt.links.new(mapped_coord(nt, tc, ay), nd.inputs['Vector'])
    nd.inputs['Scale'].default_value = scale
    nd.inputs['Detail'].default_value = detail
    nd.inputs['Roughness'].default_value = 0.5
    nd.inputs['Distortion'].default_value = 0.0
    nt.links.new(nd.outputs['Fac'], em.inputs['Color'])
    return m


def mat_ramp(name):
    '''流水线标定用：把物体空间 x 线性映到 0..1。'''
    m, nt, em, tc = new_material(name)
    sp = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sp.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.clamp = True
    nt.links.new(sp.outputs['X'], mr.inputs['Value'])
    mr.inputs['From Min'].default_value = -L / 2
    mr.inputs['From Max'].default_value = L / 2
    mr.inputs['To Min'].default_value = 0.0
    mr.inputs['To Max'].default_value = 1.0
    nt.links.new(mr.outputs['Result'], em.inputs['Color'])
    return m


def render_rows(ob, mat, path):
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path)
    w, h = img.size
    arr = np.array(img.pixels[:], dtype=np.float64).reshape(h, w, 4)
    bpy.data.images.remove(img)
    return arr[:, :, 0]


def row_acf(v):
    '''单行自相关：协方差按 (n - lag) 无偏归一，再除以 lag 0。'''
    n = len(v)
    x = v - v.mean()
    f = np.fft.rfft(x, 2 * n)
    ac = np.fft.irfft(f * np.conj(f))[:n]
    lags = np.arange(n)
    return (ac / np.maximum(n - lags, 1)) / (ac[0] / n)


def first_cross(curve, thr):
    '''第一次跌破 thr 的滞后位置，相邻两点线性插值到小数。'''
    below = np.flatnonzero(curve[1:] < thr)
    if len(below) == 0:
        return float('nan')
    i = int(below[0]) + 1
    a, b = curve[i - 1], curve[i]
    t = 0.0 if a == b else (a - thr) / (a - b)
    return (i - 1) + t


def measure(ob, scale, detail, dx, path, ay=0.0):
    rows = render_rows(ob, mat_noise('PROBE_Noise', scale, detail, ay), path)
    per_e = np.array([first_cross(row_acf(r), THR) for r in rows])
    per_z = np.array([first_cross(row_acf(r), 0.0) for r in rows])
    tau_e = float(np.nanmean(per_e))
    tau_z = float(np.nanmean(per_z))
    len_e = tau_e * dx
    return dict(
        detail=detail,
        scale=scale,
        tau_1e_samples=tau_e,
        tau_1e_row_std=float(np.nanstd(per_e)),
        tau_1e_se=float(np.nanstd(per_e) / math.sqrt(len(per_e))),
        len_1e=len_e,
        const_1e=len_e * scale,
        const_1e_row_std=float(np.nanstd(per_e) * dx * scale),
        const_zero=tau_z * dx * scale,
        samples_per_len=len_e / dx,
        fac_min=float(rows.min()),
        fac_max=float(rows.max()),
    )


def main():
    os.makedirs(PROBEDIR, exist_ok=True)
    reset_scene()
    sc, ob = build_stage(0.0, 0.0)
    dx = L / W

    # --- 1 流水线标定
    ramp = render_rows(ob, mat_ramp('PROBE_Ramp'), os.path.join(PROBEDIR, 'calib.exr'))
    prof = ramp.mean(axis=0)
    xs = np.arange(W, dtype=np.float64)
    slope, intercept = np.polyfit(xs, prof, 1)
    dx_meas = float(slope * L)
    resid = float(np.max(np.abs(prof - (slope * xs + intercept))))
    calib = dict(nominal_dx=dx, measured_dx=dx_meas, rel_err=float(abs(dx_meas - dx) / dx),
                 max_abs_residual=resid, linear_ok=bool(abs(dx_meas - dx) / dx < 1e-3 and resid < 2e-3))

    # --- 2 三个位置 x 5 个 Scale x 2 个 Detail
    reads = {}
    for pos, cfg in POSITIONS:
        key = '%s#%d' % pos
        reads[key] = []
        for det in DETAILS:
            for s in SCALES:
                z0 = cfg['z0'] if cfg['z0'] is not None else 0.5 / s
                reset_scene()
                sc2, ob2 = build_stage(z0, cfg['cz'])
                p = os.path.join(PROBEDIR, 'n_%s_d%g_s%g.exr' % (key.replace('#', '_'), det, s))
                reads[key].append(measure(ob2, s, det, dx_meas, p, cfg['ay']))

    # 一般位置 = 3 组合成种子的均值；其余位置只有一组
    groups = {}
    for key, cfg in [(('%s#%d' % p), c) for p, c in POSITIONS]:
        groups.setdefault(cfg['group'], []).append((key, cfg))
    summary = {}
    for g, members in groups.items():
        summary[g] = {}
        for det in DETAILS:
            per_seed = []
            for key, cfg in members:
                sub = [r for r in reads[key] if r['detail'] == det]
                per_seed.append(dict(
                    key=key,
                    const_1e=float(np.mean([r['const_1e'] for r in sub])),
                    const_1e_at_scale5=float([r['const_1e'] for r in sub if r['scale'] == 5.0][0]),
                    const_zero=float(np.mean([r['const_zero'] for r in sub])),
                    per_scale=[r['const_1e'] for r in sub],
                    row_std=[r['const_1e_row_std'] for r in sub],
                ))
            summary[g]['detail_%g' % det] = dict(
                const_1e=float(np.mean([p['const_1e'] for p in per_seed])),
                const_1e_min=float(min(p['const_1e_at_scale5'] for p in per_seed)),
                const_1e_max=float(max(p['const_1e_at_scale5'] for p in per_seed)),
                const_1e_at_scale5=float(np.mean([p['const_1e_at_scale5'] for p in per_seed])),
                const_zero=float(np.mean([p['const_zero'] for p in per_seed])),
                seeds=per_seed,
            )

    res = dict(
        blender=bpy.app.version_string,
        scene='empty (factory startup); 1 tilted plane + 1 ortho camera; Cycles CPU; 1 sample; filter_width 0.01; EXR 32-bit',
        line_length_m=L,
        samples_per_line=W,
        parallel_lines=HGT,
        shear=SHEAR,
        definition='1/e',
        calibration=calib,
        positions={('%s#%d' % p): dict(cfg) for p, cfg in POSITIONS},
        summary=summary,
        reads=reads,
    )
    with open(os.path.join(OUTDIR, 'noise_feature_length.json'), 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)

    nl = chr(10)
    g0 = summary['general']['detail_0']
    g2 = summary['general']['detail_2']
    md = []
    md.append('# 程序化噪声的特征长度：实测读数' + nl)
    md.append('探针 `probes/noise_feature_length.py`｜Blender ' + str(bpy.app.version_string) + '｜空场景 + Cycles CPU + 32 位线性 EXR' + nl)
    md.append('特征长度定义：**自相关第一次降到 1/e 的滞后距离**；过零点口径只作对照。常数 = 特征长度 x Scale。' + nl)
    md.append('标定：线性斜坡残差 %.2e；斜率换算得 %.9f 物体空间单位/像素（名义 %.9f）。' % (resid, dx_meas, dx) + nl)
    md.append('采样：每条 Scale 沿 %g m 直线取 %d 点，画面 %d 行并排、逐行错开（x += %g y）。一般位置另把 y 拉成 (1+ay) 倍、z 抬成 z0 + cz y，用 3 组合成种子取均值；格面 z = 0；半格 z = 0.5 / Scale。' % (L, W, HGT, SHEAR) + nl)
    md.append('**结论（一般位置）**：Detail 0 = **%.2f**，Detail 2 = **%.2f**。' % (g0['const_1e'], g2['const_1e']) + nl)
    md.append('| Detail | 位置 | 常数 | Scale = 5 的值 | 过零点口径 |')
    md.append('|---|---|---|---|---|')
    for det in DETAILS:
        for group in ('general', 'lattice', 'half'):
            v = summary[group]['detail_%g' % det]
            md.append('| %g | %s | %.4f | %.4f | %.4f |' % (det, dict(general='一般位置', lattice='格面 z=0', half='半格 z=0.5/Scale')[group],
                                                          v['const_1e'], v['const_1e_at_scale5'], v['const_zero']))
    md.append('')
    md.append('**一般位置：三组种子的离散**（同一台机器、同一套估计器）' + nl)
    md.append('| Detail | 种子 | 常数（5 个 Scale 均值） | Scale = 5 | 逐行标准差的均值 |')
    md.append('|---|---|---|---|---|')
    for det in DETAILS:
        v = summary['general']['detail_%g' % det]
        for i, s in enumerate(v['seeds']):
            md.append('| %g | %s | %.4f | %.4f | %.4f |' % (det, SEEDS[i]['label'], s['const_1e'], s['const_1e_at_scale5'], float(np.mean(s['row_std']))))
    md.append('')
    md.append('**一般位置逐 Scale 明细**（三组种子平均）' + nl)
    md.append('| Detail | Scale | 特征长度 | 长度 x Scale | 每特征采样点数 |')
    md.append('|---|---|---|---|---|')
    for det in DETAILS:
        v = summary['general']['detail_%g' % det]
        for si, sc in enumerate(SCALES):
            consts = [s['per_scale'][si] for s in v['seeds']]
            lens = [c / sc for c in consts]
            key = 'general#0'
            samples = [r['samples_per_len'] for r in reads[key] if r['detail'] == det and r['scale'] == sc][0]
            md.append('| %g | %g | %.5f | %.4f | %.1f |' % (det, sc, float(np.mean(lens)), float(np.mean(consts)), samples))
    md.append('')
    md.append('- 格面（z ≡ 0）比一般位置低约 %.0f%%，半格（z = 0.5/Scale）比一般位置高约 %.0f%%——梯度噪声在格对齐面上的统计特性与一般位置不同。'
              % (100 * (1 - summary['lattice']['detail_0']['const_1e'] / g0['const_1e']),
                 100 * (summary['half']['detail_0']['const_1e'] / g0['const_1e'] - 1)))
    md.append('- 逐行标准差是同一位置内 %d 条独立直线的离散，衡量估计本身的抖动；位置间的差异见上面两行。' % HGT)
    fmin = min(r['fac_min'] for k in reads for r in reads[k])
    fmax = max(r['fac_max'] for k in reads for r in reads[k])
    md.append('- Fac 实测范围：全表 %.3f - %.3f。' % (fmin, fmax))
    with open(os.path.join(OUTDIR, 'noise_feature_length.md'), 'w', encoding='utf-8') as f:
        f.write(nl.join(md))
    for nm in sorted(os.listdir(PROBEDIR)):
        os.remove(os.path.join(PROBEDIR, nm))
    os.rmdir(PROBEDIR)

    print('DSH_RESULT ' + json.dumps(res, ensure_ascii=True))


if __name__ == '__main__':
    main()