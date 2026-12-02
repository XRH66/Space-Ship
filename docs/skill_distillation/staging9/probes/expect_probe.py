# -*- coding: utf-8 -*-
'''expect 探针：三级串联枢轴（ROOT → PIV_A → PIV_B → PIV_C，每级挂一个件），
比两种写法——「每个枢轴列整棵子树」（文档写法）与「只列自己那级」（会判失败）。

用法：BLENDER_EXE=<blender> python -B probes/expect_probe.py
产物：_out/expect.txt / _out/expect.json
'''
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
SKILL = 'X:/Document/deepseek-harness/skills/blender-reference-modeling/scripts'
BLENDER = os.environ.get('BLENDER_EXE', 'blender')
ENV = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1')

BODY = "import json\nimport bpy\nimport sys\nsys.path.insert(0, SKILL_SCRIPTS)\nimport meshbuild, build_bpy, rigkit, rigcheck\n\ncol = bpy.context.scene.collection\nroot = rigkit.make_empty('ROOT', (0, 0, 0), col)\n\ndef box(name, slot_off, pivot):\n    e = meshbuild.Collector()\n    meshbuild.box(e, -0.2 + slot_off, 0.2 + slot_off, -0.1, 0.1, 0.0, 0.4, 'm')\n    ob = build_bpy.finish(name, e, col, {'m': None})\n    rigkit.parent_keep_world(ob, pivot)\n    return ob\n\npa = rigkit.add_pivot('PIV_A', (0.0, 0.0, 0.0), 'Z', parent=root, range_deg=(0, 90))\npb = rigkit.add_pivot('PIV_B', (0.5, 0.0, 0.0), 'Z', parent=pa, range_deg=(0, 90))\npc = rigkit.add_pivot('PIV_C', (1.0, 0.0, 0.0), 'Z', parent=pb, range_deg=(0, 90))\nbox('M_A', 0.0, pa)\nbox('M_B', 0.5, pb)\nbox('M_C', 1.0, pc)\n\ngood = {'PIV_A': ['M_A', 'M_B', 'M_C'], 'PIV_B': ['M_B', 'M_C'], 'PIV_C': ['M_C']}\nbad = {'PIV_A': ['M_A'], 'PIV_B': ['M_B'], 'PIV_C': ['M_C']}\n\nres = {}\nfor label, exp in (('good', good), ('bad', bad)):\n    r = rigcheck.pivot_report(root, 15.0, expect=exp)\n    res[label] = dict(ok=bool(r['ok']),\n                      pivots=[dict(name=p['name'], ok=bool(p['ok']), missing=p['missing'],\n                                   unexpected=p['unexpected'], desc=p['descendant_meshes']) for p in r['pivots']])\nprint('DSH_RESULT ' + json.dumps(res))"


def main():
    tmp = tempfile.mkdtemp(prefix='sk4_exp_')
    p = os.path.join(tmp, 'e.py')
    open(p, 'w', encoding='utf-8').write('SKILL_SCRIPTS = %r' % SKILL + chr(10) + BODY)
    r = subprocess.run([BLENDER, '--factory-startup', '-b', '--python-exit-code', '1',
                        '--python-expr', 'import sys; sys.dont_write_bytecode=True', '--python', p],
                       capture_output=True, env=ENV, timeout=900)
    out = (r.stdout + r.stderr).decode('utf-8', 'replace')
    line = [l for l in out.splitlines() if l.startswith('DSH_RESULT ')]
    rec = json.loads(line[0][len('DSH_RESULT '):]) if line else {}
    lines = ['expect 探针（SK4-fix-rework1）',
             '场景：ROOT → PIV_A → PIV_B → PIV_C（串联），每级挂一个盒件 M_A / M_B / M_C',
             'exit=%d' % r.returncode, '']
    for key, title in (('good', '文档写法：每个枢轴列整棵子树'), ('bad', '错写法：只列自己那级')):
        d = rec.get(key, {})
        lines.append('## %s → ok=%s' % (title, d.get('ok')))
        for pv in d.get('pivots', []):
            lines.append('    %-8s ok=%-5s 子树=%-18s missing=%s unexpected=%s'
                         % (pv['name'], pv['ok'], ','.join(pv['desc']), pv['missing'], pv['unexpected']))
        lines.append('')
    open(os.path.join(BASE, '_out', 'expect.txt'), 'w', encoding='utf-8').write(chr(10).join(lines) + chr(10))
    json.dump(rec, open(os.path.join(BASE, '_out', 'expect.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('DSH_RESULT ' + json.dumps(dict(good=rec.get('good', {}).get('ok'), bad=rec.get('bad', {}).get('ok')), ensure_ascii=True))
    return 0 if (rec.get('good', {}).get('ok') is True and rec.get('bad', {}).get('ok') is False) else 1


if __name__ == '__main__':
    sys.exit(main())