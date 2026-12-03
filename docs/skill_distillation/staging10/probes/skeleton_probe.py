# -*- coding: utf-8 -*-
'''项目骨架实测（SK5）：冷启动 + 材质接预设 + 枢轴证据 + 反例。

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
DUMP = "import os, sys\nsys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))\nimport bpy\nimport build, spec\ncode = build.main()\nfor ob in bpy.data.objects:\n    if ob.name in ('Cube', 'Camera', 'Light'):\n        continue\n    d = ','.join('%.4f' % v for v in ob.dimensions)\n    loc = ','.join('%.4f' % v for v in ob.matrix_world.translation)\n    print('OBJ %s %s loc=%s dims=%s parent=%s' % (ob.name, ob.type, loc, d, ob.parent.name if ob.parent else None))\nfor m in bpy.data.materials:\n    if m.name.startswith('M_'):\n        print('MAT %s nodes=%d' % (m.name, len(m.node_tree.nodes) if m.node_tree else 0))\nimport rigcheck                                  # build.main() 已经把 skill 的 scripts/ 插进 sys.path\nroot = bpy.data.objects['ROOT']\nrep = rigcheck.pivot_report(root, 15.0, expect=spec.expect())\nworld = [n for p in rep['pivots'] for n in p['materials']['world']]\nprint('WORLD_MATS %d %s' % (len(world), world))\nprint('RIG %s' % ('pass' if rep['ok'] else 'fail'))\nsys.exit(code)"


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
    root = tempfile.mkdtemp(prefix='sk5_skel_')
    lines, rec = [], {}
    lines.append('项目骨架实测（SK5-fix）')
    before = snapshot(SKILL)
    proj = os.path.join(root, 'ok')
    copy_project(proj)
    c, out = run(proj)
    objs = [l for l in out.splitlines() if l.startswith('OBJ ')]
    mats = [l for l in out.splitlines() if l.startswith('MAT ')]
    world = [l for l in out.splitlines() if l.startswith('WORLD_MATS')]
    rig = [l for l in out.splitlines() if l.startswith('RIG ')]
    ok_line = [l for l in out.splitlines() if l.startswith('BUILD_OK')]
    rec['build_exit'] = c
    rec['build_line'] = ok_line[0] if ok_line else ''
    rec['materials'] = mats
    rec['world_materials'] = world[0] if world else ''
    lines.append('## 1 正例：冷启动')
    lines.append('    exit=%d' % c)
    lines.append('    ' + (ok_line[0] if ok_line else '(无 BUILD_OK)'))
    lines.extend('    ' + l for l in objs)
    lines.append('')
    lines.append('## 2 材质：走了 layered_material 预设')
    lines.extend('    ' + l for l in mats)
    lines.extend('    ' + l for l in world)
    lines.extend('    ' + l for l in rig)
    lines.append('')
    # 反例：预设名写错
    p2 = os.path.join(root, 'bad_preset')
    def e2(d):
        p = os.path.join(d, 'spec.py')
        t = open(p, encoding='utf-8').read().replace('"shell": "metal_painted"', '"shell": "no_such_preset"')
        open(p, 'w', encoding='utf-8').write(t)
    copy_project(p2, e2)
    c2, o2 = run(p2)
    msg = [l.strip() for l in o2.splitlines() if 'PRESETS' in l]
    rec['bad_preset_exit'] = c2
    lines.append('## 3 反例：把一个槽改成不存在的预设名')
    lines.append('    exit=%d（要求非 0）' % c2)
    lines.append('    ' + (msg[0][:200] if msg else '(无提示)'))
    lines.append('')
    after = snapshot(SKILL)
    new = sorted(after - before)
    rec['skill_dir_new_files'] = len(new)
    lines.append('## 4 skill 目录新增文件：%d %s' % (len(new), new))
    open(os.path.join(BASE, '_out', 'skeleton.txt'), 'w', encoding='utf-8').write(chr(10).join(lines) + chr(10))
    json.dump(rec, open(os.path.join(BASE, '_out', 'skeleton.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    nm = {l.split()[1]: int(l.split('nodes=')[1]) for l in mats}
    ok = c == 0 and c2 != 0 and len(new) == 0 and all(v > 2 for v in nm.values())
    print('DSH_RESULT ' + json.dumps(dict(build_exit=c, mats=nm, bad_exit=c2, new=len(new), ok=ok), ensure_ascii=True))
    shutil.rmtree(root, ignore_errors=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())