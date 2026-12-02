# -*- coding: utf-8 -*-
'''项目骨架实测：正例（世界坐标 / 尺寸 / 父级 / 枢轴位置）+ 三个反向场景 + skill 目录零新增。

用法：BLENDER_EXE=<blender> python -B probes/skeleton_probe.py
产物：_out/skeleton.txt / _out/skeleton.json
'''
import json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
SKILL = 'X:/Document/deepseek-harness/skills/blender-reference-modeling'
SKEL = os.path.join(BASE, 'scripts', 'examples', 'project_skeleton')
BLENDER = os.environ.get('BLENDER_EXE', 'blender')
GUARD = 'import sys; sys.dont_write_bytecode=True'
ENV = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1')

DUMP = '\n'.join([
    'import os, sys',
    'sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))',
    'import bpy',
    'import build',
    'code = build.main()',
    'for ob in bpy.data.objects:',
    '    if ob.name in ("Cube", "Camera", "Light"):',
    '        continue',
    '    d = ",".join("%.4f" % v for v in ob.dimensions)',
    '    loc = ",".join("%.4f" % v for v in ob.matrix_world.translation)',
    '    print("OBJ %s %s loc=%s dims=%s parent=%s" % (ob.name, ob.type, loc, d, ob.parent.name if ob.parent else None))',
    'sys.exit(code)',
])


def snapshot(root):
    s = set()
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d != '__pycache__']
        for f in fn:
            s.add(os.path.relpath(os.path.join(dp, f), root))
    return s


def run(proj):
    cmd = [BLENDER, '--background', '--factory-startup', '--python-exit-code', '1',
           '--python-expr', GUARD, '--python', os.path.join(proj, '_dump.py'),
           '--', '--skill-scripts', os.path.join(SKILL, 'scripts')]
    r = subprocess.run(cmd, cwd=proj, capture_output=True, env=ENV, timeout=1800)
    return r.returncode, (r.stdout + r.stderr).decode('utf-8', 'replace')


def copy_project(dst, edit=None):
    os.makedirs(dst, exist_ok=True)
    for f in ('spec.py', 'build.py', 'README.md'):
        shutil.copy(os.path.join(SKEL, f), os.path.join(dst, f))
    open(os.path.join(dst, '_dump.py'), 'w', encoding='utf-8').write(DUMP)
    os.makedirs(os.path.join(dst, 'ref'), exist_ok=True)
    if edit:
        edit(dst)


def main():
    root = tempfile.mkdtemp(prefix='sk4_skel_')
    lines, rec = [], {}
    lines.append('项目骨架实测（SK4-fix-rework1）')
    lines.append('骨架来源：' + SKEL)
    lines.append('')
    before = snapshot(SKILL)
    # 正例
    proj = os.path.join(root, 'ok')
    copy_project(proj)
    c, out = run(proj)
    objs = [l for l in out.splitlines() if l.startswith('OBJ ')]
    ok_line = [l for l in out.splitlines() if l.startswith('BUILD_OK')]
    rec['build_exit'] = c
    rec['build_line'] = ok_line[0] if ok_line else ''
    rec['objects'] = objs
    lines.append('## 正例：冷启动')
    lines.append('    exit=%d' % c)
    lines.append('    ' + (ok_line[0] if ok_line else '(没有 BUILD_OK)'))
    for l in objs:
        lines.append('    ' + l)
    lines.append('')
    # 枢轴位置 vs spec（mm → m）
    sys.path.insert(0, proj)
    import spec  # noqa: E402
    want = {p['name']: tuple(round(float(v) / 1000.0, 4) for v in p['location']) for p in spec.PIVOTS}
    got = {}
    for l in objs:
        if ' EMPTY ' in l:
            parts = l.split()
            got[parts[1]] = tuple(round(float(x), 4) for x in parts[3].split('=')[1].split(','))
    match = all(k in got and got[k] == v for k, v in want.items())
    rec['pivot_loc_matches_spec_m'] = match
    lines.append('## 枢轴位置 vs spec（spec 是 mm，场景应是 mm/1000）')
    for k, v in want.items():
        lines.append('    %-12s spec/1000=%s  场景=%s' % (k, v, got.get(k)))
    lines.append('    全等：%s' % match)
    lines.append('')
    sys.path.remove(proj)
    # 反例 ①：删 PIVOTS
    p1 = os.path.join(root, 'neg_missing')
    def e1(d):
        t = open(os.path.join(d, 'spec.py'), encoding='utf-8').read()
        i0 = t.index('PIVOTS = [')
        i1 = t.index(chr(10) + ']', i0) + 2          # 顶格的那个收尾括号，别被 parts=[...] 骗了
        open(os.path.join(d, 'spec.py'), 'w', encoding='utf-8').write(t[:i0] + '# PIVOTS 整段删掉' + chr(10) + t[i1:])
    copy_project(p1, e1)
    c1, o1 = run(p1)
    m1 = [l.strip() for l in o1.splitlines() if 'spec 缺字段' in l]
    rec['neg_missing_field'] = c1
    lines.append('## 反例 1：删掉 PIVOTS')
    lines.append('    exit=%d（要求非 0）  %s' % (c1, m1[0] if m1 else ''))
    lines.append('')
    # 反例 ②：父级名写错
    p2 = os.path.join(root, 'neg_parent')
    def e2(d):
        p = os.path.join(d, 'spec.py')
        t = open(p, encoding='utf-8').read().replace('parent="PIV_LID"', 'parent="PIV_NOPE"')
        open(p, 'w', encoding='utf-8').write(t)
    copy_project(p2, e2)
    c2, o2 = run(p2)
    m2 = [l.strip() for l in o2.splitlines() if '父级' in l]
    rec['neg_bad_parent'] = c2
    lines.append('## 反例 2：父级名写错')
    lines.append('    exit=%d（要求非 0）  %s' % (c2, m2[0] if m2 else ''))
    lines.append('')
    # 反例 ③：件挂到错的枢轴下 → pivot_report 判不过
    p3 = os.path.join(root, 'neg_attach')
    def e3(d):
        p = os.path.join(d, 'build.py')
        t = open(p, encoding='utf-8').read().replace(
            'rigkit.parent_keep_world(ob, by_name[p["name"]])',
            'rigkit.parent_keep_world(ob, by_name["PIV_LID"])   # 故意挂错')
        open(p, 'w', encoding='utf-8').write(t)
    copy_project(p3, e3)
    c3, o3 = run(p3)
    m3 = [l.strip() for l in o3.splitlines() if l.startswith('RIG_FAIL')]
    rec['neg_wrong_attach'] = c3
    lines.append('## 反例 3：第二个件挂到错枢轴（PIV_HANDLE 的件挂到 PIV_LID 下）')
    lines.append('    exit=%d（要求非 0）' % c3)
    for l in m3[:2]:
        lines.append('    ' + l[:160])
    lines.append('')
    after = snapshot(SKILL)
    new = sorted(after - before)
    rec['skill_dir_new_files'] = len(new)
    lines.append('## skill 目录新增文件：%d %s' % (len(new), new))
    open(os.path.join(BASE, '_out', 'skeleton.txt'), 'w', encoding='utf-8').write(chr(10).join(lines) + chr(10))
    json.dump(rec, open(os.path.join(BASE, '_out', 'skeleton.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    ok = (c == 0 and match and c1 != 0 and c2 != 0 and c3 != 0 and len(new) == 0)
    print('DSH_RESULT ' + json.dumps(dict(build_exit=c, pivot_loc_matches_spec_m=match,
                                      neg=[c1, c2, c3], skill_new=len(new), all_ok=ok), ensure_ascii=True))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())