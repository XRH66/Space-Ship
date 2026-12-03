# -*- coding: utf-8 -*-
'''anchor 数值必须有限：NaN / Infinity 写进 ident.json 后，gate.py ident 要判不过。'''
import json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
GATE = os.path.join(BASE, 'scripts', 'gate.py')
ENV = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1')


def node(i, p, **k):
    b = dict(id=i, name=i, parent=p, role='part', count=1, interface='i', symmetry='无', repeat='1', outline='o',
             height='h', assembly='a', surface='hard', conform=False, conform_reason='rigid', conform_why='刚性大件',
             section_along=dict(type='polyline', segments=4), section_around=dict(type='polyline', segments=3),
             level='L3', evidence=['ev.png'], inherited='none')
    b.update(k)
    return b


def main():
    proj = tempfile.mkdtemp(prefix='sk5_fin_')
    open(os.path.join(proj, 'ref.png'), 'wb').write(b'r')
    open(os.path.join(proj, 'ev.png'), 'wb').write(b'e')
    subprocess.run([sys.executable, '-B', GATE, 'init', proj], capture_output=True, env=ENV)
    base_ident = dict(object='x', refs=['ref.png'], classification={'主体': ['a'], '插图': [], '标注': [], '干扰物': [], '存疑': []},
                      views=[dict(id='v1', ref='ref.png', region='全图', facing='正视', use='primary')], ambiguities=['无'],
                      nodes=[dict(id='root', name='x', parent=None, role='assembly', count=1, level='L3', evidence=['ev.png']),
                             node('plate', 'root')])
    good = dict(what='整件高', value=1200.0, unit='mm', how='front 图顶边到底边', basis='0.62 px/mm，标尺回代',
                error_budget=6.0, checks=[dict(what='底宽', value=1800.0, source='side 图')])
    lines, rec = [], {}
    lines.append('anchor 有限性探针（SK5-fix-rework1）')
    lines.append('')
    for tag, mut in (('正常值', lambda A: None), ('value = NaN', lambda A: A.update(value=float('nan'))),
                     ('value = Infinity', lambda A: A.update(value=float('inf'))),
                     ('error_budget = NaN', lambda A: A.update(error_budget=float('nan'))),
                     ('checks[0].value = Infinity', lambda A: A['checks'][0].update(value=float('inf')))):
        A = json.loads(json.dumps(good))
        mut(A)
        J = dict(base_ident, anchor=A)
        p = os.path.join(proj, 'gate', 'ident.json')
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(J, f, ensure_ascii=False, indent=1)      # json 会写出 NaN / Infinity 两个字面量
        r = subprocess.run([sys.executable, '-B', GATE, 'ident', proj], capture_output=True, env=ENV)
        out = (r.stdout + r.stderr).decode('utf-8', 'replace')
        errs = [l.strip() for l in out.splitlines() if l.strip().startswith('-')]
        rec[tag] = dict(exit=r.returncode, errors=errs[:2])
        lines.append('## %s → exit=%d' % (tag, r.returncode))
        for e in errs[:3]:
            lines.append('    ' + e)
        raw = [l for l in open(p, encoding='utf-8').read().splitlines() if 'NaN' in l or 'Infinity' in l]
        if raw:
            lines.append('    （文件里确实是这两个字面量：%s）' % raw[0].strip()[:70])
        lines.append('')
    open(os.path.join(BASE, '_out', 'anchor_finite.txt'), 'w', encoding='utf-8').write(chr(10).join(lines) + chr(10))
    json.dump(rec, open(os.path.join(BASE, '_out', 'anchor_finite.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    ok = (rec['正常值']['exit'] == 0 and all(v['exit'] != 0 for k, v in rec.items() if k != '正常值'))
    print('DSH_RESULT ' + json.dumps(dict((k, v['exit']) for k, v in rec.items()), ensure_ascii=True))
    print('DSH_OK ' + str(ok))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())