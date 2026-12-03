# -*- coding: utf-8 -*-
'''锚点探针：用骨架 spec 的转换函数填 ident.json，跑真 CLI 的 gate.py ident；再删掉 anchor 跑一次。

用法：python -B probes/anchor_probe.py
产物：_out/anchor.txt / _out/anchor.json
'''
import json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
SKILL = 'X:/Document/deepseek-harness/skills/blender-reference-modeling'
SKEL = os.path.join(BASE, 'scripts', 'examples', 'project_skeleton')
ENV = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1')


def run_gate(proj, step):
    r = subprocess.run([sys.executable, '-B', os.path.join(BASE, 'scripts', 'gate.py'), step, proj],   # 跑本单改动版
                       capture_output=True, env=ENV)
    return r.returncode, (r.stdout + r.stderr).decode('utf-8', 'replace')


def node(i, p, **k):
    b = dict(id=i, name=i, parent=p, role='part', count=1, interface='i', symmetry='无', repeat='1', outline='o',
             height='h', assembly='a', surface='hard', conform=False, conform_reason='rigid', conform_why='刚性大件',
             section_along=dict(type='polyline', segments=4), section_around=dict(type='polyline', segments=3),
             level='L3', evidence=['ev.png'], inherited='none')
    b.update(k)
    return b


def main():
    proj = tempfile.mkdtemp(prefix='sk5_anchor_')
    os.makedirs(os.path.join(proj, 'ref'), exist_ok=True)
    for f in ('front.png', 'side.png'):
        open(os.path.join(proj, 'ref', f), 'wb').write(f.encode())
    open(os.path.join(proj, 'ev.png'), 'wb').write(b'evidence')      # 证据图不能是参考原图
    shutil.copy(os.path.join(SKEL, 'spec.py'), os.path.join(proj, 'spec.py'))
    sys.path.insert(0, proj)
    import spec
    c, out = run_gate(proj, 'init')
    lines, rec = [], {}
    lines.append('锚点探针（SK5-fix）')
    lines.append('项目：' + proj)
    lines.append('gate.py init exit=%d' % c)
    tpl = json.load(open(os.path.join(proj, 'gate', 'ident.json'), encoding='utf-8'))
    lines.append('init 生成的 ident.json 顶层键：' + ', '.join(sorted(tpl)))
    lines.append('模板里 anchor 的形状：' + json.dumps(tpl.get('anchor'), ensure_ascii=False)[:160])
    lines.append('')
    J = dict(object='x', refs=spec.ident_refs(), anchor=spec.ident_anchor(),
             classification={'主体': ['主视图里的甲片'], '插图': [], '标注': [], '干扰物': [], '存疑': []},
             views=spec.ident_views(), ambiguities=['无'],
             nodes=[dict(id='root', name='x', parent=None, role='assembly', count=1, level='L3', evidence=['ev.png']),
                    node('arm', 'root', role='support', surface='curved',
                         section_along=dict(type='curve'), section_around=dict(type='curve'),
                         profile_source=dict(method='silhouette_fit', views=['front']), deliver=False),
                    node('plate', 'arm'), node('hinge', 'plate', role='mount')])
    json.dump(J, open(os.path.join(proj, 'gate', 'ident.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    c1, o1 = run_gate(proj, 'ident')
    rec['pass_exit'] = c1
    rec['pass_out'] = o1.strip().splitlines()[-1] if o1.strip() else ''
    lines.append('## 1 按 spec 填好 anchor → gate.py ident')
    lines.append('    exit=%d' % c1)
    for l in o1.strip().splitlines():
        lines.append('    ' + l)
    lines.append('    填进去的 anchor：' + json.dumps(spec.ident_anchor(), ensure_ascii=False))
    lines.append('')
    J.pop('anchor')
    json.dump(J, open(os.path.join(proj, 'gate', 'ident.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    c2, o2 = run_gate(proj, 'ident')
    rec['missing_exit'] = c2
    rec['missing_msg'] = [l.strip() for l in o2.splitlines() if 'anchor' in l]
    lines.append('## 2 删掉 anchor → gate.py ident')
    lines.append('    exit=%d' % c2)
    for l in o2.strip().splitlines():
        lines.append('    ' + l)
    lines.append('')
    open(os.path.join(BASE, '_out', 'anchor.txt'), 'w', encoding='utf-8').write(chr(10).join(lines) + chr(10))
    json.dump(rec, open(os.path.join(BASE, '_out', 'anchor.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    ok = (c1 == 0 and c2 != 0 and any('anchor' in m for m in rec['missing_msg']))
    print('DSH_RESULT ' + json.dumps(dict(pass_exit=c1, missing_exit=c2, ok=ok), ensure_ascii=True))
    shutil.rmtree(proj, ignore_errors=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())