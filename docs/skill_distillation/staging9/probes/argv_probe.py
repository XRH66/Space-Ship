# -*- coding: utf-8 -*-
'''参数探针：audit_instances 的 --out / --json / --bogus，以及其它脚本对未知参数的反应。

用法：BLENDER_EXE=<blender> python -B probes/argv_probe.py
产物：_out/argv_probe.txt / _out/argv_probe.json
'''
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
STAGED = os.path.join(BASE, 'scripts')
OFFICIAL = 'X:/Document/deepseek-harness/skills/blender-reference-modeling/scripts'
OUT = os.path.join(BASE, '_out')
BLENDER = os.environ.get('BLENDER_EXE', 'blender')
GUARD = 'import sys; sys.dont_write_bytecode=True'
ENV = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1')


def run(script, args, blend, cwd):
    cmd = [BLENDER, '--factory-startup', '-b', blend, '--python-exit-code', '1',
           '--python-expr', GUARD, '--python', script]
    if args:
        cmd += ['--'] + args
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, env=ENV, timeout=900)
    return r.returncode, (r.stdout + r.stderr).decode('utf-8', 'replace')


def main():
    os.makedirs(OUT, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix='sk4_argv_')
    blend = os.path.join(tmp, 'min.blend')
    mk = os.path.join(tmp, 'mk.py')
    open(mk, 'w', encoding='utf-8').write(
        'import bpy' + chr(10) +
        'me = bpy.data.meshes.new("Cube")' + chr(10) +
        'me.from_pydata([(0,0,0),(1,0,0),(1,1,0),(0,1,0),(0,0,1),(1,0,1),(1,1,1),(0,1,1)], [], '
        '[(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])' + chr(10) +
        'ob = bpy.data.objects.new("Cube", me)' + chr(10) +
        'bpy.context.scene.collection.objects.link(ob)' + chr(10) +
        'bpy.ops.wm.save_as_mainfile(filepath=%r)' % blend)
    r = subprocess.run([BLENDER, '-b', '--factory-startup', '--python-exit-code', '1', '--python', mk],
                       capture_output=True, env=ENV, timeout=600)
    lines, rec = [], []
    lines.append('参数探针（SK4-fix）')
    lines.append('最小场景：%s（生成 exit=%d）' % (blend, r.returncode))
    lines.append('')

    def case(label, script, args, expect_exit, artifact=None, expect_artifact=None):
        code, out = run(script, args, blend, tmp)
        art = os.path.exists(artifact) if artifact else None
        msg = '不认识的参数' in out
        ok = (code == expect_exit) and (expect_artifact is None or art == expect_artifact)
        rec.append(dict(label=label, args=args, exit=code, json_written=art,
                        printed_unknown=msg, ok=bool(ok)))
        lines.append('%s %s' % ('ok  ' if ok else 'FAIL', label))
        lines.append('    $ %s %s' % (os.path.basename(script), ' '.join(args)))
        lines.append('    exit=%d（期望 %d）  产出 JSON=%s  打印「不认识的参数」=%s'
                     % (code, expect_exit, art, msg))
        tail = [l for l in out.strip().splitlines() if l.strip()][-1:]
        if tail:
            lines.append('    ' + tail[0][:150])
        lines.append('')
        return code, art

    ai = os.path.join(STAGED, 'audit_instances.py')
    j1 = os.path.join(tmp, 'a_out.json')
    j2 = os.path.join(tmp, 'a_json.json')
    case('audit_instances --out（文档写法）', ai, ['--objects', 'Cube', '--out', j1], 0, j1, True)
    case('audit_instances --json（别名）', ai, ['--objects', 'Cube', '--json', j2], 0, j2, True)
    case('audit_instances --bogus（未知参数）', ai, ['--objects', 'Cube', '--bogus', 'x'], 2)
    case('audit_instances --xmin 缺值', ai, ['--xmin'], 2)
    case('eval_audit --bogus', os.path.join(STAGED, 'eval_audit.py'), ['--bogus'], 2)
    case('shot_rig --bogus', os.path.join(STAGED, 'shot_rig.py'), ['--bogus'], 2)
    case('layered_material --bogus', os.path.join(STAGED, 'layered_material.py'), ['--bogus'], 2)
    case('anchor_export --bogus', os.path.join(STAGED, 'anchor_export.py'), ['--bogus'], 2)
    case('verify_packed --bogus（argparse）', os.path.join(STAGED, 'verify_packed.py'), ['--bogus'], 2)

    j3 = os.path.join(tmp, 'old_json.json')
    code, out = run(os.path.join(OFFICIAL, 'audit_instances.py'), ['--objects', 'Cube', '--json', j3], blend, tmp)
    lines.append('对照：**改动前**的 audit_instances 收到 --json（文档原来写的就是这个）')
    lines.append('    exit=%d  产出 JSON=%s' % (code, os.path.exists(j3)))
    lines.append('    → 退出码 0，却什么都没写：--json 被当成对象名吞掉了（这就是要修的 bug）')
    rec.append(dict(label='改动前 --json（对照）', args=['--objects', 'Cube', '--json', j3], exit=code,
                    json_written=os.path.exists(j3), printed_unknown=False, ok=(code == 0 and not os.path.exists(j3))))
    lines.append('')
    allok = all(x['ok'] for x in rec)
    lines.append('合计 %d 条，全过=%s' % (len(rec), allok))
    open(os.path.join(OUT, 'argv_probe.txt'), 'w', encoding='utf-8').write(chr(10).join(lines) + chr(10))
    json.dump(dict(cases=rec, all_ok=allok), open(os.path.join(OUT, 'argv_probe.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('DSH_RESULT ' + json.dumps(dict(all_ok=allok, exits={x['label']: x['exit'] for x in rec}), ensure_ascii=True))
    return 0 if allok else 1


if __name__ == '__main__':
    sys.exit(main())