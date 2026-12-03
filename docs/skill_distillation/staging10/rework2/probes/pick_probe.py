# -*- coding: utf-8 -*-
'''Pick Instance 场景探针（SK5-fix-rework2）：每点只放一件时，套号判不出必须 SET_UNKNOWN、不许套内放行。

用法：BLENDER_EXE=<blender> python -B probes/pick_probe.py
产物：_out/pick.txt / _out/pick.json
'''
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
SCRIPT = os.path.join(BASE, 'scripts', 'audit_instances.py')
BLENDER = os.environ.get('BLENDER_EXE', 'blender')
GUARD = 'import sys; sys.dont_write_bytecode=True'
ENV = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1')


def run(blend, args, tmp):
    cmd = [BLENDER, '--factory-startup', '-b', blend, '--python-exit-code', '1', '--python-expr', GUARD,
           '--python', SCRIPT, '--'] + args
    r = subprocess.run(cmd, cwd=tmp, capture_output=True, env=ENV, timeout=900)
    out = (r.stdout + r.stderr).decode('utf-8', 'replace')
    data = {}
    for l in out.splitlines():
        if l.startswith('INSTANCES'):
            data = json.loads(l[len('INSTANCES'):])
        elif l.startswith('OBJECTS'):
            data = json.loads(l[len('OBJECTS'):])
    return r.returncode, data


def main():
    tmp = tempfile.mkdtemp(prefix='sk5_pick_')
    B = dict(BLENDER=BLENDER)
    for script, mode, name in (('mk_kit.py', None, 'kit'), ('mk_gn.py', 'pick', 'pick'), ('mk_gn.py', 'three', 'three')):
        args = [BLENDER, '-b', '--factory-startup', '--python-exit-code', '1', '--python-expr', GUARD,
                '--python', os.path.join(BASE, script), '--']
        args += ([mode] if mode else []) + [os.path.join(tmp, name + '.blend')]
        subprocess.run(args, capture_output=True, env=ENV, timeout=900)
    lines, rec = [], {}
    lines.append('Pick Instance 场景探针（SK5-fix-rework2）')
    lines.append('pick：两个点各放一件（DOU / GONG），两件斜向穿插，属于两个套；three：三个点各放一整套。')
    lines.append('')

    def case(tag, blend, args, carriers):
        code, d = run(os.path.join(tmp, blend), carriers + args, tmp)
        lines.append('## ' + tag)
        lines.append('    args: ' + ' '.join(carriers + args))
        lines.append('    exit=%d' % code)
        lines.append('    verdict=%s overlap_pairs=%s allowed_total=%s' % (d.get('verdict'), d.get('overlap_pairs'), d.get('allowed_total')))
        lines.append('    by_pair=' + json.dumps(d.get('by_pair'), ensure_ascii=False))
        lines.append('    allowed_contacts=' + json.dumps(d.get('allowed_contacts'), ensure_ascii=False))
        if d.get('warnings'):
            lines.append('    warnings=' + json.dumps(d['warnings'], ensure_ascii=False))
        lines.append('')
        return code, d

    lines.append('=' * 56)
    lines.append('## pick（每点一件）')
    lines.append('')
    c0, d0 = case('1 不带白名单', 'pick.blend', [], ['CARRIER'])
    c1, d1 = case('2 --allow DOU,GONG', 'pick.blend', ['--allow', 'DOU,GONG'], ['CARRIER'])
    c2, d2 = case('3 --allow-cross DOU,GONG', 'pick.blend', ['--allow-cross', 'DOU,GONG'], ['CARRIER'])
    rec['pick'] = dict(no_allow=d0.get('verdict'), no_allow_key=list((d0.get('by_pair') or {})),
                       allow_same=d1.get('verdict'), allow_same_total=d1.get('allowed_total'),
                       allow_cross=d2.get('verdict'), allow_cross_total=d2.get('allowed_total'),
                       warnings=(d0.get('warnings') or [])[:1])
    lines += ['=' * 56, '## 回归：kit（集合实例空物体，两套）', '']
    c3, d3 = case('4 kit 不带白名单', 'kit.blend', [], ['SET1', 'SET2'])
    c4, d4 = case('5 kit --allow DOU,GONG', 'kit.blend', ['--allow', 'DOU,GONG'], ['SET1', 'SET2'])
    kcross = [','.join(k.replace('（跨套）', '').split(' × ')) for k in (d4.get('by_pair') or {}) if '跨套' in k]
    kargs = ['--allow', 'DOU,GONG']
    for k in kcross:
        kargs += ['--allow-cross', k]
    c4b, d4b = case('6 kit 套内 + 跨套全覆盖', 'kit.blend', kargs, ['SET1', 'SET2'])
    rec['kit'] = dict(no_allow=d3.get('verdict'), allow=d4.get('verdict'), allowed=d4.get('allowed_contacts'),
                       cross_left=sorted(d4.get('by_pair') or {}), cover=d4b.get('verdict'))
    lines += ['=' * 56, '## 回归：three（三个点各放一整套）', '']
    c5, d5 = case('7 three 不带白名单', 'three.blend', [], ['CARRIER'])
    c6, d6 = case('8 three --allow DOU,GONG', 'three.blend', ['--allow', 'DOU,GONG'], ['CARRIER'])
    cross = [','.join(k.replace('（跨套）', '').split(' × ')) for k in (d6.get('by_pair') or {}) if '跨套' in k]
    args7 = ['--allow', 'DOU,GONG']
    for k in cross:
        args7 += ['--allow-cross', k]
    c7, d7 = case('9 three 套内 + 跨套全覆盖', 'three.blend', args7, ['CARRIER'])
    rec['gn_three'] = dict(no_allow=d5.get('verdict'), allow=d6.get('verdict'),
                           allowed=d6.get('allowed_contacts'), cover=d7.get('verdict'))
    lines += ['=' * 56, '## 回归：对象模式', '']
    c8, d8 = case('10 kit --objects DOU GONG --allow DOU,GONG', 'kit.blend',
                  ['--objects', 'DOU', 'GONG', '--allow', 'DOU,GONG'], [])
    rec['objects'] = dict(verdict=d8.get('verdict'), allowed=d8.get('allowed_contacts'))
    open(os.path.join(BASE, '_out', 'pick.txt'), 'w', encoding='utf-8').write(chr(10).join(lines) + chr(10))
    json.dump(rec, open(os.path.join(BASE, '_out', 'pick.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    ok = (rec['pick']['no_allow'] == 'fail' and rec['pick']['allow_same'] == 'fail'
          and rec['pick']['allow_cross'] == 'fail' and bool(rec['pick']['warnings'])
          and rec['kit']['no_allow'] == 'fail'
          and rec['kit']['allow'] == 'fail' and rec['kit']['allowed'] == {'DOU × GONG': 2} and rec['kit']['cover'] == 'pass'
          and rec['gn_three']['no_allow'] == 'fail' and rec['gn_three']['allow'] == 'fail'
          and rec['gn_three']['cover'] == 'pass' and rec['objects']['verdict'] == 'pass')
    print('DSH_RESULT ' + json.dumps(dict(rec, ok=ok), ensure_ascii=True))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())